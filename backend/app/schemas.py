from datetime import date, datetime
from typing import Optional, List, Any
from pydantic import BaseModel, ConfigDict


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Auth ----------
class DoctorLogin(BaseModel):
    phone: str
    password: str


class TokenResp(BaseModel):
    token: str
    role: str
    name: str
    user_id: str


class InviteCreate(BaseModel):
    phone: str
    name: Optional[str] = None
    primary_path: Optional[str] = "lifestyle"


class InviteResp(BaseModel):
    token: str
    invite_url: str
    expires_at: datetime


class PatientVerify(BaseModel):
    token: str
    phone: str
    sms_code: str


# ---------- Patient ----------
class PatientBase(ORMBase):
    id: str
    patient_no: str
    name: str
    name_masked: Optional[str] = None
    gender: str
    birth_date: Optional[date] = None
    height_cm: Optional[float] = None
    phone: Optional[str] = None
    enrolled_at: date
    source: Optional[str] = None
    doctor_id: Optional[str] = None
    consent_status: str


class PatientCreate(BaseModel):
    name: str
    gender: str
    phone: Optional[str] = None
    birth_date: Optional[date] = None
    height_cm: Optional[float] = None
    source: Optional[str] = "门诊"


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    gender: Optional[str] = None
    birth_date: Optional[date] = None
    height_cm: Optional[float] = None
    phone: Optional[str] = None


# ---------- Baseline ----------
class BaselineIn(BaseModel):
    baseline_date: date
    baseline_weight_kg: float
    max_weight_kg: Optional[float] = None
    waist_cm: Optional[float] = None
    hip_cm: Optional[float] = None
    sbp_mmhg: Optional[int] = None
    dbp_mmhg: Optional[int] = None
    target_weight_kg: Optional[float] = None
    primary_path: str
    comorbidities: List[str] = []
    weight_loss_history: Optional[str] = None


class BaselineOut(ORMBase, BaselineIn):
    id: str
    baseline_bmi: Optional[float] = None
    waist_height_ratio: Optional[float] = None
    waist_hip_ratio: Optional[float] = None


# ---------- Surgery ----------
class SurgeryIn(BaseModel):
    surgery_date: date
    surgery_type: str
    pre_op_weight_kg: float
    post_op_complications: Optional[str] = None
    is_regain: Optional[bool] = False


class SurgeryOut(ORMBase, SurgeryIn):
    id: str
    pre_op_bmi: Optional[float] = None


# ---------- Medication ----------
class MedicationIn(BaseModel):
    drug_name: str
    started_at: date
    current_dose: Optional[str] = None
    is_regular_use: Optional[str] = None
    is_stopped: Optional[bool] = False
    stopped_at: Optional[date] = None
    stop_reason: Optional[str] = None
    main_adverse_effects: List[str] = []


class MedicationOut(ORMBase, MedicationIn):
    id: str


# ---------- Followup ----------
class FollowupIn(BaseModel):
    followup_date: date
    current_weight_kg: float
    current_waist_cm: Optional[float] = None
    treatment_status: Optional[str] = None
    is_under_management: Optional[bool] = True
    main_issue: Optional[str] = None
    doctor_note: Optional[str] = None


class FollowupOut(ORMBase, FollowupIn):
    id: str
    current_bmi: Optional[float] = None
    current_waist_height_ratio: Optional[float] = None
    days_since_baseline: Optional[int] = None
    weight_loss_kg: Optional[float] = None
    twl_pct: Optional[float] = None
    bmi_change: Optional[float] = None
    waist_change_cm: Optional[float] = None
    days_since_last_followup: Optional[int] = None
    is_lost_followup: bool = False
    source: str = "doctor"


# ---------- Lab ----------
class LabIn(BaseModel):
    lab_date: date
    fasting_glucose: Optional[float] = None
    hba1c: Optional[float] = None
    total_cholesterol: Optional[float] = None
    triglyceride: Optional[float] = None
    ldl_c: Optional[float] = None
    hdl_c: Optional[float] = None
    alt: Optional[float] = None
    ast: Optional[float] = None
    ggt: Optional[float] = None
    creatinine: Optional[float] = None
    egfr: Optional[float] = None
    uric_acid: Optional[float] = None
    albumin: Optional[float] = None
    hemoglobin: Optional[float] = None
    ferritin: Optional[float] = None
    vitamin_b12: Optional[float] = None
    vitamin_d_25oh: Optional[float] = None


class LabOut(ORMBase, LabIn):
    id: str
    source: str = "doctor"
    abnormal: List[dict] = []


# ---------- Patient report ----------
class ReportIn(BaseModel):
    report_date: date
    current_weight_kg: Optional[float] = None
    current_waist_cm: Optional[float] = None
    appetite_change: Optional[str] = None
    satiety: Optional[str] = None
    nausea_vomiting: Optional[str] = None
    acid_reflux: Optional[str] = None
    diarrhea: Optional[str] = None
    constipation: Optional[str] = None
    fatigue_dizziness: Optional[str] = None
    protein_intake: Optional[str] = None
    supplement_adherence: Optional[str] = None
    medication_adherence: Optional[str] = None
    exercise_status: Optional[str] = None
    main_difficulty: Optional[str] = None
    needs_doctor_contact: Optional[bool] = False


class ReportOut(ORMBase, ReportIn):
    id: str


# ---------- Risk ----------
class RiskOut(ORMBase):
    id: str
    patient_id: str
    label_type: str
    severity: str
    status: str
    triggered_at: datetime
    trigger_snapshot: Optional[Any] = None
    doctor_action: Optional[str] = None
    next_followup_date: Optional[date] = None


class RiskAction(BaseModel):
    action: str  # acknowledge / resolve / dismiss
    doctor_action: Optional[str] = None
    next_followup_date: Optional[date] = None


# ---------- Patient list ----------
class PatientListItem(ORMBase):
    id: str
    patient_no: str
    name: str
    name_masked: Optional[str] = None
    gender: str
    birth_date: Optional[date] = None
    primary_path: Optional[str] = None
    last_followup_date: Optional[date] = None
    current_weight_kg: Optional[float] = None
    twl_pct: Optional[float] = None
    risk_count: int = 0
    risks: List[str] = []
    high_severity: bool = False
    wants_contact: bool = False


# ---------- Threshold ----------
class ThresholdItem(ORMBase):
    key: str
    value: Any
    description: Optional[str] = None
