import { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Input, Select, Space, Modal, Form, message, Typography } from 'antd'
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import api, { RISK_LABELS, PATH_LABEL } from '../api'

export default function PatientList() {
  const nav = useNavigate()
  const [rows, setRows] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [risk, setRisk] = useState<string | undefined>()
  const [path, setPath] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  const [inviteOpen, setInviteOpen] = useState(false)
  const [inviteLink, setInviteLink] = useState<string | null>(null)
  const [form] = Form.useForm()

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await api.get('/patients', { params: { q, risk, path } })
      setRows(data)
    } finally { setLoading(false) }
  }
  useEffect(() => { load() }, [risk, path])

  const onInvite = async (v: any) => {
    const { data } = await api.post('/auth/invite', v)
    const url = `${window.location.origin}${data.invite_url}`
    setInviteLink(url)
  }

  return (
    <div>
      <Card>
        <div style={{ display: 'flex', gap: 12, marginBottom: 16, flexWrap: 'wrap' }}>
          <Input.Search placeholder="姓名/编号" allowClear style={{ width: 200 }} onSearch={(v) => { setQ(v); load() }} />
          <Select placeholder="干预路径" allowClear style={{ width: 140 }} value={path} onChange={setPath}
            options={Object.entries(PATH_LABEL).map(([v, l]) => ({ value: v, label: l }))} />
          <Select placeholder="风险标签" allowClear style={{ width: 160 }} value={risk} onChange={setRisk}
            options={Object.entries(RISK_LABELS).map(([v, l]) => ({ value: v, label: l.name }))} />
          <Button icon={<ReloadOutlined />} onClick={load}>刷新</Button>
          <div style={{ flex: 1 }} />
          <Button type="primary" icon={<PlusOutlined />} onClick={() => { setInviteOpen(true); setInviteLink(null); form.resetFields() }}>
            发起患者邀请
          </Button>
        </div>
        <Table
          rowKey="id" loading={loading} dataSource={rows} size="middle"
          pagination={{ pageSize: 20 }}
          columns={[
            { title: '编号', dataIndex: 'patient_no', width: 80 },
            { title: '姓名', dataIndex: 'name_masked', width: 90, render: (v, r) => v || r.name },
            { title: '性别', dataIndex: 'gender', width: 60, render: (v) => v === 'F' ? '女' : v === 'M' ? '男' : v },
            { title: '干预', dataIndex: 'primary_path', width: 80, render: (v) => v ? <Tag color="blue">{PATH_LABEL[v] || v}</Tag> : '—' },
            { title: '最近随访', dataIndex: 'last_followup_date', width: 110 },
            { title: '当前体重', dataIndex: 'current_weight_kg', width: 100, render: (v) => v ? `${v} kg` : '—' },
            { title: '%TWL', dataIndex: 'twl_pct', width: 80, render: (v) => v != null ? `${v}%` : '—' },
            {
              title: '风险标签', dataIndex: 'risks',
              render: (v: string[], r: any) => (
                <Space size={4} wrap>
                  {r.wants_contact && <Tag color="red">⚠ 希望联系</Tag>}
                  {v.map(k => <Tag key={k} color={RISK_LABELS[k]?.color || 'default'}>{RISK_LABELS[k]?.name || k}</Tag>)}
                  {v.length === 0 && !r.wants_contact && <Tag color="green">无风险</Tag>}
                </Space>
              ),
            },
            {
              title: '操作', width: 80,
              render: (_, r) => <Button type="link" onClick={() => nav(`/doctor/patients/${r.id}`)}>查看</Button>,
            },
          ]}
        />
      </Card>

      <Modal open={inviteOpen} title="发起患者邀请" onCancel={() => setInviteOpen(false)} footer={null}>
        {!inviteLink ? (
          <Form layout="vertical" form={form} onFinish={onInvite}>
            <Form.Item label="患者姓名" name="name" rules={[{ required: true }]}><Input /></Form.Item>
            <Form.Item label="手机号" name="phone" rules={[{ required: true }]}><Input /></Form.Item>
            <Form.Item label="干预路径" name="primary_path" initialValue="lifestyle">
              <Select options={Object.entries(PATH_LABEL).map(([v, l]) => ({ value: v, label: l }))} />
            </Form.Item>
            <Button type="primary" htmlType="submit" block>生成邀请链接</Button>
          </Form>
        ) : (
          <div>
            <Typography.Paragraph>邀请链接（7 天有效，复制发送给患者）：</Typography.Paragraph>
            <Input.TextArea value={inviteLink} rows={2} readOnly />
            <Space style={{ marginTop: 12 }}>
              <Button onClick={() => { navigator.clipboard.writeText(inviteLink); message.success('已复制') }}>复制</Button>
              <Button onClick={() => window.open(inviteLink, '_blank')}>在新窗口打开</Button>
            </Space>
          </div>
        )}
      </Modal>
    </div>
  )
}
