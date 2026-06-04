import { useEffect, useState } from 'react'
import { useNavigate, Navigate, Link } from 'react-router-dom'
import { Card, Row, Col, Statistic, Button, Avatar, Space, Typography, Empty, Tag } from 'antd'
import { UserOutlined, EditOutlined, HistoryOutlined, PhoneOutlined } from '@ant-design/icons'
import api, { PATH_LABEL } from '../api'

export default function PatientHome() {
  const nav = useNavigate()
  if (!localStorage.getItem('patient_token')) return <Navigate to="/patient" replace />
  const [home, setHome] = useState<any>(null)

  useEffect(() => {
    api.get('/patient-app/home', { headers: { 'x-role': 'patient' } }).then(r => setHome(r.data))
  }, [])

  if (!home) return <Card style={{ maxWidth: 480, margin: '24px auto' }}>加载中…</Card>

  return (
    <div style={{ maxWidth: 480, margin: '24px auto', padding: '0 12px' }}>
      <Card style={{ background: 'linear-gradient(135deg,#1677ff 0%,#69b1ff 100%)', color: '#fff' }}>
        <Space>
          <Avatar size={48} icon={<UserOutlined />} style={{ background: '#fff', color: '#1677ff' }} />
          <div>
            <div style={{ fontSize: 18, fontWeight: 600 }}>{home.patient.name}</div>
            <div style={{ opacity: 0.85 }}>当前干预：{PATH_LABEL[home.patient.primary_path || ''] || '未设置'}</div>
          </div>
        </Space>
      </Card>

      <Card style={{ marginTop: 16 }} title="我的当前状态">
        <Row gutter={16}>
          <Col span={12}><Statistic title="体重" value={home.current.weight_kg || '—'} suffix="kg" /></Col>
          <Col span={12}><Statistic title="BMI" value={home.current.bmi || '—'} /></Col>
        </Row>
        <div style={{ marginTop: 12, color: '#888' }}>
          {home.current.last_report_date
            ? `上次填报：${home.current.last_report_date}（${home.current.days_since_last_report} 天前）`
            : '尚未填报'}
        </div>
      </Card>

      {home.todo_report && (
        <Card style={{ marginTop: 16, background: '#fffbe6', borderColor: '#ffe58f' }}>
          <Space style={{ justifyContent: 'space-between', width: '100%' }}>
            <span>⏰ 本周续采还未完成</span>
            <Button type="primary" onClick={() => nav('/patient/report/new')}>去填写</Button>
          </Space>
        </Card>
      )}

      <Card style={{ marginTop: 16 }} title="快捷入口">
        <Space direction="vertical" style={{ width: '100%' }} size="middle">
          <Button block size="large" icon={<EditOutlined />} onClick={() => nav('/patient/report/new')}>填写续采</Button>
          <Button block size="large" icon={<HistoryOutlined />} onClick={() => nav('/patient/reports')}>历史填报</Button>
        </Space>
      </Card>

      {home.doctor.name && (
        <Card style={{ marginTop: 16 }} title="我的医生">
          <Space>
            <Avatar icon={<UserOutlined />} />
            <div>
              <div>{home.doctor.name}</div>
              <div style={{ color: '#888' }}>{home.doctor.department}</div>
            </div>
          </Space>
        </Card>
      )}

      <div style={{ textAlign: 'center', marginTop: 24, color: '#bbb' }}>
        <Typography.Link onClick={() => { localStorage.clear(); nav('/') }}>退出</Typography.Link>
      </div>
    </div>
  )
}
