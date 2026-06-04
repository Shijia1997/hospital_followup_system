import { Card, Form, InputNumber, Select, Checkbox, Button, Input, Typography, message, Space } from 'antd'
import { useNavigate, Navigate } from 'react-router-dom'
import dayjs from 'dayjs'
import api from '../api'

const SYMPTOM_LEVEL = [
  { value: '无', label: '无' }, { value: '轻', label: '轻度' },
  { value: '中', label: '中度' }, { value: '重', label: '重度' },
]
const TRINARY = [
  { value: '增', label: '增加' }, { value: '减', label: '减少' }, { value: '无变化', label: '无变化' },
]
const SATIETY = [
  { value: '增强', label: '增强' }, { value: '正常', label: '正常' }, { value: '减弱', label: '减弱' },
]
const INTAKE = [
  { value: '充足', label: '充足' }, { value: '一般', label: '一般' }, { value: '不足', label: '不足' },
]
const ADHERE = [
  { value: '好', label: '好' }, { value: '一般', label: '一般' }, { value: '差', label: '差' },
]
const EXERCISE = [
  { value: '3次以上', label: '每周 3 次以上' }, { value: '1-2次', label: '每周 1-2 次' }, { value: '无', label: '无' },
]

export default function PatientReportNew() {
  const nav = useNavigate()
  if (!localStorage.getItem('patient_token')) return <Navigate to="/patient" replace />
  const [form] = Form.useForm()

  const submit = async (v: any) => {
    const payload: any = { ...v, report_date: dayjs().format('YYYY-MM-DD') }
    await api.post('/patient-app/reports', payload, { headers: { 'x-role': 'patient' } })
    message.success('已提交，感谢您的配合')
    nav('/patient/home')
  }

  return (
    <div style={{ maxWidth: 480, margin: '24px auto', padding: '0 12px' }}>
      <Card>
        <Typography.Title level={4}>本周续采</Typography.Title>
        <Typography.Paragraph type="secondary">请如实填写过去 7 天的情况，一屏完成即可。</Typography.Paragraph>
        <Form layout="vertical" form={form} onFinish={submit}>
          <Form.Item label="当前体重 (kg)" name="current_weight_kg" rules={[{ required: true }]}>
            <InputNumber min={20} max={300} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item label="当前腰围 (cm)（建议月频）" name="current_waist_cm"><InputNumber min={40} max={250} style={{ width: '100%' }} /></Form.Item>

          <Typography.Title level={5} style={{ marginTop: 16 }}>症状自检</Typography.Title>
          <Form.Item label="食欲变化" name="appetite_change"><Select options={TRINARY} /></Form.Item>
          <Form.Item label="饱腹感" name="satiety"><Select options={SATIETY} /></Form.Item>
          <Form.Item label="恶心/呕吐" name="nausea_vomiting"><Select options={SYMPTOM_LEVEL} /></Form.Item>
          <Form.Item label="反酸/反流" name="acid_reflux"><Select options={SYMPTOM_LEVEL} /></Form.Item>
          <Form.Item label="腹泻" name="diarrhea"><Select options={SYMPTOM_LEVEL} /></Form.Item>
          <Form.Item label="便秘" name="constipation"><Select options={SYMPTOM_LEVEL} /></Form.Item>
          <Form.Item label="乏力/头晕" name="fatigue_dizziness"><Select options={SYMPTOM_LEVEL} /></Form.Item>

          <Typography.Title level={5} style={{ marginTop: 16 }}>饮食与依从</Typography.Title>
          <Form.Item label="蛋白摄入" name="protein_intake"><Select options={INTAKE} /></Form.Item>
          <Form.Item label="维生素/补剂依从" name="supplement_adherence"><Select options={ADHERE} /></Form.Item>
          <Form.Item label="药物依从（仅药物患者）" name="medication_adherence"><Select options={ADHERE} /></Form.Item>
          <Form.Item label="运动" name="exercise_status"><Select options={EXERCISE} /></Form.Item>

          <Form.Item label="当前最大困难" name="main_difficulty"><Input.TextArea rows={2} placeholder="比如：管不住嘴 / 工作压力大 / 药物副作用…" /></Form.Item>
          <Form.Item name="needs_doctor_contact" valuePropName="checked">
            <Checkbox>希望医生/管理师联系我</Checkbox>
          </Form.Item>
          <Button type="primary" htmlType="submit" block size="large">提交</Button>
        </Form>
      </Card>
    </div>
  )
}
