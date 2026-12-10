import React from 'react';
import { Card, Typography, Space, Button, Switch, Form, message, Checkbox } from 'antd';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../../contexts/AuthContext';

const { Title } = Typography;

const SalespersonSettings: React.FC = () => {
  const { t, i18n } = useTranslation();
  const { user, logout } = useAuth();

  const handleLanguageChange = (checked: boolean) => {
    i18n.changeLanguage(checked ? 'tk' : 'ru');
    message.success(`Язык изменён на ${checked ? 'туркменский' : 'русский'}`);
  };

  return (
    <div>
      <Title level={2}>{t('salesperson.settings')}</Title>

      <Space direction="vertical" style={{ width: '100%' }}>
        <Card title="Основные настройки">
          <Form layout="vertical">
            <Form.Item label="Язык интерфейса">
              <Space>
                🇷🇺 Русский
                <Switch checkedChildren="🇹🇲" unCheckedChildren="🇷🇺" onChange={handleLanguageChange} />
                Türkmençe
              </Space>
            </Form.Item>

            <Form.Item label="Уведомления">
              <Space direction="vertical">
                <Form.Item name="email_notifications" valuePropName="checked">
                  <Checkbox>Email уведомления</Checkbox>
                </Form.Item>
                <Form.Item name="sms_notifications" valuePropName="checked">
                  <Checkbox>SMS уведомления</Checkbox>
                </Form.Item>
              </Space>
            </Form.Item>
          </Form>
        </Card>

        <Card title="Информация о пользователе">
          <Space direction="vertical">
            <div><strong>Имя пользователя:</strong> {user?.username}</div>
            <div><strong>Роль:</strong> {t(`salesperson.role`)}</div>
            <Button danger onClick={logout}>
              Выйти из системы
            </Button>
          </Space>
        </Card>
      </Space>
    </div>
  );
};

export default SalespersonSettings;