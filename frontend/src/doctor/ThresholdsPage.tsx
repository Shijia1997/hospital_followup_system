import { useEffect, useState } from 'react'
import { Card, Table, Input, Button, message } from 'antd'
import api from '../api'

export default function ThresholdsPage() {
  const [rows, setRows] = useState<any[]>([])
  const [edits, setEdits] = useState<Record<string, string>>({})

  const load = async () => {
    const { data } = await api.get('/admin/thresholds')
    setRows(data)
    setEdits(Object.fromEntries(data.map((r: any) => [r.key, JSON.stringify(r.value)])))
  }
  useEffect(() => { load() }, [])

  const save = async (key: string) => {
    try {
      const value = JSON.parse(edits[key])
      await api.put(`/admin/thresholds/${key}`, value)
      message.success('已保存')
      load()
    } catch (e: any) {
      message.error('JSON 格式错误')
    }
  }

  return (
    <Card title="风险阈值配置">
      <Table rowKey="key" dataSource={rows} pagination={false}
        columns={[
          { title: 'Key', dataIndex: 'key', width: 240 },
          { title: '说明', dataIndex: 'description' },
          { title: '值 (JSON)', dataIndex: 'key',
            render: (k: string) => <Input value={edits[k]} onChange={e => setEdits({ ...edits, [k]: e.target.value })} />,
          },
          { title: '操作', width: 100, render: (_, r) => <Button type="link" onClick={() => save(r.key)}>保存</Button> },
        ]}
      />
    </Card>
  )
}
