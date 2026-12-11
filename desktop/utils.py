import re
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import models


def normalize_ua_phone(raw: str) -> str:
    cleaned = re.sub(r"[\s\-\(\)]", "", raw.strip())
    if re.fullmatch(r"0\d{9}", cleaned):
        cleaned = "+38" + cleaned
    elif re.fullmatch(r"380\d{9}", cleaned):
        cleaned = "+" + cleaned

    if not re.fullmatch(r"\+?[0-9]{10,15}", cleaned):
        raise ValueError("Некоректний формат номера телефону")
    return cleaned


def snap_to_15_min(dt: datetime) -> datetime:
    base = dt.replace(second=0, microsecond=0)
    remainder = base.minute % 15
    if remainder >= 8:
        return base + timedelta(minutes=(15 - remainder))
    return base - timedelta(minutes=remainder)


def check_doctor_conflict(
    db: Session,
    doctor_uuid: str,
    target_dt: datetime,
    exclude_uuid: str | None = None,
) -> bool:
    snapped_target = snap_to_15_min(target_dt)
    query = db.query(models.Appointment).filter(
        models.Appointment.doctor_uuid == doctor_uuid,
        models.Appointment.status.notin_(["rejected", "cancelled"]),
    )
    if exclude_uuid:
        query = query.filter(models.Appointment.uuid != exclude_uuid)

    for item in query.all():
        try:
            existing_dt = snap_to_15_min(datetime.fromisoformat(item.appointment_date))
        except ValueError:
            continue
        if abs((existing_dt - snapped_target).total_seconds()) < 900:
            return True
    return False