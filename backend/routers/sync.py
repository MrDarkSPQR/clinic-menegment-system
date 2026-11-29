from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/sync", tags=["Sync"])


@router.post("/", response_model=schemas.SyncResponse)
def sync_data(payload: schemas.SyncRequest, db: Session = Depends(get_db)):
    uuid_map: dict[str, str] = {}

    for p_data in payload.patients:
        db_patient = db.query(models.Patient).filter(
            (models.Patient.uuid == p_data.uuid) | (models.Patient.phone_number == p_data.phone_number)
        ).first()

        if db_patient:
            db_patient.full_name = p_data.full_name
            if p_data.uuid and p_data.uuid != db_patient.uuid:
                uuid_map[p_data.uuid] = db_patient.uuid
        else:
            db_patient = models.Patient(
                uuid=p_data.uuid or models.generate_uuid(),
                full_name=p_data.full_name,
                phone_number=p_data.phone_number,
            )
            db.add(db_patient)

    db.flush()

    for a_data in payload.appointments:
        resolved_patient_uuid = uuid_map.get(a_data.patient_uuid, a_data.patient_uuid)
        db_appointment = db.query(models.Appointment).filter(
            models.Appointment.uuid == a_data.uuid
        ).first()

        if db_appointment:
            db_appointment.doctor_uuid = a_data.doctor_uuid
            db_appointment.appointment_date = a_data.appointment_date
            db_appointment.status = a_data.status
        else:
            db_appointment = models.Appointment(
                uuid=a_data.uuid or models.generate_uuid(),
                clinic_uuid=a_data.clinic_uuid,
                patient_uuid=resolved_patient_uuid,
                doctor_uuid=a_data.doctor_uuid,
                appointment_date=a_data.appointment_date,
                status=a_data.status,
            )
            db.add(db_appointment)

    db.commit()

    all_patients = db.query(models.Patient).all()
    appointments_query = db.query(models.Appointment)
    if payload.clinic_uuid:
        appointments_query = appointments_query.filter(
            models.Appointment.clinic_uuid == payload.clinic_uuid
        )
    all_appointments = appointments_query.all()

    return schemas.SyncResponse(
        patients=all_patients,
        appointments=all_appointments,
    )