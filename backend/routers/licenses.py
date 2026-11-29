from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/licenses", tags=["Licenses"])

VALID_MASTER_PREFIX = "CLINIC-PRO-"
LICENSE_DURATION_DAYS = 365


def _ensure_clinic_exists(clinic_uuid: str, db: Session) -> models.Clinic:
    clinic = db.query(models.Clinic).filter(models.Clinic.uuid == clinic_uuid).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Клініку не знайдено")
    return clinic


@router.post("/check", response_model=schemas.LicenseStatusResponse)
def check_license(payload: schemas.LicenseCheckRequest, db: Session = Depends(get_db)):
    _ensure_clinic_exists(payload.clinic_uuid, db)

    db_license = db.query(models.License).filter(
        models.License.hwid == payload.hwid,
        models.License.clinic_uuid == payload.clinic_uuid,
    ).first()

    now = datetime.now(timezone.utc)

    if not db_license:
        db_license = models.License(
            clinic_uuid=payload.clinic_uuid,
            hwid=payload.hwid,
            first_run_at=now,
            trial_days=14,
            is_licensed=False,
        )
        db.add(db_license)
        db.commit()
        db.refresh(db_license)

    if db_license.is_licensed:
        return schemas.LicenseStatusResponse(
            clinic_uuid=payload.clinic_uuid,
            hwid=payload.hwid,
            is_licensed=True,
            is_active=True,
            days_left=LICENSE_DURATION_DAYS,
            message="Комерційна ліцензія активна",
        )

    first_run = db_license.first_run_at
    if first_run.tzinfo is None:
        first_run = first_run.replace(tzinfo=timezone.utc)

    elapsed_days = (now - first_run).days
    days_left = max(0, db_license.trial_days - elapsed_days)
    is_trial_valid = days_left > 0

    return schemas.LicenseStatusResponse(
        clinic_uuid=payload.clinic_uuid,
        hwid=payload.hwid,
        is_licensed=False,
        is_active=is_trial_valid,
        days_left=days_left,
        message=f"Пробний період: залишилось {days_left} дн." if is_trial_valid else "Пробний період вичерпано",
    )


@router.post("/activate", response_model=schemas.LicenseStatusResponse)
def activate_license(payload: schemas.LicenseActivateRequest, db: Session = Depends(get_db)):
    _ensure_clinic_exists(payload.clinic_uuid, db)

    key = payload.license_key.strip().upper()
    if not key.startswith(VALID_MASTER_PREFIX) or len(key) < 16:
        raise HTTPException(status_code=400, detail="Недійсний формат ліцензійного ключа")

    db_license = db.query(models.License).filter(
        models.License.hwid == payload.hwid,
        models.License.clinic_uuid == payload.clinic_uuid,
    ).first()

    if not db_license:
        db_license = models.License(
            clinic_uuid=payload.clinic_uuid,
            hwid=payload.hwid,
            is_licensed=True,
            license_key=key,
        )
        db.add(db_license)
    else:
        db_license.is_licensed = True
        db_license.license_key = key

    db.commit()

    return schemas.LicenseStatusResponse(
        clinic_uuid=payload.clinic_uuid,
        hwid=payload.hwid,
        is_licensed=True,
        is_active=True,
        days_left=LICENSE_DURATION_DAYS,
        message="Ліцензію успішно активовано",
    )