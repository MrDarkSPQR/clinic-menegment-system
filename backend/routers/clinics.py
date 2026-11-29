from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/clinics", tags=["Clinics"])


@router.post("/", response_model=schemas.ClinicResponse)
def create_clinic(clinic: schemas.ClinicCreate, db: Session = Depends(get_db)):
    db_clinic = models.Clinic(
        uuid=clinic.uuid or models.generate_uuid(),
        name=clinic.name,
        address=clinic.address,
    )
    db.add(db_clinic)
    db.commit()
    db.refresh(db_clinic)
    return db_clinic


@router.get("/", response_model=list[schemas.ClinicResponse])
def read_clinics(db: Session = Depends(get_db)):
    return db.query(models.Clinic).filter(models.Clinic.is_active == True).all()