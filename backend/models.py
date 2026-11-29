from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean
from database import Base
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime, timezone

def generate_uuid() -> str:
    return str(uuid.uuid4())

class Clinic(Base):
    __tablename__ = "clinics"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    name = Column(String(150), nullable=False)
    address = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), ForeignKey("clinics.uuid"), nullable=False)
    full_name = Column(String(100), nullable=False)
    specialty = Column(String(100), index=True, nullable=False)
    is_active = Column(Boolean, default=True)

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    full_name = Column(String(100), index=True, nullable=False)
    phone_number = Column(String(20), unique=True, index=True, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), ForeignKey("clinics.uuid"), nullable=False)
    patient_uuid = Column(String(36), ForeignKey("patients.uuid"), nullable=False)
    doctor_uuid = Column(String(36), ForeignKey("doctors.uuid"), nullable=False)
    appointment_date = Column(String(20), nullable=False)
    status = Column(String(20), default="pending")
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))