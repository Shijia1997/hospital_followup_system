from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from .. import models, schemas, auth as auth_mod
from ..database import get_db
from ..services import calc, risk_engine

router = APIRouter(prefix="/api/patients", tags=["patients"])


def _ensure_doctor_access(doctor: models.Doctor, patient: models.Patient):
    if doctor.role == "admin":
        return
    # Demo 暂不严格限制，只在非负责医生时仍可读，但写操作可校验
    return


def _patient_list_item(p: models.Patient) -> schemas.PatientListItem:
    last_fu = p.followups[-1] if p.followups else None
    risks_active = [r for r in p.risks if r.status in ("active", "acknowledged")]
    wants_contact = False
    if p.reports:
        wants_contact = bool(p.reports[-1].needs_doctor_contact)
    return schemas.PatientListItem(
        id=p.id,
        patient_no=p.patient_no,
        name=p.name,
        name_masked=p.name_masked,
        gender=p.gender,
        birth_date=p.birth_date,
        primary_path=p.baseline.primary_path if p.baseline else None,
        last_followup_date=last_fu.followup_date if last_fu else None,
        current_weight_kg=float(last_fu.current_weight_kg) if last_fu else None,
        twl_pct=float(last_fu.twl_pct) if last_fu and last_fu.twl_pct is not None else None,
        risk_count=len(risks_active),
        risks=[r.label_type for r in risks_active],
        high_severity=any(r.severity == "high" for r in risks_active),
        wants_contact=wants_contact,
    )


@router.get("", response_model=List[schemas.PatientListItem])
def list_patients(
    q: Optional[str] = None,
    risk: Optional[str] = None,
    path: Optional[str] = None,
    mine: bool = False,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    query = db.query(models.Patient)
    if mine:
        query = query.filter(models.Patient.doctor_id == doctor.id)
    if q:
        query = query.filter(models.Patient.name.like(f"%{q}%"))
    patients = query.all()
    items = [_patient_list_item(p) for p in patients]
    if risk:
        items = [it for it in items if risk in it.risks]
    if path:
        items = [it for it in items if it.primary_path == path]
    # 排序：希望联系 > 高严重 > 风险数量
    items.sort(key=lambda it: (not it.wants_contact, not it.high_severity, -it.risk_count))
    return items


@router.post("", response_model=schemas.PatientBase)
def create_patient(
    payload: schemas.PatientCreate,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    max_no = db.query(models.Patient).count() + 1
    p = models.Patient(
        patient_no=f"P{max_no:04d}",
        name=payload.name,
        name_masked=(payload.name[0] + "**") if payload.name else None,
        gender=payload.gender,
        birth_date=payload.birth_date,
        height_cm=payload.height_cm,
        phone=payload.phone,
        enrolled_at=date.today(),
        source=payload.source,
        doctor_id=doctor.id,
        consent_status="pending",
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.get("/{pid}")
def get_patient(pid: str, doctor: models.Doctor = Depends(auth_mod.get_current_doctor), db: Session = Depends(get_db)):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    return {
        "patient": schemas.PatientBase.model_validate(p).model_dump(),
        "baseline": schemas.BaselineOut.model_validate(p.baseline).model_dump() if p.baseline else None,
        "surgery": schemas.SurgeryOut.model_validate(p.surgery).model_dump() if p.surgery else None,
        "medications": [schemas.MedicationOut.model_validate(m).model_dump() for m in p.medications],
        "followups": [schemas.FollowupOut.model_validate(f).model_dump() for f in p.followups],
        "labs": [
            {**schemas.LabOut.model_validate(l).model_dump(),
             "abnormal": risk_engine.lab_abnormal_items(l)}
            for l in p.labs
        ],
        "reports": [schemas.ReportOut.model_validate(r).model_dump() for r in p.reports],
        "risks": [schemas.RiskOut.model_validate(r).model_dump() for r in p.risks if r.status in ("active", "acknowledged")],
    }


@router.patch("/{pid}", response_model=schemas.PatientBase)
def update_patient(
    pid: str, payload: schemas.PatientUpdate,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    data = payload.model_dump(exclude_none=True)
    for k, v in data.items():
        setattr(p, k, v)
    db.commit()
    db.refresh(p)
    return p


# ---------- Baseline ----------
@router.put("/{pid}/baseline", response_model=schemas.BaselineOut)
def upsert_baseline(
    pid: str, payload: schemas.BaselineIn,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    b = p.baseline or models.BaselineAssessment(patient_id=pid)
    for k, v in payload.model_dump().items():
        setattr(b, k, v)
    b.baseline_bmi = calc.bmi(b.baseline_weight_kg, p.height_cm)
    b.waist_height_ratio = calc.whr(b.waist_cm, p.height_cm)
    b.waist_hip_ratio = calc.waist_hip(b.waist_cm, b.hip_cm)
    if not p.baseline:
        db.add(b)
    db.commit()
    db.refresh(b)
    return b


# ---------- Surgery ----------
@router.put("/{pid}/surgery", response_model=schemas.SurgeryOut)
def upsert_surgery(
    pid: str, payload: schemas.SurgeryIn,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    s = p.surgery or models.Surgery(patient_id=pid)
    for k, v in payload.model_dump().items():
        setattr(s, k, v)
    s.pre_op_bmi = calc.bmi(s.pre_op_weight_kg, p.height_cm)
    if not p.surgery:
        db.add(s)
    db.commit()
    db.refresh(s)
    return s


# ---------- Medication ----------
@router.post("/{pid}/medications", response_model=schemas.MedicationOut)
def add_medication(
    pid: str, payload: schemas.MedicationIn,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    m = models.Medication(patient_id=pid, **payload.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


# ---------- Followup ----------
def _compute_followup(p: models.Patient, fu: models.Followup, db: Session):
    fu.current_bmi = calc.bmi(fu.current_weight_kg, p.height_cm)
    fu.current_waist_height_ratio = calc.whr(fu.current_waist_cm, p.height_cm)
    if p.baseline:
        fu.days_since_baseline = calc.days_between(fu.followup_date, p.baseline.baseline_date)
        fu.weight_loss_kg = float(p.baseline.baseline_weight_kg) - float(fu.current_weight_kg)
        fu.twl_pct = calc.twl_pct(p.baseline.baseline_weight_kg, fu.current_weight_kg)
        fu.bmi_change = (float(fu.current_bmi) - float(p.baseline.baseline_bmi)) if fu.current_bmi and p.baseline.baseline_bmi else None
        if fu.current_waist_cm and p.baseline.waist_cm:
            fu.waist_change_cm = float(fu.current_waist_cm) - float(p.baseline.waist_cm)
    # days_since_last_followup
    prev = (
        db.query(models.Followup)
        .filter(models.Followup.patient_id == p.id, models.Followup.id != fu.id, models.Followup.followup_date < fu.followup_date)
        .order_by(desc(models.Followup.followup_date))
        .first()
    )
    if prev:
        fu.days_since_last_followup = (fu.followup_date - prev.followup_date).days


@router.post("/{pid}/followups", response_model=schemas.FollowupOut)
def add_followup(
    pid: str, payload: schemas.FollowupIn,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    fu = models.Followup(patient_id=pid, source="doctor", **payload.model_dump())
    db.add(fu)
    db.flush()
    _compute_followup(p, fu, db)
    db.commit()
    risk_engine.scan_patient(db, p)
    db.commit()
    db.refresh(fu)
    return fu


# ---------- Lab ----------
@router.post("/{pid}/labs", response_model=schemas.LabOut)
def add_lab(
    pid: str, payload: schemas.LabIn,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    p = db.query(models.Patient).filter(models.Patient.id == pid).first()
    if not p:
        raise HTTPException(404, "患者不存在")
    lab = models.LabResult(patient_id=pid, source="doctor", **payload.model_dump())
    db.add(lab)
    db.commit()
    db.refresh(lab)
    risk_engine.scan_patient(db, p)
    db.commit()
    out = schemas.LabOut.model_validate(lab).model_dump()
    out["abnormal"] = risk_engine.lab_abnormal_items(lab)
    return out


# ---------- Risks ----------
@router.get("/{pid}/risks", response_model=List[schemas.RiskOut])
def list_risks(
    pid: str,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.RiskLabel)
        .filter(models.RiskLabel.patient_id == pid, models.RiskLabel.status.in_(("active", "acknowledged")))
        .all()
    )
