import { BrowserRouter, Routes, Route, Navigate, Link } from 'react-router-dom'
import { Layout, Card, Button, Space, Alert, Typography } from 'antd'
import DoctorLogin from './doctor/Login'
import DoctorShell from './doctor/Shell'
import PatientList from './doctor/PatientList'
import PatientDetail from './doctor/PatientDetail'
import RisksPage from './doctor/RisksPage'
import ThresholdsPage from './doctor/ThresholdsPage'
import PatientInvite from './patient/Invite'
import PatientOnboarding from './patient/Onboarding'
import PatientHome from './patient/Home'
import PatientReportNew from './patient/ReportNew'
import PatientReports from './patient/Reports'

function PatientEntry() {
  const hasToken = !!localStorage.getItem('patient_token')
  if (hasToken) return <Navigate to="/patient/home" replace />
  return (
    <Layout className="page-shell" style={{ background: '#f5f7fa', justifyContent: 'center', alignItems: 'center' }}>
      <Card style={{ width: 420 }}>
        <Typography.Title level={4} style={{ textAlign: 'center' }}>患者端入口</Typography.Title>
        <Alert showIcon type="info" style={{ marginTop: 16 }}
          message="请使用医生发送的邀请链接进入"
          description="患者端为封闭管理：仅接受医生在患者列表中发起邀请生成的链接（含 token），不开放自助注册。" />
        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <Link to="/"><Button>返回首页</Button></Link>
        </div>
      </Card>
    </Layout>
  )
}

function Landing() {
  return (
    <Layout className="page-shell" style={{ background: '#fff', justifyContent: 'center', alignItems: 'center' }}>
      <Card style={{ width: 480, textAlign: 'center' }}>
        <h2>项目A 减重管理 · Demo</h2>
        <p style={{ color: '#888' }}>双端 Web 应用：医生端管理 / 患者端续采</p>
        <Space size="large" style={{ marginTop: 24 }}>
          <Link to="/doctor"><Button type="primary" size="large">医生端</Button></Link>
          <Link to="/patient"><Button size="large">患者端</Button></Link>
        </Space>
        <div style={{ marginTop: 32, fontSize: 12, color: '#aaa' }}>
          医生 Demo 账号：13800138000 / demo1234
        </div>
      </Card>
    </Layout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        {/* Doctor */}
        <Route path="/doctor" element={<Navigate to="/doctor/login" replace />} />
        <Route path="/doctor/login" element={<DoctorLogin />} />
        <Route path="/doctor" element={<DoctorShell />}>
          <Route path="patients" element={<PatientList />} />
          <Route path="patients/:id" element={<PatientDetail />} />
          <Route path="risks" element={<RisksPage />} />
          <Route path="thresholds" element={<ThresholdsPage />} />
        </Route>
        {/* Patient */}
        <Route path="/patient" element={<PatientEntry />} />
        <Route path="/patient/invite" element={<PatientInvite />} />
        <Route path="/patient/onboarding" element={<PatientOnboarding />} />
        <Route path="/patient/home" element={<PatientHome />} />
        <Route path="/patient/report/new" element={<PatientReportNew />} />
        <Route path="/patient/reports" element={<PatientReports />} />
      </Routes>
    </BrowserRouter>
  )
}
