import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Form, Input, Button, Layout, Typography } from 'antd'
import api from '../api'

export default function DoctorLogin() {
  const nav = useNavigate()
  const [loading, setLoading] = useState(false)

  const onFinish = async (v: any) => {
    setLoading(true)
    try {
      const { data } = await api.post('/auth/login', v)
      localStorage.setItem('doctor_token', data.token)
      localStorage.setItem('doctor_name', data.name)
      nav('/doctor/patients')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Layout style={{ height: '100vh', alignItems: 'center', justifyContent: 'center', background: '#f0f5ff' }}>
      <Card style={{ width: 380 }}>
        <Typography.Title level={4} style={{ textAlign: 'center', marginBottom: 24 }}>
          项目A · 医生端登录
        </Typography.Title>
        <Form layout="vertical" initialValues={{ phone: '13800138000', password: 'demo1234' }} onFinish={onFinish}>
          <Form.Item label="手机号" name="phone" rules={[{ required: true }]}>
            <Input size="large" />
          </Form.Item>
          <Form.Item label="密码" name="password" rules={[{ required: true }]}>
            <Input.Password size="large" />
          </Form.Item>
          <Button type="primary" htmlType="submit" size="large" block loading={loading}>登录</Button>
        </Form>
        <div style={{ marginTop: 16, color: '#999', fontSize: 12, textAlign: 'center' }}>
          Demo: 13800138000 / demo1234
        </div>
      </Card>
    </Layout>
  )
}
