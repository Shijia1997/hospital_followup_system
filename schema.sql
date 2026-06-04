-- ============================================================================
-- 项目A 第一阶段 数据库 Schema (PostgreSQL 15)
-- 基于 Copy of 项目A第一阶段字段_Demo-0525.xlsx 字段表
-- 约定：所有时间戳带时区(TIMESTAMPTZ)；软删除使用 deleted_at；
--      计算字段（BMI/腰高比/%TWL等）由后端服务计算并落库，便于查询与扫描。
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================================
-- 0. 字典与配置
-- ============================================================================

-- 枚举字典：性别、患者来源、共病、减重路径、手术方式、症状程度等
CREATE TABLE dict_enum (
    id              SERIAL PRIMARY KEY,
    category        VARCHAR(64)  NOT NULL,        -- 例如 gender / patient_source / comorbidity
    code            VARCHAR(64)  NOT NULL,
    label           VARCHAR(128) NOT NULL,
    sort_order      INT          DEFAULT 0,
    is_active       BOOLEAN      DEFAULT TRUE,
    UNIQUE (category, code)
);

-- 化验参考区间（本院标准，按性别/年龄段可扩展）
CREATE TABLE lab_reference_range (
    id              SERIAL PRIMARY KEY,
    item_code       VARCHAR(64)  NOT NULL,        -- 对应 lab_result 列名
    gender          VARCHAR(8),                   -- M/F/NULL=通用
    age_min         INT,
    age_max         INT,
    lower_bound     NUMERIC(10,3),
    upper_bound     NUMERIC(10,3),
    unit            VARCHAR(32),
    note            TEXT,
    UNIQUE (item_code, gender, age_min, age_max)
);

-- 风险标签阈值配置
CREATE TABLE config_threshold (
    key             VARCHAR(64)  PRIMARY KEY,     -- 例如 lost_followup_days / regain_pct
    value           JSONB        NOT NULL,
    description     TEXT,
    updated_at      TIMESTAMPTZ  DEFAULT NOW(),
    updated_by      UUID
);

-- ============================================================================
-- 1. 用户与权限
-- ============================================================================

CREATE TABLE doctor (
    id              UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    name            VARCHAR(64)  NOT NULL,
    phone           VARCHAR(20)  UNIQUE NOT NULL,
    role            VARCHAR(16)  NOT NULL DEFAULT 'doctor',  -- doctor/manager/admin
    department      VARCHAR(64),
    password_hash   VARCHAR(255),
    is_active       BOOLEAN      DEFAULT TRUE,
    created_at      TIMESTAMPTZ  DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);

-- 患者邀请记录（医生发起 → 患者绑定）
CREATE TABLE patient_invite (
    id              UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    doctor_id       UUID         NOT NULL REFERENCES doctor(id),
    phone           VARCHAR(20)  NOT NULL,
    token           VARCHAR(64)  UNIQUE NOT NULL,
    expires_at      TIMESTAMPTZ  NOT NULL,
    consumed_at     TIMESTAMPTZ,
    created_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================================
-- 2. 患者主索引（对应 Excel：患者主索引 10 项）
-- ============================================================================

CREATE TABLE patient (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_no              VARCHAR(32)  UNIQUE NOT NULL,           -- 患者唯一ID（业务编号）
    name                    VARCHAR(64)  NOT NULL,                   -- 姓名
    name_masked             VARCHAR(64),                             -- 脱敏姓名（如 张**）
    phone                   VARCHAR(20)  UNIQUE,                     -- 手机号
    gender                  VARCHAR(8)   NOT NULL,                   -- M/F/Other
    birth_date              DATE,
    height_cm               NUMERIC(5,1),                            -- 身高 cm
    enrolled_at             DATE         NOT NULL,                   -- 建档日期
    source                  VARCHAR(32),                             -- 患者来源（门诊/外院转入/老患者等）
    doctor_id               UUID         REFERENCES doctor(id),      -- 负责医生
    team                    VARCHAR(64),                             -- 管理团队
    consent_status          VARCHAR(16)  DEFAULT 'pending',          -- pending/agreed/withdrawn
    consent_signed_at       TIMESTAMPTZ,
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  DEFAULT NOW(),
    deleted_at              TIMESTAMPTZ
);

CREATE INDEX idx_patient_doctor ON patient(doctor_id) WHERE deleted_at IS NULL;
CREATE INDEX idx_patient_phone  ON patient(phone);

-- ============================================================================
-- 3. 基线医学评估（对应 Excel：基线医学评估 14 项）
-- ============================================================================

CREATE TABLE baseline_assessment (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL UNIQUE REFERENCES patient(id),
    baseline_date           DATE         NOT NULL,
    baseline_weight_kg      NUMERIC(5,2) NOT NULL,
    baseline_bmi            NUMERIC(5,2) NOT NULL,                   -- 系统计算
    max_weight_kg           NUMERIC(5,2),                            -- 最高体重 P1
    waist_cm                NUMERIC(5,1),
    waist_height_ratio      NUMERIC(4,3),                            -- 系统计算
    hip_cm                  NUMERIC(5,1),
    waist_hip_ratio         NUMERIC(4,3),                            -- 系统计算
    sbp_mmhg                INT,
    dbp_mmhg                INT,
    target_weight_kg        NUMERIC(5,2),                            -- 减重目标 P1
    primary_path            VARCHAR(32)  NOT NULL,                   -- 主要减重路径：surgery/medication/combined/lifestyle
    comorbidities           JSONB        DEFAULT '[]'::jsonb,        -- 主要共病（多选枚举）
    weight_loss_history     TEXT,                                    -- 既往减重史 P1
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================================
-- 4. 强干预-手术（对应 Excel：强干预-手术 7 项；1:1，可空）
-- ============================================================================

CREATE TABLE surgery (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL UNIQUE REFERENCES patient(id),
    surgery_date            DATE         NOT NULL,
    surgery_type            VARCHAR(32)  NOT NULL,                   -- SG/RYGB/OAGB/...
    pre_op_weight_kg        NUMERIC(5,2) NOT NULL,
    pre_op_bmi              NUMERIC(5,2) NOT NULL,                   -- 系统计算
    post_op_complications   TEXT,                                    -- 术后主要并发症 P1
    is_regain               BOOLEAN      DEFAULT FALSE,              -- 是否复重 P1（系统计算+医生确认）
    needs_re_intervention   VARCHAR(16),                             -- 是否需要再次医学干预 P2
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  DEFAULT NOW()
);

-- ============================================================================
-- 5. 强干预-药物（对应 Excel：强干预-药物 8 项；1:N，按疗程）
-- ============================================================================

CREATE TABLE medication (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL REFERENCES patient(id),
    drug_name               VARCHAR(64)  NOT NULL,                   -- 司美格鲁肽/替尔泊肽/...
    started_at              DATE         NOT NULL,
    current_dose            VARCHAR(64),                             -- 例如 "0.5mg / 周"
    dose_history            JSONB        DEFAULT '[]'::jsonb,        -- [{date, dose, note}]
    is_regular_use          VARCHAR(16),                             -- 是/偶尔/否
    is_stopped              BOOLEAN      DEFAULT FALSE,
    stopped_at              DATE,
    stop_reason             VARCHAR(255),                            -- 停药原因 P1
    main_adverse_effects    JSONB        DEFAULT '[]'::jsonb,        -- 多选枚举
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_medication_patient ON medication(patient_id, started_at DESC);

-- ============================================================================
-- 6. 随访纵向数据（对应 Excel：随访纵向数据 17 项；1:N，时间序列）
-- ============================================================================

CREATE TABLE followup (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL REFERENCES patient(id),
    followup_date           DATE         NOT NULL,
    days_since_baseline     INT,                                     -- 系统计算
    current_weight_kg       NUMERIC(5,2) NOT NULL,
    current_bmi             NUMERIC(5,2),                            -- 系统计算
    current_waist_cm        NUMERIC(5,1),
    current_waist_height_ratio NUMERIC(4,3),                         -- 系统计算
    treatment_status        VARCHAR(32),                             -- 当前治疗状态枚举
    is_under_management     BOOLEAN      DEFAULT TRUE,
    is_lost_followup        BOOLEAN      DEFAULT FALSE,
    main_issue              TEXT,
    doctor_note             TEXT,
    weight_loss_kg          NUMERIC(5,2),                            -- 系统计算
    twl_pct                 NUMERIC(5,2),                            -- 系统计算 %TWL
    bmi_change              NUMERIC(5,2),                            -- 系统计算
    waist_change_cm         NUMERIC(5,1),                            -- 系统计算
    days_since_last_followup INT,                                    -- 系统计算
    last_valid_followup_at  DATE,                                    -- 系统计算（来自维护字段）
    source                  VARCHAR(16) DEFAULT 'doctor',            -- doctor/patient/import
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_followup_patient_date ON followup(patient_id, followup_date DESC);

-- ============================================================================
-- 7. 实验室检查（对应 Excel：实验室检查 15 项；1:N）
-- ============================================================================

CREATE TABLE lab_result (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL REFERENCES patient(id),
    lab_date                DATE         NOT NULL,
    fasting_glucose         NUMERIC(6,2),                            -- 空腹血糖
    hba1c                   NUMERIC(5,2),                            -- HbA1c
    total_cholesterol       NUMERIC(5,2),                            -- 总胆固醇
    triglyceride            NUMERIC(5,2),                            -- 甘油三酯
    ldl_c                   NUMERIC(5,2),
    hdl_c                   NUMERIC(5,2),
    alt                     NUMERIC(6,1),
    ast                     NUMERIC(6,1),
    ggt                     NUMERIC(6,1),                            -- P2
    creatinine              NUMERIC(6,1),                            -- 肌酐 P1
    egfr                    NUMERIC(6,1),                            -- P1
    uric_acid               NUMERIC(6,1),
    albumin                 NUMERIC(5,2),                            -- 白蛋白
    hemoglobin              NUMERIC(5,1),                            -- 血红蛋白
    ferritin                NUMERIC(7,2),                            -- 铁蛋白 P2
    vitamin_b12             NUMERIC(7,2),                            -- 维生素B12 P2
    vitamin_d_25oh          NUMERIC(6,2),                            -- 25-OH维生素D P2
    raw_image_url           TEXT,                                    -- 化验单原图（二期 OCR 用）
    source                  VARCHAR(16) DEFAULT 'doctor',            -- doctor/patient/import/ocr
    created_at              TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_lab_patient_date ON lab_result(patient_id, lab_date DESC);

-- ============================================================================
-- 8. 患者端续采（对应 Excel：患者端续采 16 项；1:N）
-- ============================================================================

CREATE TABLE patient_report (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL REFERENCES patient(id),
    report_date             DATE         NOT NULL,
    current_weight_kg       NUMERIC(5,2),
    current_waist_cm        NUMERIC(5,1),
    appetite_change         VARCHAR(16),    -- 食欲变化：增/减/无变化
    satiety                 VARCHAR(16),    -- 饱腹感
    nausea_vomiting         VARCHAR(16),    -- 无/轻/中/重
    acid_reflux             VARCHAR(16),
    diarrhea                VARCHAR(16),
    constipation            VARCHAR(16),
    fatigue_dizziness       VARCHAR(16),
    protein_intake          VARCHAR(16),    -- 蛋白摄入：充足/一般/不足
    supplement_adherence    VARCHAR(16),    -- 维生素/补剂依从性
    medication_adherence    VARCHAR(16),    -- 药物依从性
    exercise_status         VARCHAR(16),    -- 运动执行情况 P1
    main_difficulty         TEXT,           -- 当前最大困难 P1
    needs_doctor_contact    BOOLEAN DEFAULT FALSE,
    created_at              TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_report_patient_date ON patient_report(patient_id, report_date DESC);

-- ============================================================================
-- 9. 风险标签
-- ============================================================================

CREATE TABLE risk_label (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id              UUID         NOT NULL REFERENCES patient(id),
    label_type              VARCHAR(32)  NOT NULL,
        -- lost_followup / regain / insufficient_loss / adverse_symptom
        -- / nutrition_risk / adherence_drop / lab_abnormal
    severity                VARCHAR(8)   DEFAULT 'medium',           -- low/medium/high
    triggered_at            TIMESTAMPTZ  DEFAULT NOW(),
    trigger_snapshot        JSONB,                                   -- 触发时字段快照
    status                  VARCHAR(16)  DEFAULT 'active',           -- active/acknowledged/resolved/dismissed
    acknowledged_by         UUID         REFERENCES doctor(id),
    acknowledged_at         TIMESTAMPTZ,
    resolved_at             TIMESTAMPTZ,
    doctor_action           TEXT,                                    -- 医生处理建议
    next_followup_date      DATE,                                    -- 下次随访计划
    UNIQUE (patient_id, label_type, status)                          -- 同一类型同一状态不重复
);

CREATE INDEX idx_risk_patient_status ON risk_label(patient_id, status);
CREATE INDEX idx_risk_status_severity ON risk_label(status, severity);

-- ============================================================================
-- 10. 历史数据导入批次
-- ============================================================================

CREATE TABLE import_batch (
    id                      UUID         PRIMARY KEY DEFAULT uuid_generate_v4(),
    operator_id             UUID         REFERENCES doctor(id),
    target_table            VARCHAR(32)  NOT NULL,
    file_name               VARCHAR(255),
    total_rows              INT,
    success_rows            INT,
    failed_rows             INT,
    error_report            JSONB,                                   -- [{row, field, error}]
    status                  VARCHAR(16),                             -- pending/validated/committed/failed
    created_at              TIMESTAMPTZ  DEFAULT NOW(),
    committed_at            TIMESTAMPTZ
);

-- ============================================================================
-- 11. 审计日志（关键操作留痕）
-- ============================================================================

CREATE TABLE audit_log (
    id                      BIGSERIAL    PRIMARY KEY,
    actor_type              VARCHAR(16),                             -- doctor/patient/system
    actor_id                UUID,
    action                  VARCHAR(64)  NOT NULL,
    target_table            VARCHAR(64),
    target_id               UUID,
    payload                 JSONB,
    created_at              TIMESTAMPTZ  DEFAULT NOW()
);

CREATE INDEX idx_audit_actor ON audit_log(actor_type, actor_id);
CREATE INDEX idx_audit_target ON audit_log(target_table, target_id);

-- ============================================================================
-- 初始化：风险标签阈值默认值
-- ============================================================================
INSERT INTO config_threshold (key, value, description) VALUES
('lost_followup_days',      '{"default": 60}'::jsonb,
    '失访风险：超过 N 天无有效随访则触发'),
('regain_pct_threshold',    '{"default": 5}'::jsonb,
    '复重风险：当前体重相对阶段最低体重上升百分比阈值'),
('regain_consecutive_rises','{"default": 3}'::jsonb,
    '复重风险：连续 N 次环比上升触发'),
('twl_targets',             '{"3M": 5, "6M": 10, "12M": 15, "24M": 20}'::jsonb,
    '减重不足：基线后各时点期望 %TWL 阈值'),
('symptom_consecutive',     '{"default": 2}'::jsonb,
    '症状风险：连续 N 次填报有该症状触发')
ON CONFLICT DO NOTHING;
