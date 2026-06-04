import { useState } from 'react'
import { useNavigate, Navigate } from 'react-router-dom'
import { Card, Steps, Form, Input, InputNumber, DatePicker, Select, Checkbox, Button, message, Radio } from 'antd'
import dayjs from 'dayjs'
import api, { PATH_LABEL } from '../api'

const COMORBIDITIES = ['2型糖尿病', '高血压', '高血脂', '脂肪肝', '睡眠呼吸暂停', '多囊卵巢', '关节炎', '心血管疾病']

export default function PatientOnboarding() {
  const nav = useNavigate()
  if (!localStorage.getItem('patient_token')) return <Navigate to="/patient" replace />
  const [step, setStep] = useState(0)
  const [profile, setProfile] = useState<any>({})

  const submitProfile = (v: any) => {
    setProfile({ ...profile, ...v, birth_date: v.birth_date.format('YYYY-MM-DD') })
    setStep(1)
  }
  const submitBaseline = async (v: any) => {
    // 先更新患者档案（身高/性别/生日）
    await api.put('/patient-app/profile', {
      gender: profile.gender,
      birth_date: profile.birth_date,
      height_cm: profile.height_cm,
    }, { headers: { 'x-role': 'patient' } })
    await api.put('/patient-app/baseline', {
      baseline_date: dayjs().format('YYYY-MM-DD'),
      baseline_weight_kg: v.baseline_weight_kg,
      waist_cm: v.waist_cm,
      primary_path: v.primary_path,
      comorbidities: v.comorbidities || [],
      weight_loss_history: v.weight_loss_history,
    }, { headers: { 'x-role': 'patient' } })
    message.success('初采完成')
    nav('/patient/home')
  }

  return (
    <div style={{ maxWidth: 520, margin: '24px auto' }}>
      <Card>
        <Steps current={step} items={[{ title: '基本信息' }, { title: '当前状态' }]} style={{ marginBottom: 24 }} />
        {step === 0 && (
          <Form layout="vertical" onFinish={submitProfile} initialValues={{ gender: 'F' }}>
            <Form.Item label="性别" name="gender" rules={[{ required: true }]}>
              <Radio.Group><Radio value="F">女</Radio><Radio value="M">男</Radio><Radio value="Other">其他</Radio></Radio.Group>
            </Form.Item>
            <Form.Item label="出生日期" name="birth_date" rules={[{ required: true }]}><DatePicker style={{ width: '100%' }} /></Form.Item>
            <Form.Item label="身高 (cm)" name="height_cm" rules={[{ required: true }]}><InputNumber min={100} max={250} style={{ width: '100%' }} /></Form.Item>
            <Button type="primary" htmlType="submit" block size="large">下一步</Button>
          </Form>
        )}
        {step === 1 && (
          <Form layout="vertical" onFinish={submitBaseline}>
            <Form.Item label="当前体重 (kg)" name="baseline_weight_kg" rules={[{ required: true }]}><InputNumber min={20} max={300} style={{ width: '100%' }} /></Form.Item>
            <Form.Item label="腰围 (cm)" name="waist_cm"><InputNumber min={40} max={250} style={{ width: '100%' }} /></Form.Item>
            <Form.Item label="减重路径" name="primary_path" rules={[{ required: true }]}>
              <Select options={Object.entries(PATH_LABEL).map(([v, l]) => ({ value: v, label: l }))} />
            </Form.Item>
            <Form.Item label="共病（可多选）" name="comorbidities">
              <Checkbox.Group options={COMORBIDITIES} />
            </Form.Item>
            <Form.Item label="既往减重经历" name="weight_loss_history"><Input.TextArea rows={2} placeholder="如：节食、运动、用过的药物等" /></Form.Item>
            <Button onClick={() => setStep(0)} style={{ marginRight: 8 }}>上一步</Button>
            <Button type="primary" htmlType="submit" size="large">完成</Button>
          </Form>
        )}
      </Card>
    </div>
  )
}
