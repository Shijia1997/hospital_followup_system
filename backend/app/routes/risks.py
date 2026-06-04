from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas, auth as auth_mod
from ..database import get_db
from ..services import risk_engine

router = APIRouter(prefix="/api", tags=["risks"])


@router.get("/risks", response_model=List[schemas.RiskOut])
def list_all_risks(
    status: Optional[str] = "active",
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    q = db.query(models.RiskLabel)
    if status:
        q = q.filter(models.RiskLabel.status == status)
    return q.order_by(models.RiskLabel.triggered_at.desc()).all()


@router.post("/risks/{rid}/action")
def risk_action(
    rid: str,
    payload: schemas.RiskAction,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    r = db.query(models.RiskLabel).filter(models.RiskLabel.id == rid).first()
    if not r:
        raise HTTPException(404, "风险标签不存在")
    if payload.action == "acknowledge":
        r.status = "acknowledged"
        r.acknowledged_by = doctor.id
        r.acknowledged_at = datetime.utcnow()
    elif payload.action == "resolve":
        r.status = "resolved"
        r.resolved_at = datetime.utcnow()
    elif payload.action == "dismiss":
        r.status = "dismissed"
        r.resolved_at = datetime.utcnow()
    else:
        raise HTTPException(400, "不支持的操作")
    if payload.doctor_action:
        r.doctor_action = payload.doctor_action
    if payload.next_followup_date:
        r.next_followup_date = payload.next_followup_date
    db.commit()
    return {"ok": True, "status": r.status}


@router.post("/risks/scan")
def trigger_scan(
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    n = risk_engine.scan_all(db)
    return {"scanned": n}


# ---------- 阈值配置 ----------
@router.get("/admin/thresholds", response_model=List[schemas.ThresholdItem])
def list_thresholds(
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    return db.query(models.ConfigThreshold).all()


@router.put("/admin/thresholds/{key}")
def update_threshold(
    key: str, value: dict,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    row = db.query(models.ConfigThreshold).filter(models.ConfigThreshold.key == key).first()
    if not row:
        raise HTTPException(404, "配置项不存在")
    row.value = value
    db.commit()
    return {"ok": True, "key": key, "value": row.value}
