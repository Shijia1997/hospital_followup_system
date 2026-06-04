import axios from 'axios'
import { message } from 'antd'

const api = axios.create({ baseURL: '/api', timeout: 15000 })

api.interceptors.request.use((cfg) => {
  const role = cfg.headers['x-role'] as string | undefined
  // 两端 token 分开存：doctor_token / patient_token
  const token = role === 'patient' ? localStorage.getItem('patient_token') : localStorage.getItem('doctor_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const detail = err?.response?.data?.detail || err.message
    if (err?.response?.status === 401) {
      // 不强制跳转，由页面自行判断
    }
    message.error(detail)
    return Promise.reject(err)
  },
)

export const RISK_LABELS: Record<string, { name: string; color: string }> = {
  lost_followup:      { name: '失访风险', color: 'red' },
  regain:             { name: '复重风险', color: 'volcano' },
  insufficient_loss:  { name: '减重不足', color: 'orange' },
  adverse_symptom:    { name: '症状/不良反应', color: 'red' },
  nutrition_risk:     { name: '营养风险', color: 'magenta' },
  adherence_drop:     { name: '依从性下降', color: 'gold' },
  lab_abnormal:       { name: '化验异常', color: 'blue' },
}

export const PATH_LABEL: Record<string, string> = {
  surgery: '手术',
  medication: '药物',
  combined: '联合',
  lifestyle: '生活方式',
}

export const LAB_FIELDS = [
  { key: 'fasting_glucose',  name: '空腹血糖',   unit: 'mmol/L' },
  { key: 'hba1c',            name: 'HbA1c',     unit: '%' },
  { key: 'total_cholesterol',name: '总胆固醇',   unit: 'mmol/L' },
  { key: 'triglyceride',     name: '甘油三酯',   unit: 'mmol/L' },
  { key: 'ldl_c',            name: 'LDL-C',     unit: 'mmol/L' },
  { key: 'hdl_c',            name: 'HDL-C',     unit: 'mmol/L' },
  { key: 'alt',              name: 'ALT',       unit: 'U/L' },
  { key: 'ast',              name: 'AST',       unit: 'U/L' },
  { key: 'ggt',              name: 'GGT',       unit: 'U/L' },
  { key: 'creatinine',       name: '肌酐',       unit: 'μmol/L' },
  { key: 'egfr',             name: 'eGFR',      unit: 'mL/min/1.73m²' },
  { key: 'uric_acid',        name: '尿酸',       unit: 'μmol/L' },
  { key: 'albumin',          name: '白蛋白',     unit: 'g/L' },
  { key: 'hemoglobin',       name: '血红蛋白',   unit: 'g/L' },
  { key: 'ferritin',         name: '铁蛋白',     unit: 'μg/L' },
  { key: 'vitamin_b12',      name: '维生素B12',  unit: 'pg/mL' },
  { key: 'vitamin_d_25oh',   name: '25-OH-VitD', unit: 'ng/mL' },
]

export default api
