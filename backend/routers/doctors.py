from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/doctors", tags=["Doctors"])


@router.post("/", response_model=schemas.DoctorResponse)
def create_doctor(doctor: schemas.DoctorCreate, db: Session = Depends(get_db)):
    clinic = db.query(models.Clinic).filter(models.Clinic.uuid == doctor.clinic_uuid).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Клініку не знайдено")

    db_doctor = models.Doctor(
        uuid=doctor.uuid or models.generate_uuid(),
        clinic_uuid=doctor.clinic_uuid,
        full_name=doctor.full_name,
        specialty=doctor.specialty,
    )
    db.add(db_doctor)
    db.commit()
    db.refresh(db_doctor)
    return db_doctor


@router.get("/", response_model=list[schemas.DoctorResponse])
def read_doctors(
    specialty: str | None = None,
    clinic_uuid: str | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.Doctor).filter(models.Doctor.is_active == True)
    if specialty:
        query = query.filter(models.Doctor.specialty.ilike(f"%{specialty}%"))
    if clinic_uuid:
        query = query.filter(models.Doctor.clinic_uuid == clinic_uuid)
    return query.all()


@router.get("/{doctor_uuid}/busy-slots", response_model=list[str])
def get_busy_slots(doctor_uuid: str, date: str | None = None, db: Session = Depends(get_db)):
    query = db.query(models.Appointment).filter(
        models.Appointment.doctor_uuid == doctor_uuid,
        models.Appointment.status.notin_(["rejected", "cancelled"]),
    )
    if date:
        query = query.filter(models.Appointment.appointment_date.like(f"{date}%"))
    appointments = query.all()
    return [app.appointment_date for app in appointments]