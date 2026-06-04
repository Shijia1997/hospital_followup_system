import secrets
from datetime import datetime, timedelta, date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas, auth as auth_mod
from ..config import settings
from ..database import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Demo 阶段的 mock 短信码：固定 123456，避免接短信网关
DEMO_SMS_CODE = "123456"


@router.post("/login", response_model=schemas.TokenResp)
def doctor_login(payload: schemas.DoctorLogin, db: Session = Depends(get_db)):
    doctor = db.query(models.Doctor).filter(models.Doctor.phone == payload.phone).first()
    if not doctor or not auth_mod.verify_password(payload.password, doctor.password_hash or ""):
        raise HTTPException(status_code=401, detail="手机号或密码错误")
    if not doctor.is_active:
        raise HTTPException(status_code=403, detail="账号已停用")
    token = auth_mod.create_token(doctor.id, doctor.role)
    return schemas.TokenResp(token=token, role=doctor.role, name=doctor.name, user_id=doctor.id)


@router.post("/invite", response_model=schemas.InviteResp)
def create_invite(
    payload: schemas.InviteCreate,
    doctor: models.Doctor = Depends(auth_mod.get_current_doctor),
    db: Session = Depends(get_db),
):
    token = secrets.token_urlsafe(24)
    expires = datetime.utcnow() + timedelta(days=settings.invite_expire_days)
    invite = models.PatientInvite(
        doctor_id=doctor.id,
        phone=payload.phone,
        name=payload.name,
        primary_path=payload.primary_path,
        token=token,
        expires_at=expires,
    )
    db.add(invite)
    db.commit()
    return schemas.InviteResp(
        token=token,
        invite_url=f"/patient/invite?token={token}",
        expires_at=expires,
    )


@router.get("/invite/{token}")
def get_invite_info(token: str, db: Session = Depends(get_db)):
    invite = db.query(models.PatientInvite).filter(models.PatientInvite.token == token).first()
    if not invite:
        raise HTTPException(status_code=404, detail="邀请链接无效")
    if invite.consumed_at:
        raise HTTPException(status_code=410, detail="邀请链接已被使用")
    if invite.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="邀请链接已过期")
    doctor = db.query(models.Doctor).filter(models.Doctor.id == invite.doctor_id).first()
    return {
        "phone": invite.phone,
        "name": invite.name,
        "primary_path": invite.primary_path,
        "doctor_name": doctor.name if doctor else "",
    }


@router.post("/send-sms")
def send_sms(phone: str):
    """Demo 阶段返回固定验证码，前端可直接展示。生产环境替换为短信网关。"""
    return {"phone": phone, "sms_code": DEMO_SMS_CODE, "note": "Demo 固定验证码"}


@router.post("/verify", response_model=schemas.TokenResp)
def patient_verify(payload: schemas.PatientVerify, db: Session = Depends(get_db)):
    if payload.sms_code != DEMO_SMS_CODE:
        raise HTTPException(status_code=400, detail="验证码错误")
    invite = db.query(models.PatientInvite).filter(models.PatientInvite.token == payload.token).first()
    if not invite or invite.consumed_at or invite.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="邀请链接无效或已过期")
    if invite.phone != payload.phone:
        raise HTTPException(status_code=400, detail="手机号与邀请不一致")

    # 复用已存在患者（按 phone）或新建
    patient = db.query(models.Patient).filter(models.Patient.phone == payload.phone).first()
    if not patient:
        max_no = db.query(models.Patient).count() + 1
        patient = models.Patient(
            patient_no=f"P{max_no:04d}",
            name=invite.name or "新患者",
            name_masked=(invite.name[0] + "**") if invite.name else "新**",
            phone=payload.phone,
            gender="Other",
            enrolled_at=date.today(),
            source="邀请注册",
            doctor_id=invite.doctor_id,
            consent_status="agreed",
            consent_signed_at=datetime.utcnow(),
        )
        db.add(patient)
        db.flush()

    invite.consumed_at = datetime.utcnow()
    db.commit()
    token = auth_mod.create_token(patient.id, "patient")
    return schemas.TokenResp(token=token, role="patient", name=patient.name, user_id=patient.id)


@router.get("/me/doctor")
def me_doctor(doctor: models.Doctor = Depends(auth_mod.get_current_doctor)):
    return {"id": doctor.id, "name": doctor.name, "phone": doctor.phone, "role": doctor.role, "department": doctor.department}


@router.get("/me/patient")
def me_patient(patient: models.Patient = Depends(auth_mod.get_current_patient)):
    return {
        "id": patient.id,
        "patient_no": patient.patient_no,
        "name": patient.name,
        "phone": patient.phone,
        "gender": patient.gender,
        "consent_status": patient.consent_status,
    }
