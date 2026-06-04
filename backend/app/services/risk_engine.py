"""基础风险标签引擎：7 类标签，配置阈值，定时扫描或写入触发。"""
from datetime import date, datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from .. import models

# 化验参考区间（本院占位值，第一阶段可配置化由管理员维护）
LAB_REF = {
    "fasting_glucose":    (3.9, 6.1, "mmol/L"),
    "hba1c":              (4.0, 6.0, "%"),
    "total_cholesterol":  (None, 5.20, "mmol/L"),
    "triglyceride":       (None, 1.70, "mmol/L"),
    "ldl_c":              (None, 3.40, "mmol/L"),
    "hdl_c":              (1.04, None, "mmol/L"),
    "alt":                (None, 40.0, "U/L"),
    "ast":                (None, 40.0, "U/L"),
    "ggt":                (None, 60.0, "U/L"),
    "creatinine":         (44.0, 133.0, "μmol/L"),
    "egfr":               (90.0, None, "mL/min/1.73m²"),
    "uric_acid":          (None, 420.0, "μmol/L"),
    "albumin":            (35.0, None, "g/L"),
    "hemoglobin":         (110.0, None, "g/L"),
    "ferritin":           (15.0, None, "μg/L"),
    "vitamin_b12":        (200.0, None, "pg/mL"),
    "vitamin_d_25oh":     (30.0, None, "ng/mL"),
}

SEVERE_SYMPTOMS = {"中度", "重度", "中", "重"}


def _get_threshold(db: Session, key: str, default):
    row = db.query(models.ConfigThreshold).filter(models.ConfigThreshold.key == key).first()
    if not row or not row.value:
        return default
    v = row.value
    if isinstance(v, dict) and "default" in v:
        return v["default"]
    return v


def _upsert_label(db: Session, patient_id: str, label_type: str, severity: str, snapshot: dict):
    existing = (
        db.query(models.RiskLabel)
        .filter(models.RiskLabel.patient_id == patient_id, models.RiskLabel.label_type == label_type)
        .filter(models.RiskLabel.status.in_(("active", "acknowledged")))
        .first()
    )
    if existing:
        existing.severity = severity
        existing.trigger_snapshot = snapshot
        existing.triggered_at = datetime.utcnow()
        return existing
    lbl = models.RiskLabel(
        patient_id=patient_id,
        label_type=label_type,
        severity=severity,
        trigger_snapshot=snapshot,
        status="active",
    )
    db.add(lbl)
    return lbl


def _close_label(db: Session, patient_id: str, label_type: str):
    db.query(models.RiskLabel).filter(
        models.RiskLabel.patient_id == patient_id,
        models.RiskLabel.label_type == label_type,
        models.RiskLabel.status.in_(("active", "acknowledged")),
    ).update({"status": "resolved", "resolved_at": datetime.utcnow()}, synchronize_session=False)


def lab_abnormal_items(lab: models.LabResult) -> List[dict]:
    items = []
    for code, (lo, hi, unit) in LAB_REF.items():
        v = getattr(lab, code, None)
        if v is None:
            continue
        f = float(v)
        if lo is not None and f < lo:
            items.append({"item": code, "value": f, "ref": [lo, hi], "unit": unit, "direction": "low"})
        elif hi is not None and f > hi:
            items.append({"item": code, "value": f, "ref": [lo, hi], "unit": unit, "direction": "high"})
    return items


def scan_patient(db: Session, patient: models.Patient) -> List[models.RiskLabel]:
    """扫描单个患者的全部风险标签。"""
    today = date.today()
    fixed: List[models.RiskLabel] = []

    # ---- 1. 失访风险 ----
    lost_days_threshold = int(_get_threshold(db, "lost_followup_days", 60))
    last_fu = (
        db.query(models.Followup)
        .filter(models.Followup.patient_id == patient.id)
        .order_by(models.Followup.followup_date.desc())
        .first()
    )
    if last_fu:
        days = (today - last_fu.followup_date).days
        if days > lost_days_threshold:
            fixed.append(_upsert_label(
                db, patient.id, "lost_followup",
                severity="high" if days > lost_days_threshold * 2 else "medium",
                snapshot={"days_since_last": days, "threshold": lost_days_threshold},
            ))
        else:
            _close_label(db, patient.id, "lost_followup")

    # ---- 2. 复重风险 ----
    regain_pct = float(_get_threshold(db, "regain_pct_threshold", 5))
    rises_n = int(_get_threshold(db, "regain_consecutive_rises", 3))
    fus = (
        db.query(models.Followup)
        .filter(models.Followup.patient_id == patient.id)
        .order_by(models.Followup.followup_date.asc())
        .all()
    )
    if len(fus) >= 2:
        min_w = min(float(f.current_weight_kg) for f in fus)
        cur_w = float(fus[-1].current_weight_kg)
        pct_up = (cur_w - min_w) / min_w * 100 if min_w else 0
        rises = 0
        for i in range(len(fus) - 1, 0, -1):
            if float(fus[i].current_weight_kg) > float(fus[i - 1].current_weight_kg):
                rises += 1
            else:
                break
        triggered = pct_up >= regain_pct or rises >= rises_n
        if triggered:
            fixed.append(_upsert_label(
                db, patient.id, "regain",
                severity="high" if pct_up >= regain_pct * 2 else "medium",
                snapshot={"pct_up": round(pct_up, 2), "min_weight": min_w, "current_weight": cur_w, "consecutive_rises": rises},
            ))
        else:
            _close_label(db, patient.id, "regain")

    # ---- 3. 减重不足 ----
    twl_targets = _get_threshold(db, "twl_targets", {"3M": 5, "6M": 10, "12M": 15, "24M": 20})
    if patient.baseline and fus:
        last = fus[-1]
        if last.twl_pct is not None:
            months = (last.followup_date - patient.baseline.baseline_date).days / 30
            target = None
            if months >= 24:
                target = twl_targets.get("24M")
            elif months >= 12:
                target = twl_targets.get("12M")
            elif months >= 6:
                target = twl_targets.get("6M")
            elif months >= 3:
                target = twl_targets.get("3M")
            if target is not None and float(last.twl_pct) < float(target):
                fixed.append(_upsert_label(
                    db, patient.id, "insufficient_loss",
                    severity="medium",
                    snapshot={"twl_pct": float(last.twl_pct), "target": target, "months": round(months, 1)},
                ))
            elif target is not None:
                _close_label(db, patient.id, "insufficient_loss")

    # ---- 4. 症状/不良反应 ----
    sym_n = int(_get_threshold(db, "symptom_consecutive", 2))
    reports = (
        db.query(models.PatientReport)
        .filter(models.PatientReport.patient_id == patient.id)
        .order_by(models.PatientReport.report_date.desc())
        .limit(sym_n)
        .all()
    )
    symptom_fields = ["nausea_vomiting", "acid_reflux", "diarrhea", "constipation", "fatigue_dizziness"]
    flagged_symptoms = []
    if len(reports) >= sym_n:
        for f in symptom_fields:
            if all((getattr(r, f) or "") in SEVERE_SYMPTOMS for r in reports):
                flagged_symptoms.append(f)
    # 或最近一次任一中重度
    if reports:
        for f in symptom_fields:
            if (getattr(reports[0], f) or "") in SEVERE_SYMPTOMS and f not in flagged_symptoms:
                flagged_symptoms.append(f)
    if flagged_symptoms:
        fixed.append(_upsert_label(
            db, patient.id, "adverse_symptom",
            severity="high",
            snapshot={"symptoms": flagged_symptoms, "checked_reports": len(reports)},
        ))
    else:
        _close_label(db, patient.id, "adverse_symptom")

    # ---- 5. 营养风险 ----
    last_lab = (
        db.query(models.LabResult)
        .filter(models.LabResult.patient_id == patient.id)
        .order_by(models.LabResult.lab_date.desc())
        .first()
    )
    last_report = reports[0] if reports else None
    nutrition_reasons = []
    if last_lab:
        if last_lab.albumin and float(last_lab.albumin) < LAB_REF["albumin"][0]:
            nutrition_reasons.append({"item": "albumin", "value": float(last_lab.albumin)})
        if last_lab.hemoglobin and float(last_lab.hemoglobin) < LAB_REF["hemoglobin"][0]:
            nutrition_reasons.append({"item": "hemoglobin", "value": float(last_lab.hemoglobin)})
    if last_report:
        if (last_report.protein_intake or "") in ("不足", "差"):
            nutrition_reasons.append({"item": "protein_intake", "value": last_report.protein_intake})
        if (last_report.supplement_adherence or "") in ("差", "不足"):
            nutrition_reasons.append({"item": "supplement_adherence", "value": last_report.supplement_adherence})
    if nutrition_reasons:
        fixed.append(_upsert_label(
            db, patient.id, "nutrition_risk",
            severity="high" if any(r["item"] in ("albumin", "hemoglobin") for r in nutrition_reasons) else "medium",
            snapshot={"reasons": nutrition_reasons},
        ))
    else:
        _close_label(db, patient.id, "nutrition_risk")

    # ---- 6. 依从性下降 ----
    adherence_issues = []
    if last_report:
        if (last_report.medication_adherence or "") in ("差", "不足"):
            adherence_issues.append("medication")
        if (last_report.supplement_adherence or "") in ("差", "不足"):
            adherence_issues.append("supplement")
    # 续采间隔过长
    if last_report and (today - last_report.report_date).days > 21:
        adherence_issues.append("report_gap")
    if adherence_issues:
        fixed.append(_upsert_label(
            db, patient.id, "adherence_drop",
            severity="medium",
            snapshot={"issues": adherence_issues},
        ))
    else:
        _close_label(db, patient.id, "adherence_drop")

    # ---- 7. 基础化验异常 ----
    if last_lab:
        items = lab_abnormal_items(last_lab)
        if items:
            fixed.append(_upsert_label(
                db, patient.id, "lab_abnormal",
                severity="medium" if len(items) >= 3 else "low",
                snapshot={"lab_date": last_lab.lab_date.isoformat(), "items": items},
            ))
        else:
            _close_label(db, patient.id, "lab_abnormal")

    db.flush()
    return fixed


def scan_all(db: Session) -> int:
    count = 0
    for p in db.query(models.Patient).all():
        scan_patient(db, p)
        count += 1
    db.commit()
    return count
