from fastapi import APIRouter, Depends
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