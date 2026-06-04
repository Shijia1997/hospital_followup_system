import { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Space, message } from 'antd'
import { useNavigate } from 'react-router-dom'
import dayjs from 'dayjs'
import api, { RISK_LABELS } from '../api'

export default function RisksPage() {
  const nav = useNavigate()
  const [rows, setRows] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/risks', { params: { status: 'active' } })
      setRows(data)
    } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  const triggerScan = async () => {
    const { data } = await api.post('/risks/scan')
    message.success(`扫描完成：${data.scanned} 名患者`)
    load()
  }

  return (
    <Card title="风险待办" extra={<Button onClick={triggerScan}>立即扫描全部患者</Button>}>
      <Table rowKey="id" loading={loading} dataSource={rows}
        columns={[
          { title: '类型', dataIndex: 'label_type', render: (v) => <Tag color={RISK_LABELS[v]?.color}>{RISK_LABELS[v]?.name || v}</Tag> },
          { title: '严重度', dataIndex: 'severity', width: 80, render: (v) => v === 'high' ? <Tag color="red">高</Tag> : v === 'low' ? <Tag>低</Tag> : <Tag color="orange">中</Tag> },
          { title: '触发时间', dataIndex: 'triggered_at', width: 160, render: (v) => dayjs(v).format('YYYY-MM-DD HH:mm') },
          { title: '依据', dataIndex: 'trigger_snapshot', render: (v) => <code style={{ fontSize: 12 }}>{JSON.stringify(v).slice(0, 80)}</code> },
          { title: '操作', width: 100, render: (_, r) => <Button type="link" onClick={() => nav(`/doctor/patients/${r.patient_id}`)}>进入患者</Button> },
        ]}
      />
    </Card>
  )
}
