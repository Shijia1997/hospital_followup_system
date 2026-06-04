import { useEffect, useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { Card, Form, Input, Button, Checkbox, Typography, Alert, Space, message } from 'antd'
import api from '../api'

export default function PatientInvite() {
  const [params] = useSearchParams()
  const nav = useNavigate()
  const token = params.get('token') || ''
  const [invite, setInvite] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)
  const [sms, setSms] = useState<string | null>(null)
  const [form] = Form.useForm()

  useEffect(() => {
    if (!token) { setError('缺少 token'); return }
    api.get(`/auth/invite/${token}`).then(r => setInvite(r.data)).catch(e => setError(e?.response?.data?.detail || '邀请无效'))
  }, [token])

  const sendSms = async () => {
    const phone = form.getFieldValue('phone') || invite?.phone
    if (!phone) { message.warning('请先填写手机号'); return }
    const { data } = await api.post('/auth/send-sms', null, { params: { phone } })
    setSms(data.sms_code)
    message.success(`验证码已发送（Demo: ${data.sms_code}）`)
  }

  const onSubmit = async (v: any) => {
    if (!v.consent) { message.warning('请勾选知情同意'); return }
    const { data } = await api.post('/auth/verify', { token, phone: v.phone, sms_code: v.sms_code })
    localStorage.setItem('patient_token', data.token)
    localStorage.setItem('patient_name', data.name)
    localStorage.setItem('patient_id', data.user_id)
    nav('/patient/onboarding')
  }

  if (error) return <Card style={{ maxWidth: 480, margin: '40px auto' }}><Alert type="error" message={error} /></Card>
  if (!invite) return <Card style={{ maxWidth: 480, margin: '40px auto' }}>加载中…</Card>

  return (
    <Card style={{ maxWidth: 480, margin: '40px auto' }}>
      <Typography.Title level={4} style={{ textAlign: 'center' }}>欢迎加入项目A 减重管理</Typography.Title>
      <Alert showIcon type="info" style={{ marginBottom: 16 }} message={`您的医生：${invite.doctor_name} 已为您创建档案`} />
      <Form layout="vertical" form={form} onFinish={onSubmit} initialValues={{ phone: invite.phone }}>
        <Form.Item label="手机号" name="phone" rules={[{ required: true }]}><Input /></Form.Item>
        <Form.Item label="验证码" required>
          <Space.Compact style={{ width: '100%' }}>
            <Form.Item name="sms_code" noStyle rules={[{ required: true }]}><Input /></Form.Item>
            <Button onClick={sendSms}>获取验证码</Button>
          </Space.Compact>
          {sms && <div style={{ color: '#888', fontSize: 12, marginTop: 4 }}>Demo 验证码：{sms}</div>}
        </Form.Item>
        <Form.Item name="consent" valuePropName="checked">
          <Checkbox>我已阅读并同意 <a>《知情同意书》</a></Checkbox>
        </Form.Item>
        <Button type="primary" htmlType="submit" block size="large">进入</Button>
      </Form>
    </Card>
  )
}
