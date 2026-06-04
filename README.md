# 项目A 六院减重管理 Demo

双端 Web 应用（患者端 + 医生端），基于 Excel 字段表落地的最小可演示版本。

## 文档

- `PRD.md` — 产品需求文档（背景、流程、字段、风险引擎、架构、里程碑）
- `schema.sql` — PostgreSQL 建表脚本（生产环境用）
- `wireframes.md` — 双端页面线框 + 共用规则 + Demo 走查脚本

## 目录结构

```
backend/         FastAPI + SQLAlchemy + SQLite (Demo) / PostgreSQL (生产)
  app/
    main.py         入口
    config.py       配置
    database.py     连接
    models.py       ORM（11 张表，对应 schema.sql）
    schemas.py      Pydantic
    auth.py         JWT + 密码 hash
    routes/         API 路由
    services/       calc.py（计算字段）、risk_engine.py（7 类风险标签）
    init_data.py    种子脚本：1 医生 + 3 个示例患者
  requirements.txt
frontend/        React + Vite + TS + Ant Design（医生端 + 患者端 共用一套 SPA）
  src/
    App.tsx
    api.ts
    doctor/         医生端页面（Login / PatientList / PatientDetail / RisksPage / ThresholdsPage）
    patient/        患者端页面（Invite / Onboarding / Home / ReportNew / Reports）
start.sh         一键启动脚本
```

## 快速启动

### 一键启动（推荐）

```bash
cd 六院demo
./start.sh
```

打开浏览器：
- 入口（选择端）：http://localhost:5173/
- 医生端登录：http://localhost:5173/doctor
- 患者端入口：http://localhost:5173/patient（需医生先发起邀请获得 token 链接）

### 分别启动

**后端：**
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m app.init_data        # 仅首次：初始化数据库 + 种子数据
.venv/bin/uvicorn app.main:app --port 8765 --reload
```
API 文档：http://127.0.0.1:8765/docs

**前端：**
```bash
cd frontend
npm install
npm run dev
```

## Demo 账号

| 角色 | 手机号 | 密码 |
|---|---|---|
| 医生 | 13800138000 | demo1234 |
| 管理员 | 13800138001 | admin1234 |
| 患者短信验证码（Demo 固定） | — | 123456 |

种子患者：
- `P0001 李华` 手术后，含复重 / 营养 / 化验 / 依从下降 多个风险
- `P0002 王芳` GLP-1 药物，含中度恶心+便秘 → 症状/不良反应风险
- `P0003 陈强` 联合干预，>60 天无随访 → 失访风险 + 化验异常

## Demo 走查脚本

按这个顺序操作可一遍覆盖核心能力：

1. 医生登录 → 进入「患者列表」，看到 3 名患者，按风险排序；
2. 点 `P0002 王芳` 进入详情 → 看趋势图、时间线、最近化验、活跃风险标签；
3. 点击红色「症状/不良反应」标签 → 弹出风险处理弹窗 → 写处理建议 + 下次随访日 → 「已处理」；
4. 在详情页「新增随访」录入一笔体重 → 系统自动算 %TWL / BMI / 距上次随访天数 → 触发风险重扫；
5. 在详情页「录入化验」填入异常值（例如 ALT=80） → 标红显示，触发 `lab_abnormal` 标签；
6. 回到「风险待办」 → 看到新增/已处理的标签；点「立即扫描全部患者」可强制全量重扫；
7. 进入「阈值配置」 → 把 `lost_followup_days` 改成 30 → 保存 → 再次扫描 → P0003 可能变成失访；
8. 回到「患者列表」 → 「发起患者邀请」 → 填手机号/姓名 → 复制邀请链接 → 新窗口打开 → 进入患者端初采；
9. 患者端完成初采 → 进入首页 → 「填写续采」 → 勾选「希望医生联系」+ 选中度恶心 → 提交；
10. 医生端刷新患者列表 → 该患者出现「⚠ 希望联系」红标置顶。

## API 速览

### 认证 (`/api/auth`)
- `POST /login` 医生登录 → `{token, role, name}`
- `POST /invite` 医生发起患者邀请（需 token）
- `GET  /invite/{token}` 患者获取邀请信息（公开）
- `POST /send-sms?phone=...` Mock 短信验证码（固定 `123456`）
- `POST /verify` 患者凭 token+手机号+验证码绑定 → 患者 token
- `GET  /me/doctor` `GET /me/patient`

### 医生端 (`/api/patients`)
- `GET    /` 患者列表（支持 q/risk/path/mine 筛选，自动按风险排序）
- `POST   /` 新建患者
- `GET    /{id}` 患者全档案（baseline/surgery/medications/followups/labs/reports/risks）
- `PATCH  /{id}` 更新基础信息
- `PUT    /{id}/baseline` 建立/更新基线（自动算 BMI、腰高比、腰臀比）
- `PUT    /{id}/surgery` 建立/更新手术
- `POST   /{id}/medications` 新增药物疗程
- `POST   /{id}/followups` 新增随访（自动算 %TWL/BMI 变化等 + 触发风险扫描）
- `POST   /{id}/labs` 录入化验（自动算异常 + 触发风险扫描）
- `GET    /{id}/risks` 患者活跃风险

### 风险 + 阈值 (`/api`)
- `GET  /risks?status=active`
- `POST /risks/{id}/action` `{action: acknowledge|resolve|dismiss, doctor_action, next_followup_date}`
- `POST /risks/scan` 强制全量扫描
- `GET  /admin/thresholds` `PUT /admin/thresholds/{key}`

### 患者端 (`/api/patient-app`)
- `PUT  /profile`
- `PUT  /baseline`
- `POST /reports` 续采（自动也写一笔 source=patient 的随访 + 触发风险扫描）
- `GET  /reports`
- `GET  /home` 首页摘要（当前体重/BMI/上次填报/医生信息/是否需续采）

## 切换到 PostgreSQL（生产）

修改 `backend/.env`（或 export 环境变量）：

```
DATABASE_URL=postgresql+psycopg2://user:pass@localhost:5432/six_hospital
```

并把 `backend/requirements.txt` 加入 `psycopg2-binary`，然后用 `schema.sql` 建表（与 ORM 一致）。

## 已知简化（Demo 范围）

- 短信验证码固定 `123456`，未对接短信网关。
- 密码 hash 用 PBKDF2-SHA256（避开 passlib/bcrypt 兼容问题）；生产建议换成 Argon2 / bcrypt。
- OCR 化验单解析：占位字段 `raw_image_url` 已预留，第一阶段化验全部手填。
- 历史数据导入 UI 未实现 ，后端 `import_batch` 模型已建，可后续补 admin UI。
- 风险扫描使用 SQLAlchemy 同步 + 触发式 + 手动「立即扫描」，未挂 APScheduler 定时任务（一行代码可启用）。
- 数据库：Demo 使用 SQLite（`backend/demo.db`），重置即删除该文件后重跑 `init_data`。

## 下一步（接你 PRD 待确认事项）

1. 拿到本院 14 项化验参考区间表 → 替换 `services/risk_engine.py:LAB_REF`，或迁移到 DB 配置；
2. 拿到 %TWL 各时点阈值 → 在「阈值配置」页面更新 `twl_targets`；
3. 失访阈值是否区分手术/药物 → 评估后扩展 schema；
4. 接入真实短信网关 → 替换 `routes/auth.py:send_sms` 中的 Mock；
5. 接入 OCR → 在「录入化验」页面加上传按钮，调用 OCR API 预填表单。
