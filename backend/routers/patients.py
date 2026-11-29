from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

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