import { useEffect, useState } from 'react'
import { Card, List, Tag, Button, Empty } from 'antd'
import { useNavigate, Navigate } from 'react-router-dom'
import api from '../api'

export default function PatientReports() {
  const nav = useNavigate()
  if (!localStorage.getItem('patient_token')) return <Navigate to="/patient" replace />
  const [rows, setRows] = useState<any[]>([])

  useEffect(() => {
    api.get('/patient-app/reports', { headers: { 'x-role': 'patient' } }).then(r => setRows(r.data))
  }, [])

  return (
    <div style={{ maxWidth: 480, margin: '24px auto', padding: '0 12px' }}>
      <Card title="我的历史填报" extra={<Button onClick={() => nav('/patient/home')}>返回</Button>}>
        {rows.length === 0 ? <Empty /> : (
          <List dataSource={rows} renderItem={(r: any) => (
            <List.Item>
              <List.Item.Meta
                title={<span>{r.report_date} {r.needs_doctor_contact && <Tag color="red">⚠ 希望联系</Tag>}</span>}
                description={
                  <div style={{ fontSize: 12 }}>
                    体重 {r.current_weight_kg || '—'} kg
                    恶心 {r.nausea_vomiting || '—'}
                    反流 {r.acid_reflux || '—'}
                    蛋白摄入 {r.protein_intake || '—'}
                    药物依从 {r.medication_adherence || '—'}
                  </div>
                }
              />
            </List.Item>
          )} />
        )}
      </Card>
    </div>
  )
}
