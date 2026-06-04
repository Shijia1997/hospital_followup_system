"""计算字段：BMI、腰高比、腰臀比、%TWL、距基线天数等。"""
from datetime import date
from typing import Optional


def bmi(weight_kg: Optional[float], height_cm: Optional[float]) -> Optional[float]:
    if not weight_kg or not height_cm:
        return None
    h = float(height_cm) / 100.0
    if h <= 0:
        return None
    return round(float(weight_kg) / (h * h), 2)


def whr(waist_cm: Optional[float], height_cm: Optional[float]) -> Optional[float]:
    if not waist_cm or not height_cm:
        return None
    return round(float(waist_cm) / float(height_cm), 3)


def waist_hip(waist_cm: Optional[float], hip_cm: Optional[float]) -> Optional[float]:
    if not waist_cm or not hip_cm:
        return None
    return round(float(waist_cm) / float(hip_cm), 3)


def twl_pct(baseline_weight: Optional[float], current_weight: Optional[float]) -> Optional[float]:
    if not baseline_weight or not current_weight:
        return None
    return round((float(baseline_weight) - float(current_weight)) / float(baseline_weight) * 100.0, 2)


def days_between(a: Optional[date], b: Optional[date]) -> Optional[int]:
    if not a or not b:
        return None
    return (a - b).days
