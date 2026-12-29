from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db
import hmac
import secrets
from datetime import datetime, timedelta, timezone

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("/", response_model=schemas.PatientResponse)
def create_patient(patient: schemas.PatientCreate, db: Session = Depends(get_db)):
    existing_patient = db.query(models.Patient).filter(
        models.Patient.phone_number == patient.phone_number
    ).first()
    if existing_patient:
        existing_patient.full_name = patient.full_name
        db.commit()
        db.refresh(existing_patient)
        return existing_patient

    db_patient = models.Patient(
        uuid=patient.uuid or models.generate_uuid(),
        full_name=patient.full_name,
        phone_number=patient.phone_number,
    )
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    return db_patient


@router.get("/", response_model=list[schemas.PatientResponse])
def read_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).all()

@router.get("/by-phone/{phone_number}", response_model=schemas.PatientResponse)
def get_patient_by_phone(phone_number: str, db: Session = Depends(get_db)):
    try:
        normalized = schemas.normalize_ua_phone(phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    patient = db.query(models.Patient).filter(models.Patient.phone_number == normalized).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Пацієнта не знайдено")
    return patient


@router.get("/{patient_uuid}/appointments", response_model=list[schemas.AppointmentResponse])
def get_patient_visit_history(patient_uuid: str, db: Session = Depends(get_db)):
    patient = db.query(models.Patient).filter(models.Patient.uuid == patient_uuid).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Пацієнта не знайдено")

    return (
        db.query(models.Appointment)
        .filter(models.Appointment.patient_uuid == patient_uuid)
        .order_by(models.Appointment.appointment_date.desc())
        .all()
    )

_OTP_STORE: dict[str, dict] = {}
OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5


@router.post("/auth/request-code", response_model=schemas.PatientCodeResponse)
def request_patient_code(payload: schemas.PatientCodeRequest, db: Session = Depends(get_db)):
    try:
        normalized = schemas.normalize_ua_phone(payload.phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    patient = db.query(models.Patient).filter(models.Patient.phone_number == normalized).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Пацієнта з таким номером ще немає в базі")

    code = str(secrets.randbelow(9000) + 1000)
    _OTP_STORE[normalized] = {
        "code": code,
        "expires_at": datetime.now(timezone.utc) + timedelta(seconds=OTP_TTL_SECONDS),
        "attempts": 0,
    }
    print(f"[DEMO SMS] {normalized} -> код підтвердження: {code}")

    return schemas.PatientCodeResponse(
        message="Код надіслано",
        demo_code=code,
        expires_in_sec=OTP_TTL_SECONDS,
    )


@router.post("/auth/verify-code", response_model=schemas.PatientVisitsVerifiedResponse)
def verify_patient_code(payload: schemas.PatientCodeVerify, db: Session = Depends(get_db)):
    try:
        normalized = schemas.normalize_ua_phone(payload.phone_number)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    entry = _OTP_STORE.get(normalized)
    if not entry:
        raise HTTPException(status_code=400, detail="Спочатку запросіть код підтвердження")

    if datetime.now(timezone.utc) > entry["expires_at"]:
        _OTP_STORE.pop(normalized, None)
        raise HTTPException(status_code=400, detail="Термін дії коду минув. Запросіть новий")

    clean_code = payload.code.strip()
    if not hmac.compare_digest(entry["code"].encode("utf-8"), clean_code.encode("utf-8")):
        entry["attempts"] += 1
        if entry["attempts"] >= OTP_MAX_ATTEMPTS:
            _OTP_STORE.pop(normalized, None)
            raise HTTPException(status_code=429, detail="Забагато невірних спроб. Запросіть новий код")
        left = OTP_MAX_ATTEMPTS - entry["attempts"]
        raise HTTPException(status_code=401, detail=f"Невірний код. Залишилось спроб: {left}")

    _OTP_STORE.pop(normalized, None)
    patient = db.query(models.Patient).filter(models.Patient.phone_number == normalized).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Пацієнта не знайдено")

    appointments = (
        db.query(models.Appointment)
        .filter(models.Appointment.patient_uuid == patient.uuid)
        .order_by(models.Appointment.appointment_date.desc())
        .all()
    )
    return schemas.PatientVisitsVerifiedResponse(patient=patient, appointments=appointments)