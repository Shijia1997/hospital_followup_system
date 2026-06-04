import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { Card, Descriptions, Tag, Tabs, Button, Space, Modal, Form, Input, InputNumber, DatePicker, Select, message, Table, Timeline, Typography, Row, Col, Statistic, Empty } from 'antd'
import dayjs from 'dayjs'
import ReactECharts from 'echarts-for-react'
import api, { RISK_LABELS, PATH_LABEL, LAB_FIELDS } from '../api'

export default function PatientDetail() {
  const { id } = useParams<{ id: string }>()
  const [data, setData] = useState<any>(null)
  const [followupOpen, setFollowupOpen] = useState(false)
  const [labOpen, setLabOpen] = useState(false)
  const [riskOpen, setRiskOpen] = useState<any>(null)
  const [fuForm] = Form.useForm()
  const [labForm] = Form.useForm()
  const [rkForm] = Form.useForm()

  const load = async () => {
    const { data: d } = await api.get(`/patients/${id}`)
    setData(d)
  }
  useEffect(() => { load() }, [id])

  if (!data) return <Empty />

  const p = data.patient
  const baseline = data.baseline
  const fus = data.followups || []
  const labs = data.labs || []
  const reports = data.reports || []
  const risks = data.risks || []
  const lastFu = fus[fus.length - 1]
  const lastLab = labs[labs.length - 1]

  // 时间线（混合排序）
  const events = [
    ...fus.map((f: any) => ({ type: 'followup', date: f.followup_date, payload: f })),
    ...labs.map((l: any) => ({ type: 'lab', date: l.lab_date, payload: l })),
    ...reports.map((r: any) => ({ type: 'report', date: r.report_date, payload: r })),
  ].sort((a, b) => b.date.localeCompare(a.date))

  const weightSeries = fus.map((f: any) => ({ date: f.followup_date, weight: Number(f.current_weight_kg), bmi: f.current_bmi, twl: f.twl_pct, source: f.source }))

  const trendOption = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['体重(kg)', 'BMI', '%TWL'] },
    grid: { left: 50, right: 50, top: 50, bottom: 30 },
    xAxis: { type: 'category', data: weightSeries.map((s: any) => s.date) },
    yAxis: [
      { type: 'value', name: 'kg/BMI', position: 'left' },
      { type: 'value', name: '%TWL', position: 'right' },
    ],
    series: [
      { name: '体重(kg)', type: 'line', data: weightSeries.map((s: any) => s.weight), smooth: true,
        markPoint: baseline ? { data: [{ name: '基线', coord: [baseline.baseline_date, baseline.baseline_weight_kg] }] } : undefined },
      { name: 'BMI', type: 'line', data: weightSeries.map((s: any) => s.bmi), smooth: true },
      { name: '%TWL', type: 'line', yAxisIndex: 1, data: weightSeries.map((s: any) => s.twl), smooth: true },
    ],
  }

  const submitFollowup = async (v: any) => {
    v.followup_date = v.followup_date.format('YYYY-MM-DD')
    await api.post(`/patients/${id}/followups`, v)
    message.success('已新增随访')
    setFollowupOpen(false); fuForm.resetFields(); load()
  }

  const submitLab = async (v: any) => {
    v.lab_date = v.lab_date.format('YYYY-MM-DD')
    await api.post(`/patients/${id}/labs`, v)
    message.success('已录入化验')
    setLabOpen(false); labForm.resetFields(); load()
  }

  const handleRiskAction = async (action: string, v?: any) => {
    if (!riskOpen) return
    await api.post(`/risks/${riskOpen.id}/action`, {
      action,
      doctor_action: v?.doctor_action,
      next_followup_date: v?.next_followup_date ? v.next_followup_date.format('YYYY-MM-DD') : undefined,
    })
    message.success('风险已处理')
    setRiskOpen(null); rkForm.resetFields(); load()
  }

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      {/* 摘要卡片 */}
      <Card>
        <Descriptions title={`${p.name}（${p.patient_no}）`} column={4} size="small">
          <Descriptions.Item label="性别">{p.gender === 'F' ? '女' : '男'}</Descriptions.Item>
          <Descriptions.Item label="身高">{p.height_cm || '—'} cm</Descriptions.Item>
          <Descriptions.Item label="出生日期">{p.birth_date || '—'}</Descriptions.Item>
          <Descriptions.Item label="建档日">{p.enrolled_at}</Descriptions.Item>
          <Descriptions.Item label="干预路径">{baseline ? (PATH_LABEL[baseline.primary_path] || baseline.primary_path) : '—'}</Descriptions.Item>
          <Descriptions.Item label="知情同意">{p.consent_status === 'agreed' ? '已签署' : '待签署'}</Descriptions.Item>
        </Descriptions>
        <Row gutter={16} style={{ marginTop: 16 }}>
          <Col span={5}><Statistic title="当前体重" value={lastFu?.current_weight_kg || '—'} suffix="kg" /></Col>
          <Col span={5}><Statistic title="当前 BMI" value={lastFu?.current_bmi || '—'} /></Col>
          <Col span={5}><Statistic title="%TWL" value={lastFu?.twl_pct || '—'} suffix="%" valueStyle={{ color: '#1677ff' }} /></Col>
          <Col span={5}><Statistic title="最近随访" value={lastFu?.followup_date || '—'} /></Col>
          <Col span={4}><Statistic title="风险数" value={risks.length} valueStyle={{ color: risks.length > 0 ? '#cf1322' : '#3f8600' }} /></Col>
        </Row>
        <div className="tag-row" style={{ marginTop: 12 }}>
          {risks.map((r: any) => (
            <Tag key={r.id} color={RISK_LABELS[r.label_type]?.color} style={{ cursor: 'pointer' }}
              onClick={() => setRiskOpen(r)}>
              {RISK_LABELS[r.label_type]?.name || r.label_type}
              {r.severity === 'high' ? ' · 高' : ''}
            </Tag>
          ))}
          {risks.length === 0 && <Tag color="green">无活跃风险</Tag>}
        </div>
        <Space style={{ marginTop: 16 }}>
          <Button type="primary" onClick={() => setFollowupOpen(true)}>新增随访</Button>
          <Button onClick={() => setLabOpen(true)}>录入化验</Button>
        </Space>
      </Card>

      {/* 趋势图 */}
      <Card title="趋势">
        {weightSeries.length > 0
          ? <ReactECharts option={trendOption} style={{ height: 320 }} />
          : <Empty description="暂无随访数据" />}
      </Card>

      {/* 时间线 */}
      <Card title="时间线">
        {events.length === 0 ? <Empty /> : (
          <Timeline items={events.slice(0, 30).map((e: any) => ({
            color: e.type === 'followup' ? 'blue' : e.type === 'lab' ? 'gold' : 'green',
            children: (
              <div>
                <b>{e.date}</b>
                <Tag style={{ marginLeft: 8 }}>{e.type === 'followup' ? '随访' : e.type === 'lab' ? '化验' : '患者填报'}</Tag>
                {e.type === 'followup' && (
                  <span>　体重 {e.payload.current_weight_kg} kg · BMI {e.payload.current_bmi} · %TWL {e.payload.twl_pct}{e.payload.doctor_note ? `　备注：${e.payload.doctor_note}` : ''}{e.payload.main_issue ? `　问题：${e.payload.main_issue}` : ''}</span>
                )}
                {e.type === 'lab' && (
                  <span>
                    {(e.payload.abnormal || []).length > 0
                      ? <> 异常项：{e.payload.abnormal.map((a: any) => `${LAB_FIELDS.find(f => f.key === a.item)?.name || a.item}=${a.value}`).join('，')}</>
                      : <> 全部正常</>}
                  </span>
                )}
                {e.type === 'report' && (
                  <span>
                    　体重 {e.payload.current_weight_kg || '—'} kg · 蛋白摄入 {e.payload.protein_intake || '—'} · 药物依从 {e.payload.medication_adherence || '—'}
                    {e.payload.needs_doctor_contact ? ' · ⚠ 希望联系' : ''}
                  </span>
                )}
              </div>
            ),
          }))} />
        )}
      </Card>

      {/* 化验明细 */}
      <Card title="最近化验">
        {lastLab ? (
          <Table size="small" pagination={false} dataSource={LAB_FIELDS.map(f => ({
            key: f.key, name: f.name, unit: f.unit, value: lastLab[f.key],
            abn: (lastLab.abnormal || []).find((a: any) => a.item === f.key),
          })).filter(r => r.value != null)}
            columns={[
              { title: '项目', dataIndex: 'name', width: 140 },
              { title: '数值', dataIndex: 'value', render: (v, r) => <span style={{ color: r.abn ? '#cf1322' : '#000', fontWeight: r.abn ? 600 : 400 }}>{v} {r.unit}</span> },
              { title: '状态', dataIndex: 'abn', render: (a) => a ? <Tag color="red">{a.direction === 'high' ? '偏高' : '偏低'}</Tag> : <Tag color="green">正常</Tag> },
            ]}
          />
        ) : <Empty description="暂无化验记录" />}
      </Card>

      {/* 新增随访 */}
      <Modal open={followupOpen} title="新增随访" onCancel={() => setFollowupOpen(false)} footer={null} destroyOnClose>
        <Form layout="vertical" form={fuForm} onFinish={submitFollowup} initialValues={{ followup_date: dayjs(), treatment_status: '继续中' }}>
          <Form.Item label="随访日期" name="followup_date" rules={[{ required: true }]}><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Form.Item label="当前体重 (kg)" name="current_weight_kg" rules={[{ required: true }]}><InputNumber min={20} max={300} style={{ width: '100%' }} /></Form.Item>
          <Form.Item label="当前腰围 (cm)" name="current_waist_cm"><InputNumber min={40} max={250} style={{ width: '100%' }} /></Form.Item>
          <Form.Item label="治疗状态" name="treatment_status">
            <Select options={['继续中', '调整中', '已停止', '观察'].map(v => ({ value: v, label: v }))} />
          </Form.Item>
          <Form.Item label="当前主要问题" name="main_issue"><Input /></Form.Item>
          <Form.Item label="医生备注" name="doctor_note"><Input.TextArea rows={2} /></Form.Item>
          <Button type="primary" htmlType="submit" block>保存</Button>
        </Form>
      </Modal>

      {/* 录入化验 */}
      <Modal open={labOpen} title="录入化验" onCancel={() => setLabOpen(false)} footer={null} destroyOnClose width={680}>
        <Form layout="vertical" form={labForm} onFinish={submitLab} initialValues={{ lab_date: dayjs() }}>
          <Form.Item label="化验日期" name="lab_date" rules={[{ required: true }]}><DatePicker style={{ width: '100%' }} /></Form.Item>
          <Row gutter={12}>
            {LAB_FIELDS.map(f => (
              <Col span={8} key={f.key}>
                <Form.Item label={`${f.name} (${f.unit})`} name={f.key}>
                  <InputNumber style={{ width: '100%' }} />
                </Form.Item>
              </Col>
            ))}
          </Row>
          <Button type="primary" htmlType="submit" block>保存（自动触发风险扫描）</Button>
        </Form>
      </Modal>

      {/* 风险处理 */}
      <Modal open={!!riskOpen} title={`处理风险：${riskOpen ? (RISK_LABELS[riskOpen.label_type]?.name || riskOpen.label_type) : ''}`} onCancel={() => setRiskOpen(null)} footer={null} destroyOnClose>
        {riskOpen && (
          <>
            <Typography.Paragraph>触发时间：{dayjs(riskOpen.triggered_at).format('YYYY-MM-DD HH:mm')}</Typography.Paragraph>
            <Typography.Paragraph>触发依据：<pre style={{ background: '#f5f5f5', padding: 8 }}>{JSON.stringify(riskOpen.trigger_snapshot, null, 2)}</pre></Typography.Paragraph>
            <Form layout="vertical" form={rkForm}>
              <Form.Item label="处理备注" name="doctor_action"><Input.TextArea rows={2} /></Form.Item>
              <Form.Item label="下次随访计划" name="next_followup_date"><DatePicker style={{ width: '100%' }} /></Form.Item>
            </Form>
            <Space>
              <Button onClick={() => rkForm.validateFields().then(v => handleRiskAction('acknowledge', v))}>已知悉</Button>
              <Button type="primary" onClick={() => rkForm.validateFields().then(v => handleRiskAction('resolve', v))}>已处理</Button>
              <Button danger onClick={() => rkForm.validateFields().then(v => handleRiskAction('dismiss', v))}>搁置</Button>
            </Space>
          </>
        )}
      </Modal>
    </Space>
  )
}
