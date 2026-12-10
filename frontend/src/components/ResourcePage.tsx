import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Button,
  Card,
  Col,
  DatePicker,
  Form,
  Input,
  InputNumber,
  Modal,
  Row,
  Select,
  Space,
  Table,
  Typography,
  Spin,
  Tag,
  message,
  Popconfirm,
  Statistic,
} from 'antd';
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  ReloadOutlined,
  FileExcelOutlined,
  SearchOutlined,
  ClearOutlined,
  DollarOutlined,
} from '@ant-design/icons';
import type { ColumnsType, ColumnType } from 'antd/es/table';
import dayjs from 'dayjs';
import api, { unwrapList } from '../api/client';
import { useAuth } from '../contexts/AuthContext';

const { Title } = Typography;
const { RangePicker } = DatePicker;

export type FieldType = 'text' | 'number' | 'textarea' | 'select' | 'password';

export interface FormField {
  name: string;
  label: string;
  type?: FieldType;
  required?: boolean;
  options?: { label: string; value: string | number }[];
  optionsEndpoint?: string;
  optionLabelKey?: string;
  optionValueKey?: string;
  /** Hide field for non-admin roles (auto-filled by backend). */
  adminOnly?: boolean;
  /** Hide field for salesperson. */
  hideForSalesperson?: boolean;
  /** Hide field for dealer. */
  hideForDealer?: boolean;
  /** Hide for these roles. */
  hideForRoles?: string[];
  placeholder?: string;
  /** Default value for create form. */
  defaultValue?: any;
  step?: number;
  helpText?: string;
}

export interface FilterField {
  name: string;
  label: string;
  type?: 'text' | 'select' | 'dateRange' | 'date';
  options?: { label: string; value: string | number }[];
  optionsEndpoint?: string;
  optionLabelKey?: string;
  optionValueKey?: string;
  /** Hide for these roles. */
  hideForRoles?: string[];
  /** Only show for these roles. */
  roles?: string[];
  placeholder?: string;
  /** Add "All" option to select */
  allowAll?: boolean;
  /** Hide field for salesperson. */
  hideForSalesperson?: boolean;
  /** Hide field for dealer. */
  hideForDealer?: boolean;
}

export type ResourceColumn = ColumnType<any> & {
  hideForRoles?: string[];
  roles?: string[];
  exportTitle?: string;
};

export interface ResourceConfig {
  title: string;
  endpoint: string;
  columns: ResourceColumn[];
  fields: FormField[];
  filters?: FilterField[];
  canCreate?: boolean;
  canEdit?: boolean;
  canDelete?: boolean;
  rowKey?: string;
  /** Extra query always sent (e.g. latest=1 for balances). */
  defaultQuery?: Record<string, string>;
  /** Extra payload when creating (merged with form). */
  createDefaults?: Record<string, any> | (() => Record<string, any>);
  transformBeforeSubmit?: (values: any, isEdit: boolean) => any;
  /** Quantity field names defaulted to 0 when empty. */
  quantityFields?: string[];
  /** Show total amount at the top of the table */
  showTotal?: boolean;
  /** Field name to calculate total from */
  totalField?: string;
  /** Custom row click handler */
  onRowClick?: (record: any) => void;
}

interface Props {
  config: ResourceConfig;
}

function cellToExport(value: any): string {
  if (value === null || value === undefined) return '';
  if (React.isValidElement(value)) {
    const children = (value.props as any)?.children;
    if (typeof children === 'string' || typeof children === 'number') return String(children);
    return '';
  }
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

/** Validate that at least one quantity field is > 0 and that unit/kg types match the product */
function validateProductType(values: any, product: any): Record<string, string> {
  const errors: Record<string, string> = {};
  const hasUnitPrice = !!product.price_per_unit;
  const hasKgPrice = !!product.price_per_kg;

  const units_count = values.units_count || 0;
  const kg_count = values.kg_count || 0;
  const block_count = values.block_count || 0;
  const box_count = values.box_count || 0;

  if (units_count === 0 && kg_count === 0 && block_count === 0 && box_count === 0) {
    errors.units_count = 'Укажите количество товара (штуки, кг, блоки или коробки)';
    return errors;
  }

  if (hasUnitPrice && !hasKgPrice) {
    if (kg_count > 0) {
      errors.kg_count = `Продукт "${product.name}" является штучным (цена за штуку: ${product.price_per_unit}). Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.`;
    }
  } else if (hasKgPrice && !hasUnitPrice) {
    if (units_count > 0) {
      errors.units_count = `Продукт "${product.name}" продаётся по весу (цена за кг: ${product.price_per_kg}). Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.`;
    }
  }

  return errors;
}

/** Validate that block/box quantities are allowed for the product */
function validateBlockSettings(values: any, product: any): Record<string, string> {
  const errors: Record<string, string> = {};

  const hasBlockSettings = !!(product.units_in_block || product.weight_per_block_kg);
  const hasBoxSettings = !!(
    product.manual_units_per_box ||
    product.manual_weight_per_box ||
    ((product.units_in_block || product.weight_per_block_kg) && product.blocks_in_box) ||
    (product.units_per_box || 0) > 0 ||
    (product.weight_per_box || 0) > 0
  );

  const block_count = values.block_count || 0;
  const box_count = values.box_count || 0;

  if (block_count > 0 && !hasBlockSettings) {
    errors.block_count = `Продукт "${product.name}" не имеет настроек блоков (units_in_block, weight_per_block_kg). Нельзя указывать количество блоков.`;
  }

  if (box_count > 0 && !hasBoxSettings) {
    errors.box_count = `Продукт "${product.name}" не имеет настроек коробок (manual_units_per_box, manual_weight_per_box, blocks_in_box). Нельзя указывать количество коробок.`;
  }

  return errors;
}

function exportToExcel(filename: string, columns: ResourceColumn[], rows: any[]) {
  const headers = columns.map((c) => String(c.exportTitle || c.title || c.dataIndex || ''));
  const dataIndexes = columns.map((c) => c.dataIndex as string);

  const escapeCsv = (v: string) => {
    const s = v.replace(/\r?\n/g, ' ').replace(/"/g, '""');
    return `"${s}"`;
  };

  const lines = [
    headers.map(escapeCsv).join(';'),
    ...rows.map((row) =>
      dataIndexes
        .map((key, i) => {
          let raw = key ? row[key] : '';
          if (columns[i].render && key) {
            try {
              const rendered = (columns[i].render as any)(row[key], row, 0);
              raw = cellToExport(rendered) || row[key];
            } catch {
              raw = row[key];
            }
          }
          return escapeCsv(cellToExport(raw));
        })
        .join(';')
    ),
  ];

  // UTF-8 BOM so Excel opens Cyrillic correctly
  const bom = '\uFEFF';
  const blob = new Blob([bom + lines.join('\r\n')], {
    type: 'text/csv;charset=utf-8;',
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filename}_${dayjs().format('YYYY-MM-DD_HH-mm')}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

const ResourcePage: React.FC<Props> = ({ config }) => {
  const { user } = useAuth();
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<any | null>(null);
  const [selectOptions, setSelectOptions] = useState<Record<string, { label: string; value: any; raw?: any }[]>>({});
  const [filterValues, setFilterValues] = useState<Record<string, any>>({});
  const [searchText, setSearchText] = useState('');
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyData, setHistoryData] = useState<any[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyRecord, setHistoryRecord] = useState<any | null>(null);
  const [form] = Form.useForm();
  const [selectedProduct, setSelectedProduct] = useState<any | null>(null);

  const role = user?.role;
  const canCreate = config.canCreate !== false;
  const canEdit = config.canEdit !== false;
  const canDelete = config.canDelete !== false && role === 'admin';

  const selectedCategory = Form.useWatch('category', form);

  const visibleFields = useMemo(() => {
    return config.fields.filter((f) => {
      if (f.adminOnly && role !== 'admin') return false;
      if (f.hideForSalesperson && role === 'salesperson') return false;
      if (f.hideForDealer && role === 'dealer') return false;
      return true;
    });
  }, [config.fields, role]);

  const visibleFilters = useMemo(() => {
    return (config.filters || []).filter((f) => {
      if (f.roles && role && !f.roles.includes(role)) return false;
      if (f.hideForRoles && role && f.hideForRoles.includes(role)) return false;
      if (f.hideForSalesperson && role === 'salesperson') return false;
      if (f.hideForDealer && role === 'dealer') return false;
      return true;
    });
  }, [config.filters, role]);

  const visibleColumns = useMemo(() => {
    return config.columns.filter((c) => {
      if (c.roles && role && !c.roles.includes(role)) return false;
      if (c.hideForRoles && role && c.hideForRoles.includes(role)) return false;
      // Default: hide people columns for salesperson
      if (role === 'salesperson') {
        const key = String(c.dataIndex || c.key || '');
        if (['driver_name', 'salesperson_name', 'dealer_name', 'driver', 'salesperson', 'dealer'].includes(key)) {
          return false;
        }
      }
      if (role === 'dealer') {
        const key = String(c.dataIndex || c.key || '');
        if (['dealer_name', 'dealer'].includes(key)) return false;
      }
      return true;
    });
  }, [config.columns, role]);

  const buildQuery = useCallback(() => {
    const params: Record<string, string> = { ...(config.defaultQuery || {}) };
    if (searchText.trim()) params.search = searchText.trim();

    // Check if config has a dateRange filter (not dependent on user having selected a date)
    const configHasDateRange = (config.filters || []).some(
      (f) => f.type === 'dateRange'
    );

    // Check if config has a single date filter
    const configHasDate = (config.filters || []).some(
      (f) => f.type === 'date'
    );

    let dateRangeProvided = false;
    let dateProvided = false;

    Object.entries(filterValues).forEach(([k, v]) => {
      if (v === null || v === undefined || v === '' || v === 'all') return;
      if (k.endsWith('_range') && Array.isArray(v) && v.length === 2) {
        const [from, to] = v;
        if (from) params.date_from = dayjs(from).format('YYYY-MM-DD');
        if (to) params.date_to = dayjs(to).format('YYYY-MM-DD');
        if (from || to) dateRangeProvided = true;
        return;
      }
      // Handle single date filter
      if (k === 'date' && v) {
        params.date = String(v);
        dateProvided = true;
        return;
      }
      params[k] = String(v);
    });

    // Default to today when a date range filter exists in config but no range is selected
    if (configHasDateRange && !dateRangeProvided) {
      params.date_from = dayjs().format('YYYY-MM-DD');
      params.date_to = dayjs().format('YYYY-MM-DD');
    }

    // Default to today when a date filter exists in config but no date is selected
    if (configHasDate && !dateProvided) {
      params.date = dayjs().format('YYYY-MM-DD');
    }

    return params;
  }, [config.defaultQuery, config.filters, filterValues, searchText]);

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);
      const query = buildQuery();
      let endpoint = config.endpoint;
      let responseData;

      // Check if this is warehouse products with a date filter
      if (config.endpoint === '/warehouse-products/' && query.date) {
        endpoint = '/warehouse-balance-by-date/';
      }

      // Check if this is vehicle products with a date filter
      if (config.endpoint === '/vehicle-products/' && query.date) {
        endpoint = '/vehicle-balance-by-date/';
      }

      const res = await api.get(endpoint, { params: query });

      // Handle different response formats
      if ((config.endpoint === '/warehouse-products/' || config.endpoint === '/vehicle-products/') && query.date) {
        // New endpoint returns { date, count, results }
        responseData = res.data.results || [];
      } else {
        responseData = unwrapList(res.data);
      }

      setData(responseData);
    } catch (e) {
      console.error(e);
      message.error('Не удалось загрузить данные');
      setData([]);
    } finally {
      setLoading(false);
    }
  }, [config.endpoint, buildQuery]);

  const fetchHistory = useCallback(async (record: any) => {
    try {
      setHistoryLoading(true);
      setHistoryRecord(record);
      const res = await api.get('/audit-logs/', {
        params: {
          object_id: record.id,
          ordering: '-timestamp',
          page_size: 50,
        },
      });
      setHistoryData(unwrapList(res.data));
    } catch (e) {
      console.error(e);
      message.error('Не удалось загрузить историю');
      setHistoryData([]);
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  const handleRowClick = useCallback((record: any) => {
    fetchHistory(record);
    setHistoryOpen(true);
    config.onRowClick?.(record);
  }, [fetchHistory, config.onRowClick]);

  const loadSelects = useCallback(async () => {
    const formFields = config.fields.filter((f) => f.optionsEndpoint);
    const filterFields = (config.filters || []).filter((f) => f.optionsEndpoint);
    const all = [
      ...formFields.map((f) => ({
        name: f.name,
        endpoint: f.optionsEndpoint!,
        labelKey: f.optionLabelKey || 'name',
        valueKey: f.optionValueKey || 'id',
      })),
      ...filterFields.map((f) => ({
        name: `filter_${f.name}`,
        endpoint: f.optionsEndpoint!,
        labelKey: f.optionLabelKey || 'name',
        valueKey: f.optionValueKey || 'id',
      })),
    ];

    const entries = await Promise.all(
      all.map(async (f) => {
        try {
          const res = await api.get(f.endpoint);
          const list = unwrapList(res.data);
          return [
            f.name,
            list.map((item: any) => {
              let label =
                item[f.labelKey] ?? item.location ?? item.license_plate ?? String(item[f.valueKey]);
              if (f.name === 'shop' || f.name === 'filter_shop' || f.endpoint.includes('/shops/')) {
                const code = item.coa_code ? `Код: ${item.coa_code}` : '';
                const phone = item.phone ? `Тел: ${item.phone}` : '';
                const details = [code, phone].filter(Boolean).join(' | ');
                label = details ? `${item.name} (${details})` : item.name;
              }
              return { label, value: item[f.valueKey], raw: item };
            }),
          ] as const;
        } catch {
          return [f.name, [] as { label: string; value: any; raw?: any }[]] as const;
        }
      })
    );
    const map: Record<string, { label: string; value: any; raw?: any }[]> = {};
    entries.forEach(([name, opts]) => {
      map[name] = opts;
    });
    setSelectOptions(map);
  }, [config.fields, config.filters]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  useEffect(() => {
    loadSelects();
  }, [loadSelects]);

  const openCreate = () => {
    setEditing(null);
    form.resetFields();
    const defaults: Record<string, any> = {};
    visibleFields.forEach((f) => {
      if (f.defaultValue !== undefined) defaults[f.name] = f.defaultValue;
    });
    (config.quantityFields || ['units_count', 'kg_count', 'block_count', 'box_count']).forEach((q) => {
      if (defaults[q] === undefined && visibleFields.some((f) => f.name === q)) {
        defaults[q] = 0;
      }
    });
    
    // Set dealer percentage from logged-in user's profile if applicable
    if (user?.percentage !== undefined && visibleFields.some((f) => f.name === 'dealer_percentage')) {
      defaults.dealer_percentage = user.percentage;
    }
    
    form.setFieldsValue(defaults);
    setModalOpen(true);
  };

  const openEdit = (record: any) => {
    setEditing(record);
    form.setFieldsValue(record);
    setModalOpen(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`${config.endpoint}${id}/`);
      message.success('Удалено');
      fetchData();
    } catch (e: any) {
      message.error(e?.response?.data?.detail || 'Ошибка удаления');
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      let payload = { ...values };

      // Quantity defaults — never send null for count fields
      const qtyFields = config.quantityFields || [
        'units_count',
        'kg_count',
        'block_count',
        'box_count',
        'discount_percentage',
      ];
      qtyFields.forEach((q) => {
        if (q in payload && (payload[q] === null || payload[q] === undefined || payload[q] === '')) {
          payload[q] = 0;
        }
      });

      // Client-side validation for quantity fields (product type & block/box settings)
      if (!editing && (config.quantityFields || []).length > 0) {
        const productId = payload.product;
        if (productId) {
          const productOpts = selectOptions['product'] || [];
          const product = productOpts.find((opt: any) => opt.value === productId)?.raw;
          if (product) {
            const typeErrors = validateProductType(payload, product);
            const blockErrors = validateBlockSettings(payload, product);
            const allErrors = { ...typeErrors, ...blockErrors };
            if (Object.keys(allErrors).length > 0) {
              Object.keys(allErrors).forEach((field) => {
                form.setFields([
                  {
                    name: field,
                    errors: [allErrors[field]],
                  },
                ]);
              });
              message.error('Исправьте ошибки в форме');
              return;
            }
          }
        }
      }

      if (config.createDefaults && !editing) {
        const defaults =
          typeof config.createDefaults === 'function'
            ? config.createDefaults()
            : config.createDefaults;
        payload = { ...defaults, ...payload };
      }
      if (config.transformBeforeSubmit) {
        payload = config.transformBeforeSubmit(payload, !!editing);
      }

      if (editing) {
        await api.put(`${config.endpoint}${editing.id}/`, payload);
        message.success('Сохранено');
      } else {
        await api.post(config.endpoint, payload);
        message.success('Создано');
      }
      setModalOpen(false);
      fetchData();
    } catch (e: any) {
      if (e?.errorFields) return;
      const data = e?.response?.data;
      let msg = 'Ошибка сохранения';
      if (typeof data === 'string') msg = data;
      else if (data?.detail) msg = Array.isArray(data.detail) ? data.detail.join(' ') : String(data.detail);
      else if (data && typeof data === 'object') {
        msg = Object.entries(data)
          .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
          .join('; ');
      }
      message.error(msg);
    }
  };

  const actionColumn: ColumnsType<any>[0] = {
    title: 'Действия',
    key: '_actions',
    fixed: 'right',
    width: 120,
    render: (_: any, record: any) => (
      <Space>
        {canEdit && (
          <Button size="small" icon={<EditOutlined />} onClick={() => openEdit(record)} />
        )}
        {canDelete && (
          <Popconfirm title="Удалить?" onConfirm={() => handleDelete(record.id)}>
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        )}
      </Space>
    ),
  };

  const columns = useMemo(() => {
    if (!canEdit && !canDelete) return visibleColumns;
    return [...visibleColumns, actionColumn];
  }, [visibleColumns, canEdit, canDelete]);

  const renderField = (field: FormField) => {
    if (field.type === 'number') {
      return (
        <InputNumber
          style={{ width: '100%' }}
          placeholder={field.placeholder}
          min={0}
          step={field.name === 'kg_count' || field.name.includes('price') ? 0.01 : 1}
        />
      );
    }
    if (field.type === 'textarea') {
      return <Input.TextArea rows={3} placeholder={field.placeholder} />;
    }
    if (field.type === 'password') {
      return <Input.Password placeholder={field.placeholder} />;
    }
    if (field.type === 'select' || field.options || field.optionsEndpoint) {
      let opts = field.options || selectOptions[field.name] || [];
      if (field.name === 'product' && selectedCategory) {
        opts = opts.filter((opt: any) => opt.raw?.category === selectedCategory);
      }
      return (
        <Select
          showSearch
          optionFilterProp="label"
          filterOption={(input, option) =>
            String(option?.label || '')
              .toLowerCase()
              .includes(input.toLowerCase())
          }
          options={opts}
          placeholder={
            field.name === 'product' && selectedCategory && opts.length === 0
              ? 'В этой категории нет продуктов'
              : field.placeholder || 'Выберите'
          }
          allowClear
        />
      );
    }
    return <Input placeholder={field.placeholder} />;
  };

  const clearFilters = () => {
    setFilterValues({});
    setSearchText('');
  };

  const totalAmount = useMemo(() => {
    if (!config.showTotal || !config.totalField || !data.length) return 0;
    return data.reduce((sum, item) => {
      const value = item[config.totalField!];
      return sum + (Number(value) || 0);
    }, 0);
  }, [data, config.showTotal, config.totalField]);

  return (
    <div>
      <Title level={2}>{config.title}</Title>
      {config.showTotal && (
        <Card style={{ marginBottom: 16 }}>
          <Statistic
            title="Общая сумма"
            value={totalAmount}
            precision={2}
            suffix="TMT"
            prefix={<DollarOutlined />}
            valueStyle={{ color: '#1890ff' }}
          />
        </Card>
      )}
      <Card>
        <Space style={{ marginBottom: 16 }} wrap>
          {canCreate && (
            <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
              Добавить
            </Button>
          )}
          <Button icon={<ReloadOutlined />} onClick={fetchData}>
            Обновить
          </Button>
          <Button
            icon={<FileExcelOutlined />}
            onClick={() => exportToExcel(config.title.replace(/\s+/g, '_'), visibleColumns, data)}
            disabled={!data.length}
          >
            Excel
          </Button>
          <Input
            allowClear
            prefix={<SearchOutlined />}
            placeholder="Поиск..."
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            onPressEnter={() => fetchData()}
            style={{ width: 220 }}
          />
          <Button type="primary" ghost onClick={fetchData}>
            Найти
          </Button>
          {(searchText || Object.keys(filterValues).length > 0) && (
            <Button icon={<ClearOutlined />} onClick={clearFilters}>
              Сбросить
            </Button>
          )}
        </Space>

        {visibleFilters.length > 0 && (
          <Row gutter={[12, 12]} style={{ marginBottom: 16 }}>
            {visibleFilters.map((f) => (
              <Col key={f.name} xs={24} sm={12} md={8} lg={6}>
                {f.type === 'dateRange' ? (
                  <RangePicker
                    style={{ width: '100%' }}
                    value={filterValues[`${f.name}_range`]}
                    onChange={(v) =>
                      setFilterValues((prev) => ({ ...prev, [`${f.name}_range`]: v }))
                    }
                    placeholder={['Дата с', 'Дата по']}
                  />
                ) : f.type === 'date' ? (
                  <DatePicker
                    style={{ width: '100%' }}
                    value={filterValues[f.name] ? dayjs(filterValues[f.name]) : null}
                    onChange={(v) =>
                      setFilterValues((prev) => ({ ...prev, [f.name]: v ? v.format('YYYY-MM-DD') : null }))
                    }
                    placeholder={f.placeholder || f.label}
                    allowClear
                  />
                ) : f.type === 'select' || f.options || f.optionsEndpoint ? (
                  <Select
                    allowClear
                    showSearch
                    optionFilterProp="label"
                    style={{ width: '100%' }}
                    placeholder={f.placeholder || f.label}
                    value={filterValues[f.name]}
                    onChange={(v) => setFilterValues((prev) => ({ ...prev, [f.name]: v }))}
                    options={
                      f.allowAll
                        ? [{ label: 'Все', value: 'all' }, ...(f.options || selectOptions[`filter_${f.name}`] || [])]
                        : (f.options || selectOptions[`filter_${f.name}`] || [])
                    }
                  />
                ) : (
                  <Input
                    allowClear
                    placeholder={f.placeholder || f.label}
                    value={filterValues[f.name] || ''}
                    onChange={(e) =>
                      setFilterValues((prev) => ({ ...prev, [f.name]: e.target.value }))
                    }
                  />
                )}
              </Col>
            ))}
          </Row>
        )}

        <Table
          rowKey={config.rowKey || 'id'}
          loading={loading}
          dataSource={data}
          columns={columns}
          scroll={{ x: true }}
          pagination={{ pageSize: 15, showSizeChanger: true, showTotal: (t) => `Всего: ${t}` }}
          onRow={(record) => ({
            onClick: () => handleRowClick(record),
            style: { cursor: 'pointer' }
          })}
        />
      </Card>

      <Modal
        title={editing ? 'Редактировать' : 'Добавить'}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => setModalOpen(false)}
        destroyOnHidden
        width={560}
        okText="Сохранить"
        cancelText="Отмена"
      >
        <Form
          form={form}
          layout="vertical"
          onValuesChange={(changedValues) => {
            if (changedValues.product) {
              const productOpts = selectOptions['product'] || [];
              const product = productOpts.find((opt: any) => opt.value === changedValues.product)?.raw;
              setSelectedProduct(product || null);
            } else {
              setSelectedProduct(null);
            }
          }}
        >
          {visibleFields.map((field) => (
            <React.Fragment key={field.name}>
              <Form.Item
                name={field.name}
                label={field.label}
                rules={field.required ? [{ required: true, message: `Укажите: ${field.label}` }] : []}
                initialValue={field.defaultValue}
              >
                {renderField(field)}
              </Form.Item>
              {field.name === 'product' && selectedProduct && (
                <div style={{ marginBottom: 16, padding: 8, background: '#f0f2f5', borderRadius: 4 }}>
                  <div style={{ fontSize: 12, color: '#666' }}>
                    {selectedProduct.price_per_unit && 'Цена за штуку: ' + selectedProduct.price_per_unit + ' TMT'}
                    {selectedProduct.price_per_unit && selectedProduct.price_per_kg && ' | '}
                    {selectedProduct.price_per_kg && 'Цена за кг: ' + selectedProduct.price_per_kg + ' TMT'}
                  </div>
                  <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                    {selectedProduct.price_per_unit && !selectedProduct.price_per_kg && 'Этот продукт только штучный'}
                    {!selectedProduct.price_per_unit && selectedProduct.price_per_kg && 'Этот продукт только весовой'}
                    {selectedProduct.price_per_unit && selectedProduct.price_per_kg && 'Этот продукт штучный и весовой'}
                  </div>
                  {(selectedProduct.units_in_block || selectedProduct.weight_per_block_kg) && (
                    <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                      {selectedProduct.units_in_block && selectedProduct.units_in_block > 0 && `В блоке: ${selectedProduct.units_in_block} шт`}
                      {selectedProduct.units_in_block && selectedProduct.units_in_block > 0 && selectedProduct.weight_per_block_kg && selectedProduct.weight_per_block_kg > 0 && ' | '}
                      {selectedProduct.weight_per_block_kg && selectedProduct.weight_per_block_kg > 0 && `В блоке: ${selectedProduct.weight_per_block_kg} кг`}
                    </div>
                  )}
                  {(selectedProduct.manual_units_per_box || selectedProduct.manual_weight_per_box || selectedProduct.blocks_in_box || selectedProduct.units_per_box || selectedProduct.weight_per_box) && (
                    <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                      {selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0 && `В коробке: ${selectedProduct.manual_units_per_box} шт`}
                      {selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0 && selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0 && ' | '}
                      {selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0 && `В коробке: ${selectedProduct.blocks_in_box} блоков`}
                      {((selectedProduct.manual_units_per_box && selectedProduct.manual_units_per_box > 0) || (selectedProduct.blocks_in_box && selectedProduct.blocks_in_box > 0)) && selectedProduct.manual_weight_per_box && selectedProduct.manual_weight_per_box > 0 && ' | '}
                      {selectedProduct.manual_weight_per_box && selectedProduct.manual_weight_per_box > 0 && `В коробке: ${selectedProduct.manual_weight_per_box} кг`}
                      {selectedProduct.units_per_box && selectedProduct.units_per_box > 0 && (!selectedProduct.manual_units_per_box || selectedProduct.manual_units_per_box <= 0) && `В коробке: ${selectedProduct.units_per_box} шт`}
                      {selectedProduct.weight_per_box && selectedProduct.weight_per_box > 0 && (!selectedProduct.manual_weight_per_box || selectedProduct.manual_weight_per_box <= 0) && `В коробке: ${selectedProduct.weight_per_box} кг`}
                    </div>
                  )}
                </div>
              )}
            </React.Fragment>
          ))}
        </Form>
      </Modal>

      {/* История изменений */}
      <Modal
        title={`История: ${historyRecord ? (historyRecord.id || '') : ''}`}
        open={historyOpen}
        onCancel={() => setHistoryOpen(false)}
        footer={null}
        width={700}
        destroyOnHidden
      >
        {historyLoading ? (
          <div style={{ textAlign: 'center', padding: 24 }}><Spin /></div>
        ) : historyData.length === 0 ? (
          <div style={{ textAlign: 'center', padding: 24, color: '#999' }}>Нет записей в журнале</div>
        ) : (
          <Table
            rowKey="id"
            dataSource={historyData}
            pagination={{ pageSize: 10 }}
            size="small"
            columns={[
              {
                title: 'Время',
                dataIndex: 'timestamp',
                width: 160,
                render: (v: string) => v ? v.replace('T', ' ').slice(0, 19) : '—',
              },
              {
                title: 'Пользователь',
                dataIndex: 'user',
                width: 120,
                render: (v: any) => v ? `${v.username}` : '—',
              },
              {
                title: 'Действие',
                dataIndex: 'action',
                width: 90,
                render: (v: string) => {
                  const colorMap: Record<string, string> = {
                    create: 'green',
                    update: 'blue',
                    delete: 'red',
                  };
                  return <Tag color={colorMap[v] || 'default'}>{v}</Tag>;
                },
              },
              {
                title: 'Изменения',
                dataIndex: 'changed_fields',
                render: (v: any) => {
                  if (!v || Object.keys(v).length === 0) return 'Нет изменений';
                  return Object.entries(v).map(([k, val]: [string, any]) => (
                    <div key={k} style={{ fontSize: 12 }}>
                      <strong>{k}</strong>: {JSON.stringify(val)}
                    </div>
                  ));
                },
              },
            ]}
          />
        )}
      </Modal>
    </div>
  );
};

export default ResourcePage;
