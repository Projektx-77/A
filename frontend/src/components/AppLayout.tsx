import React, { useState } from 'react';
import { Layout, Menu, Button, Typography, Space, Dropdown, Spin } from 'antd';
import {
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  GlobalOutlined,
  UserOutlined,
} from '@ant-design/icons'; 
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { useTranslation } from 'react-i18next';
import type { MenuProps } from 'antd';
import NodeStatusBadge from './NodeStatusBadge';

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

export interface NavItem {
  key: string;
  icon?: React.ReactNode;
  label: string;
  children?: NavItem[];
}

interface Props {
  title: string;
  items: NavItem[];
  themeColor?: string;
  /** Страница синхронизации (для индикатора сервера дилера в шапке) */
  syncPath?: string;
}

const AppLayout: React.FC<Props> = ({ title, items, syncPath }) => {
  const [collapsed, setCollapsed] = useState(false);
  const { user, logout, loading } = useAuth();
  const { i18n } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();

  if (loading) {
    return (
      <div style={{ display: 'flex', height: '100vh', alignItems: 'center', justifyContent: 'center' }}>
        <Spin size="large" />
      </div>
    );
  }

  const languageMenu: MenuProps = {
    items: [
      { key: 'ru', label: 'Русский', onClick: () => i18n.changeLanguage('ru') },
      { key: 'tk', label: 'Türkmençe', onClick: () => i18n.changeLanguage('tk') },
    ],
  };

  const userMenu: MenuProps = {
    items: [
      {
        key: 'logout',
        icon: <LogoutOutlined />,
        label: 'Выйти',
        onClick: logout,
      },
    ],
  };

  const selected =
    items
      .flatMap((i) => (i.children ? i.children : [i]))
      .map((i) => i.key)
      .filter((k) => location.pathname === k || location.pathname.startsWith(k + '/'))
      .sort((a, b) => b.length - a.length)[0] || location.pathname;

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider trigger={null} collapsible collapsed={collapsed} width={240}>
        <div
          style={{
            height: 64,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: collapsed ? 8 : '8px 12px',
            gap: 10,
          }}
        >
          <img
            src="/logo.png"
            alt="Aziş"
            style={{ height: collapsed ? 32 : 40, width: 'auto', borderRadius: 6, flexShrink: 0 }}
          />
          {!collapsed && (
            <Title level={5} style={{ color: '#fff', margin: 0, whiteSpace: 'nowrap' }}>
              {title}
            </Title>
          )}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          defaultOpenKeys={items.filter((i) => i.children).map((i) => i.key)}
          items={items as any}
          onClick={({ key }) => {
            if (key.startsWith('/')) navigate(key);
          }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: '#fff',
            padding: '0 16px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            borderBottom: '1px solid #f0f0f0',
          }}
        >
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
          />
          <Space>
            {syncPath && <NodeStatusBadge syncPath={syncPath} />}
            <Dropdown menu={languageMenu} placement="bottomRight">
              <Button type="text" icon={<GlobalOutlined />}>
                {i18n.language === 'tk' ? 'TK' : 'RU'}
              </Button>
            </Dropdown>
            <Dropdown menu={userMenu} placement="bottomRight">
              <Button type="text" icon={<UserOutlined />}>
                {user?.username} ({user?.role})
              </Button>
            </Dropdown>
          </Space>
        </Header>
        <Content style={{ margin: 16, padding: 16, background: '#fff', borderRadius: 8, minHeight: 280 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
};

export default AppLayout;
