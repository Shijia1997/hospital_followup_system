"""种子数据：1 个医生 + 3 个示例患者（手术/药物/联合），各带基线、随访、化验、续采。"""
from datetime import date, datetime, timedelta
from sqlalchemy.orm import Session
from . import models
from .auth import hash_password
from .database import SessionLocal, Base, engine
from .services import calc, risk_engine


def seed():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        if db.query(models.Doctor).count() > 0:
            print("[seed] 已存在数据，跳过。")
            return

        # ---- 阈值默认值 ----
        thresholds = [
            ("lost_followup_days", {"default": 60}, "失访风险：超过 N 天无有效随访"),
            ("regain_pct_threshold", {"default": 5}, "复重风险：体重相对最低点上升百分比阈值"),
            ("regain_consecutive_rises", {"default": 3}, "复重风险：连续 N 次环比上升触发"),
            ("twl_targets", {"3M": 5, "6M": 10, "12M": 15, "24M": 20}, "减重不足：各时点期望 %TWL"),
            ("symptom_consecutive", {"default": 2}, "症状风险：连续 N 次填报触发"),
        ]
        for k, v, d in thresholds:
            db.add(models.ConfigThreshold(key=k, value=v, description=d))

        # ---- 医生 ----
        doctor = models.Doctor(
            name="张医生",
            phone="13800138000",
            role="doctor",
            department="减重代谢外科",
            password_hash=hash_password("demo1234"),
            is_active=True,
        )
        admin = models.Doctor(
            name="管理员",
            phone="13800138001",
            role="admin",
            department="系统",
            password_hash=hash_password("admin1234"),
            is_active=True,
        )
        db.add_all([doctor, admin])
        db.flush()

        today = date.today()

        def add_patient(no, name, gender, height, baseline_w, baseline_d, primary_path, surgery=None, medication=None,
                        followups=None, labs=None, reports=None):
            p = models.Patient(
                patient_no=no,
                name=name,
                name_masked=name[0] + "**",
                phone=None,
                gender=gender,
                birth_date=date(1985, 1, 1),
                height_cm=height,
                enrolled_at=baseline_d,
                source="历史数据",
                doctor_id=doctor.id,
                consent_status="agreed",
                consent_signed_at=datetime.utcnow(),
            )
            db.add(p)
            db.flush()
            b = models.BaselineAssessment(
                patient_id=p.id,
                baseline_date=baseline_d,
                baseline_weight_kg=baseline_w,
                baseline_bmi=calc.bmi(baseline_w, height),
                waist_cm=110.0,
                waist_height_ratio=calc.whr(110.0, height),
                sbp_mmhg=135, dbp_mmhg=88,
                target_weight_kg=baseline_w - 25,
                primary_path=primary_path,
                comorbidities=["2型糖尿病", "高血压"],
            )
            db.add(b)
            if surgery:
                s = models.Surgery(
                    patient_id=p.id,
                    surgery_date=surgery["date"],
                    surgery_type=surgery["type"],
                    pre_op_weight_kg=surgery["pre_w"],
                    pre_op_bmi=calc.bmi(surgery["pre_w"], height),
                )
                db.add(s)
            if medication:
                m = models.Medication(
                    patient_id=p.id,
                    drug_name=medication["name"],
                    started_at=medication["start"],
                    current_dose=medication.get("dose", "1.0mg/周"),
                    is_regular_use=medication.get("regular", "是"),
                    main_adverse_effects=medication.get("ae", []),
                )
                db.add(m)
            db.flush()
            # followups
            for fu in followups or []:
                f = models.Followup(
                    patient_id=p.id,
                    followup_date=fu["date"],
                    current_weight_kg=fu["w"],
                    current_waist_cm=fu.get("waist", 100.0),
                    treatment_status=fu.get("status", "继续中"),
                    is_under_management=True,
                    main_issue=fu.get("issue"),
                    doctor_note=fu.get("note"),
                    source="doctor",
                )
                db.add(f)
                db.flush()
                f.current_bmi = calc.bmi(f.current_weight_kg, height)
                f.current_waist_height_ratio = calc.whr(f.current_waist_cm, height)
                f.days_since_baseline = (f.followup_date - baseline_d).days
                f.weight_loss_kg = baseline_w - float(f.current_weight_kg)
                f.twl_pct = calc.twl_pct(baseline_w, f.current_weight_kg)
            # labs
            for lab in labs or []:
                l = models.LabResult(patient_id=p.id, **lab)
                db.add(l)
            # reports
            for rp in reports or []:
                r = models.PatientReport(patient_id=p.id, **rp)
                db.add(r)
            db.flush()
            return p

        # 患者 1：手术 + 复重风险
        add_patient(
            "P0001", "李华", "F", 165.0, 105.0, today - timedelta(days=540),
            primary_path="surgery",
            surgery={"date": today - timedelta(days=520), "type": "SG", "pre_w": 104.0},
            followups=[
                {"date": today - timedelta(days=480), "w": 95.0, "waist": 100.0},
                {"date": today - timedelta(days=420), "w": 86.0, "waist": 95.0, "note": "恢复良好"},
                {"date": today - timedelta(days=360), "w": 78.0, "waist": 90.0},
                {"date": today - timedelta(days=240), "w": 75.0, "waist": 87.0},
                {"date": today - timedelta(days=120), "w": 79.0, "waist": 90.0, "issue": "近期饮食控制差"},
                {"date": today - timedelta(days=30), "w": 83.0, "waist": 93.0, "issue": "复重倾向"},
            ],
            labs=[
                {"lab_date": today - timedelta(days=400),
                 "fasting_glucose": 5.6, "hba1c": 5.8, "albumin": 38, "hemoglobin": 125, "ldl_c": 2.8, "uric_acid": 380},
                {"lab_date": today - timedelta(days=60),
                 "fasting_glucose": 6.5, "hba1c": 6.2, "albumin": 32, "hemoglobin": 105, "ldl_c": 3.6, "uric_acid": 450},
            ],
            reports=[
                {"report_date": today - timedelta(days=14), "current_weight_kg": 82.5, "current_waist_cm": 93,
                 "appetite_change": "增", "satiety": "减弱",
                 "nausea_vomiting": "无", "acid_reflux": "轻", "diarrhea": "无", "constipation": "无", "fatigue_dizziness": "轻",
                 "protein_intake": "一般", "supplement_adherence": "差",
                 "main_difficulty": "管不住嘴", "needs_doctor_contact": True},
                {"report_date": today - timedelta(days=7), "current_weight_kg": 83.0, "current_waist_cm": 93,
                 "appetite_change": "增", "satiety": "减弱",
                 "nausea_vomiting": "无", "acid_reflux": "无", "diarrhea": "无", "constipation": "无", "fatigue_dizziness": "轻",
                 "protein_intake": "不足", "supplement_adherence": "差",
                 "main_difficulty": "压力大", "needs_doctor_contact": False},
            ],
        )

        # 患者 2：药物（GLP-1）+ 不良反应
        add_patient(
            "P0002", "王芳", "F", 160.0, 88.0, today - timedelta(days=180),
            primary_path="medication",
            medication={"name": "司美格鲁肽", "start": today - timedelta(days=170),
                        "dose": "1.0mg/周", "ae": ["恶心", "便秘"]},
            followups=[
                {"date": today - timedelta(days=140), "w": 86.0, "waist": 95.0},
                {"date": today - timedelta(days=100), "w": 83.0, "waist": 93.0},
                {"date": today - timedelta(days=60), "w": 81.5, "waist": 92.0, "note": "出现恶心"},
                {"date": today - timedelta(days=15), "w": 80.0, "waist": 91.0},
            ],
            labs=[
                {"lab_date": today - timedelta(days=20),
                 "fasting_glucose": 5.4, "hba1c": 5.6, "albumin": 41, "hemoglobin": 130, "ldl_c": 2.9, "uric_acid": 360},
            ],
            reports=[
                {"report_date": today - timedelta(days=10), "current_weight_kg": 80.5, "current_waist_cm": 91,
                 "appetite_change": "减", "satiety": "增强",
                 "nausea_vomiting": "中", "acid_reflux": "轻", "diarrhea": "无", "constipation": "中", "fatigue_dizziness": "无",
                 "protein_intake": "一般", "supplement_adherence": "一般", "medication_adherence": "好",
                 "main_difficulty": "恶心明显", "needs_doctor_contact": True},
                {"report_date": today - timedelta(days=3), "current_weight_kg": 80.0, "current_waist_cm": 91,
                 "appetite_change": "减", "satiety": "增强",
                 "nausea_vomiting": "中", "acid_reflux": "无", "diarrhea": "无", "constipation": "中", "fatigue_dizziness": "无",
                 "protein_intake": "一般", "supplement_adherence": "一般", "medication_adherence": "好",
                 "main_difficulty": "依旧恶心", "needs_doctor_contact": False},
            ],
        )

        # 患者 3：联合 + 失访风险（>60 天没随访）
        add_patient(
            "P0003", "陈强", "M", 175.0, 120.0, today - timedelta(days=720),
            primary_path="combined",
            surgery={"date": today - timedelta(days=700), "type": "RYGB", "pre_w": 119.0},
            medication={"name": "替尔泊肽", "start": today - timedelta(days=300), "dose": "5mg/周", "ae": []},
            followups=[
                {"date": today - timedelta(days=660), "w": 110.0, "waist": 115.0},
                {"date": today - timedelta(days=540), "w": 95.0, "waist": 105.0},
                {"date": today - timedelta(days=360), "w": 88.0, "waist": 98.0},
                {"date": today - timedelta(days=180), "w": 90.0, "waist": 100.0, "note": "进入平台期"},
                {"date": today - timedelta(days=90), "w": 91.0, "waist": 101.0},  # 距今 90 天 > 60 天阈值
            ],
            labs=[
                {"lab_date": today - timedelta(days=100),
                 "fasting_glucose": 6.0, "hba1c": 6.1, "albumin": 39, "hemoglobin": 120, "ldl_c": 3.2, "uric_acid": 410},
            ],
            reports=[],
        )

        db.commit()
        # 跑一次风险扫描
        risk_engine.scan_all(db)
        db.commit()
        print("[seed] 完成。")
        print("  医生账号：13800138000 / demo1234")
        print("  管理员账号：13800138001 / admin1234")
        print("  示例患者：P0001 李华 / P0002 王芳 / P0003 陈强")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
