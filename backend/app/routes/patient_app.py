"""患者端 API：邀请绑定后患者本人调用。"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas, auth as auth_mod
from ..database import get_db
from ..services import calc, risk_engine

router = APIRouter(prefix="/api/patient-app", tags=["patient-app"])


@router.put("/profile")
def update_self(
    payload: schemas.PatientUpdate,
    patient: models.Patient = Depends(auth_mod.get_current_patient),
    db: Session = Depends(get_db),
):
    data = payload.model_dump(exclude_none=True)
    for k, v in data.items():
        setattr(patient, k, v)
    db.commit()
    return {"ok": True}


@router.put("/baseline", response_model=schemas.BaselineOut)
def upsert_baseline(
    payload: schemas.BaselineIn,
    patient: models.Patient = Depends(auth_mod.get_current_patient),
    db: Session = Depends(get_db),
):
    b = patient.baseline or models.BaselineAssessment(patient_id=patient.id)
    for k, v in payload.model_dump().items():
        setattr(b, k, v)
    b.baseline_bmi = calc.bmi(b.baseline_weight_kg, patient.height_cm)
    b.waist_height_ratio = calc.whr(b.waist_cm, patient.height_cm)
    b.waist_hip_ratio = calc.waist_hip(b.waist_cm, b.hip_cm)
    if not patient.baseline:
        db.add(b)
    db.commit()
    db.refresh(b)
    return b


@router.post("/reports", response_model=schemas.ReportOut)
def submit_report(
    payload: schemas.ReportIn,
    patient: models.Patient = Depends(auth_mod.get_current_patient),
    db: Session = Depends(get_db),
):
    r = models.PatientReport(patient_id=patient.id, **payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    # 同步写一个轻量 followup（标记 source=patient），便于趋势图统一展示
    if payload.current_weight_kg:
        fu = models.Followup(
            patient_id=patient.id,
            followup_date=payload.report_date,
            current_weight_kg=payload.current_weight_kg,
            current_waist_cm=payload.current_waist_cm,
            source="patient",
            treatment_status="自报",
        )
        db.add(fu)
        db.flush()
        # 计算字段
        fu.current_bmi = calc.bmi(fu.current_weight_kg, patient.height_cm)
        fu.current_waist_height_ratio = calc.whr(fu.current_waist_cm, patient.height_cm)
        if patient.baseline:
            fu.days_since_baseline = calc.days_between(fu.followup_date, patient.baseline.baseline_date)
            fu.weight_loss_kg = float(patient.baseline.baseline_weight_kg) - float(fu.current_weight_kg)
            fu.twl_pct = calc.twl_pct(patient.baseline.baseline_weight_kg, fu.current_weight_kg)
        db.commit()
    risk_engine.scan_patient(db, patient)
    db.commit()
    return r


@router.get("/reports")
def my_reports(
    patient: models.Patient = Depends(auth_mod.get_current_patient),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(models.PatientReport)
        .filter(models.PatientReport.patient_id == patient.id)
        .order_by(models.PatientReport.report_date.desc())
        .all()
    )
    return [schemas.ReportOut.model_validate(r).model_dump() for r in rows]


@router.get("/home")
def home_summary(
    patient: models.Patient = Depends(auth_mod.get_current_patient),
    db: Session = Depends(get_db),
):
    last_report = (
        db.query(models.PatientReport)
        .filter(models.PatientReport.patient_id == patient.id)
        .order_by(models.PatientReport.report_date.desc())
        .first()
    )
    last_fu = (
        db.query(models.Followup)
        .filter(models.Followup.patient_id == patient.id)
        .order_by(models.Followup.followup_date.desc())
        .first()
    )
    doctor = db.query(models.Doctor).filter(models.Doctor.id == patient.doctor_id).first()
    cur_weight = float(last_fu.current_weight_kg) if last_fu else None
    cur_bmi = float(last_fu.current_bmi) if last_fu and last_fu.current_bmi else None
    days_since_report = (datetime.utcnow().date() - last_report.report_date).days if last_report else None
    return {
        "patient": {
            "name": patient.name,
            "gender": patient.gender,
            "height_cm": float(patient.height_cm) if patient.height_cm else None,
            "primary_path": patient.baseline.primary_path if patient.baseline else None,
        },
        "current": {
            "weight_kg": cur_weight,
            "bmi": cur_bmi,
            "last_report_date": last_report.report_date.isoformat() if last_report else None,
            "days_since_last_report": days_since_report,
        },
        "doctor": {"name": doctor.name if doctor else None, "department": doctor.department if doctor else None},
        "todo_report": days_since_report is None or days_since_report >= 7,
    }
