from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/appointments", tags=["Appointments"])


@router.post("/", response_model=schemas.AppointmentResponse)
def create_appointment(appointment: schemas.AppointmentCreate, db: Session = Depends(get_db)):
    db_appointment = models.Appointment(
        uuid=appointment.uuid or models.generate_uuid(),
        clinic_uuid=appointment.clinic_uuid,
        patient_uuid=appointment.patient_uuid,
        doctor_uuid=appointment.doctor_uuid,
        appointment_date=appointment.appointment_date,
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