import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Numeric, Date, DateTime, Boolean, ForeignKey, JSON, Text, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from .database import Base


def _uuid():
    return str(uuid.uuid4())


class Doctor(Base):
    __tablename__ = "doctor"
    id = Column(String(36), primary_key=True, default=_uuid)
    name = Column(String(64), nullable=False)
    phone = Column(String(20), unique=True, nullable=False)
    role = Column(String(16), default="doctor")
    department = Column(String(64))
    password_hash = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class PatientInvite(Base):
    __tablename__ = "patient_invite"
    id = Column(String(36), primary_key=True, default=_uuid)
    doctor_id = Column(String(36), ForeignKey("doctor.id"), nullable=False)
    phone = Column(String(20), nullable=False)
    name = Column(String(64))
    primary_path = Column(String(32))
    token = Column(String(64), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    consumed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)


class Patient(Base):
    __tablename__ = "patient"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_no = Column(String(32), unique=True, nullable=False)
    name = Column(String(64), nullable=False)
    name_masked = Column(String(64))
    phone = Column(String(20), unique=True)
    gender = Column(String(8), nullable=False)
    birth_date = Column(Date)
    height_cm = Column(Numeric(5, 1))
    enrolled_at = Column(Date, nullable=False)
    source = Column(String(32))
    doctor_id = Column(String(36), ForeignKey("doctor.id"))
    team = Column(String(64))
    consent_status = Column(String(16), default="pending")
    consent_signed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    doctor = relationship("Doctor")
    baseline = relationship("BaselineAssessment", uselist=False, back_populates="patient", cascade="all, delete-orphan")
    surgery = relationship("Surgery", uselist=False, back_populates="patient", cascade="all, delete-orphan")
    medications = relationship("Medication", back_populates="patient", cascade="all, delete-orphan")
    followups = relationship("Followup", back_populates="patient", cascade="all, delete-orphan", order_by="Followup.followup_date")
    labs = relationship("LabResult", back_populates="patient", cascade="all, delete-orphan", order_by="LabResult.lab_date")
    reports = relationship("PatientReport", back_populates="patient", cascade="all, delete-orphan", order_by="PatientReport.report_date")
    risks = relationship("RiskLabel", back_populates="patient", cascade="all, delete-orphan")


class BaselineAssessment(Base):
    __tablename__ = "baseline_assessment"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), unique=True, nullable=False)
    baseline_date = Column(Date, nullable=False)
    baseline_weight_kg = Column(Numeric(5, 2), nullable=False)
    baseline_bmi = Column(Numeric(5, 2))
    max_weight_kg = Column(Numeric(5, 2))
    waist_cm = Column(Numeric(5, 1))
    waist_height_ratio = Column(Numeric(4, 3))
    hip_cm = Column(Numeric(5, 1))
    waist_hip_ratio = Column(Numeric(4, 3))
    sbp_mmhg = Column(Integer)
    dbp_mmhg = Column(Integer)
    target_weight_kg = Column(Numeric(5, 2))
    primary_path = Column(String(32), nullable=False)  # surgery/medication/combined/lifestyle
    comorbidities = Column(JSON, default=list)
    weight_loss_history = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="baseline")


class Surgery(Base):
    __tablename__ = "surgery"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), unique=True, nullable=False)
    surgery_date = Column(Date, nullable=False)
    surgery_type = Column(String(32), nullable=False)
    pre_op_weight_kg = Column(Numeric(5, 2), nullable=False)
    pre_op_bmi = Column(Numeric(5, 2))
    post_op_complications = Column(Text)
    is_regain = Column(Boolean, default=False)
    needs_re_intervention = Column(String(16))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="surgery")


class Medication(Base):
    __tablename__ = "medication"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), nullable=False)
    drug_name = Column(String(64), nullable=False)
    started_at = Column(Date, nullable=False)
    current_dose = Column(String(64))
    dose_history = Column(JSON, default=list)
    is_regular_use = Column(String(16))
    is_stopped = Column(Boolean, default=False)
    stopped_at = Column(Date)
    stop_reason = Column(String(255))
    main_adverse_effects = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="medications")


class Followup(Base):
    __tablename__ = "followup"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), nullable=False)
    followup_date = Column(Date, nullable=False)
    days_since_baseline = Column(Integer)
    current_weight_kg = Column(Numeric(5, 2), nullable=False)
    current_bmi = Column(Numeric(5, 2))
    current_waist_cm = Column(Numeric(5, 1))
    current_waist_height_ratio = Column(Numeric(4, 3))
    treatment_status = Column(String(32))
    is_under_management = Column(Boolean, default=True)
    is_lost_followup = Column(Boolean, default=False)
    main_issue = Column(Text)
    doctor_note = Column(Text)
    weight_loss_kg = Column(Numeric(5, 2))
    twl_pct = Column(Numeric(5, 2))
    bmi_change = Column(Numeric(5, 2))
    waist_change_cm = Column(Numeric(5, 1))
    days_since_last_followup = Column(Integer)
    source = Column(String(16), default="doctor")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="followups")
    __table_args__ = (Index("idx_followup_patient_date", "patient_id", "followup_date"),)


class LabResult(Base):
    __tablename__ = "lab_result"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), nullable=False)
    lab_date = Column(Date, nullable=False)
    fasting_glucose = Column(Numeric(6, 2))
    hba1c = Column(Numeric(5, 2))
    total_cholesterol = Column(Numeric(5, 2))
    triglyceride = Column(Numeric(5, 2))
    ldl_c = Column(Numeric(5, 2))
    hdl_c = Column(Numeric(5, 2))
    alt = Column(Numeric(6, 1))
    ast = Column(Numeric(6, 1))
    ggt = Column(Numeric(6, 1))
    creatinine = Column(Numeric(6, 1))
    egfr = Column(Numeric(6, 1))
    uric_acid = Column(Numeric(6, 1))
    albumin = Column(Numeric(5, 2))
    hemoglobin = Column(Numeric(5, 1))
    ferritin = Column(Numeric(7, 2))
    vitamin_b12 = Column(Numeric(7, 2))
    vitamin_d_25oh = Column(Numeric(6, 2))
    raw_image_url = Column(Text)
    source = Column(String(16), default="doctor")
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="labs")
    __table_args__ = (Index("idx_lab_patient_date", "patient_id", "lab_date"),)


class PatientReport(Base):
    __tablename__ = "patient_report"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), nullable=False)
    report_date = Column(Date, nullable=False)
    current_weight_kg = Column(Numeric(5, 2))
    current_waist_cm = Column(Numeric(5, 1))
    appetite_change = Column(String(16))
    satiety = Column(String(16))
    nausea_vomiting = Column(String(16))
    acid_reflux = Column(String(16))
    diarrhea = Column(String(16))
    constipation = Column(String(16))
    fatigue_dizziness = Column(String(16))
    protein_intake = Column(String(16))
    supplement_adherence = Column(String(16))
    medication_adherence = Column(String(16))
    exercise_status = Column(String(16))
    main_difficulty = Column(Text)
    needs_doctor_contact = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="reports")
    __table_args__ = (Index("idx_report_patient_date", "patient_id", "report_date"),)


class RiskLabel(Base):
    __tablename__ = "risk_label"
    id = Column(String(36), primary_key=True, default=_uuid)
    patient_id = Column(String(36), ForeignKey("patient.id"), nullable=False)
    label_type = Column(String(32), nullable=False)
    severity = Column(String(8), default="medium")
    triggered_at = Column(DateTime, default=datetime.utcnow)
    trigger_snapshot = Column(JSON)
    status = Column(String(16), default="active")  # active/acknowledged/resolved/dismissed
    acknowledged_by = Column(String(36), ForeignKey("doctor.id"))
    acknowledged_at = Column(DateTime)
    resolved_at = Column(DateTime)
    doctor_action = Column(Text)
    next_followup_date = Column(Date)

    patient = relationship("Patient", back_populates="risks")
    __table_args__ = (
        UniqueConstraint("patient_id", "label_type", "status", name="uq_risk_patient_type_status"),
        Index("idx_risk_status_severity", "status", "severity"),
    )


class ConfigThreshold(Base):
    __tablename__ = "config_threshold"
    key = Column(String(64), primary_key=True)
    value = Column(JSON, nullable=False)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True, autoincrement=True)
    actor_type = Column(String(16))
    actor_id = Column(String(36))
    action = Column(String(64), nullable=False)
    target_table = Column(String(64))
    target_id = Column(String(36))
    payload = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
