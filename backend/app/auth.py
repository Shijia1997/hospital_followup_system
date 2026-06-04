import hashlib
import hmac
import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status, Header
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import Doctor, Patient


def hash_password(password: str) -> str:
    """PBKDF2-SHA256，Demo 用，避免 bcrypt 兼容问题。"""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return f"pbkdf2${salt.hex()}${digest.hex()}"


def verify_password(plain: str, hashed: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = hashed.split("$")
        if scheme != "pbkdf2":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, 100_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_token(subject: str, role: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=settings.jwt_expire_hours)
    payload = {"sub": subject, "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_alg)


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_alg])


def _bearer(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未授权")
    return authorization.split(" ", 1)[1]


def get_current_doctor(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Doctor:
    token = _bearer(authorization)
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    if payload.get("role") not in ("doctor", "admin", "manager"):
        raise HTTPException(status_code=403, detail="非医生账号")
    doctor = db.query(Doctor).filter(Doctor.id == payload["sub"]).first()
    if not doctor or not doctor.is_active:
        raise HTTPException(status_code=401, detail="医生不存在或已停用")
    return doctor


def get_current_patient(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> Patient:
    token = _bearer(authorization)
    try:
        payload = decode_token(token)
    except JWTError:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    if payload.get("role") != "patient":
        raise HTTPException(status_code=403, detail="非患者账号")
    patient = db.query(Patient).filter(Patient.id == payload["sub"]).first()
    if not patient:
        raise HTTPException(status_code=401, detail="患者不存在")
    return patient
