import { Layout, Menu, Avatar, Dropdown, Button } from 'antd'
import { useNavigate, useLocation, Outlet, Navigate } from 'react-router-dom'
import { UserOutlined, TeamOutlined, AlertOutlined, SettingOutlined } from '@ant-design/icons'

export default function DoctorShell() {
  const nav = useNavigate()
  const loc = useLocation()
  const token = localStorage.getItem('doctor_token')
  if (!token) return <Navigate to="/doctor/login" replace />
  const name = localStorage.getItem('doctor_name') || '医生'

  const selected = loc.pathname.includes('/risks') ? 'risks' :
    loc.pathname.includes('/thresholds') ? 'thresholds' : 'patients'

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Layout.Header style={{ background: '#fff', display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 24px', borderBottom: '1px solid #f0f0f0' }}>
        <div style={{ fontWeight: 600, fontSize: 16 }}>项目A · 减重管理 · 医生端</div>
        <Dropdown menu={{
          items: [{ key: 'logout', label: '退出登录' }],
          onClick: () => { localStorage.clear(); nav('/doctor/login') }
        }}>
          <Button type="text"><Avatar size="small" icon={<UserOutlined />} /> {name}</Button>
        </Dropdown>
      </Layout.Header>
      <Layout>
        <Layout.Sider width={180} style={{ background: '#fff' }}>
          <Menu mode="inline" selectedKeys={[selected]}
            onClick={(e) => nav(`/doctor/${e.key}`)}
            items={[
              { key: 'patients',  icon: <TeamOutlined />,  label: '患者列表' },
              { key: 'risks',     icon: <AlertOutlined />, label: '风险待办' },
              { key: 'thresholds',icon: <SettingOutlined />, label: '阈值配置' },
            ]}
            style={{ paddingTop: 16, height: '100%', borderRight: 0 }}
          />
        </Layout.Sider>
        <Layout.Content style={{ padding: 24, background: '#f5f7fa' }}>
          <Outlet />
        </Layout.Content>
      </Layout>
    </Layout>
  )
}
