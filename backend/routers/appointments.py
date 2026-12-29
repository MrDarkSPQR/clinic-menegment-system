from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db
from datetime import datetime, timezone

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.post("/", response_model=schemas.AppointmentResponse)
def create_appointment(appointment: schemas.AppointmentCreate, db: Session = Depends(get_db)):
    clinic = db.query(models.Clinic).filter(models.Clinic.uuid == appointment.clinic_uuid).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Клініку не знайдено")

    doctor = db.query(models.Doctor).filter(models.Doctor.uuid == appointment.doctor_uuid).first()
    if not doctor or doctor.clinic_uuid != clinic.uuid:
        raise HTTPException(status_code=404, detail="Лікаря не знайдено в обраній клініці")

    patient = db.query(models.Patient).filter(models.Patient.uuid == appointment.patient_uuid).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Пацієнта не знайдено")

    normalized_date = appointment.appointment_date.replace("T", " ")[:16]
    try:
        new_dt = datetime.strptime(normalized_date, "%Y-%m-%d %H:%M")
    except ValueError:
        raise HTTPException(status_code=422, detail="Некоректний формат дати (очікується YYYY-MM-DD HH:MM)")

    day_prefix = normalized_date[:10]
    existing_appointments = db.query(models.Appointment).filter(
        models.Appointment.doctor_uuid == appointment.doctor_uuid,
        models.Appointment.appointment_date.like(f"{day_prefix}%"),
        models.Appointment.status.notin_(["rejected", "cancelled"]),
    ).all()

    for existing in existing_appointments:
        try:
            existing_dt = datetime.strptime(existing.appointment_date.replace("T", " ")[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            continue
        if abs((existing_dt - new_dt).total_seconds()) < 900:
            raise HTTPException(status_code=409, detail="Цей 15-хвилинний слот у лікаря вже зайнятий")

    db_appointment = models.Appointment(
        uuid=appointment.uuid or models.generate_uuid(),
        clinic_uuid=appointment.clinic_uuid,
        patient_uuid=appointment.patient_uuid,
        doctor_uuid=appointment.doctor_uuid,
        appointment_date=normalized_date,
        status=appointment.status,
    )
    db.add(db_appointment)
    db.commit()
    db.refresh(db_appointment)
    return db_appointment


@router.get("/", response_model=list[schemas.AppointmentResponse])
def read_appointments(clinic_uuid: str | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Appointment)
    if clinic_uuid:
        query = query.filter(models.Appointment.clinic_uuid == clinic_uuid)
    return query.all()

@router.patch("/{appointment_uuid}", response_model=schemas.AppointmentResponse)
def update_appointment(
    appointment_uuid: str,
    payload: schemas.AppointmentUpdate,
    db: Session = Depends(get_db),
):
    db_appointment = db.query(models.Appointment).filter(
        models.Appointment.uuid == appointment_uuid
    ).first()
    if not db_appointment:
        raise HTTPException(status_code=404, detail="Запис на прийом не знайдено")

    if payload.status is not None:
        db_appointment.status = payload.status
    if payload.appointment_date is not None:
        db_appointment.appointment_date = payload.appointment_date

    db_appointment.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(db_appointment)
    return db_appointment