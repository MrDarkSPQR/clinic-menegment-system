import hashlib
import hmac
import os
import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from database import Base


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Clinic(Base):
    __tablename__ = "clinics"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    name = Column(String(150), nullable=False)
    address = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), ForeignKey("clinics.uuid"), nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="admin", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    def set_password(self, plain: str) -> None:
        if not plain:
            raise ValueError("Пароль не може бути порожнім")
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()
        self.password_hash = f"{salt}:{dk}"

    def verify_password(self, plain: str) -> bool:
        if not self.password_hash or ":" not in self.password_hash:
            return False
        try:
            salt, stored_dk = self.password_hash.split(":", 1)
            dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), bytes.fromhex(salt), 100_000).hex()
            return hmac.compare_digest(dk, stored_dk)
        except ValueError:
            return False


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), ForeignKey("clinics.uuid"), nullable=False)
    full_name = Column(String(100), nullable=False)
    specialty = Column(String(100), index=True, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), unique=True, index=True, nullable=False)
    sync_status = Column(String(20), default="pending", nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    appointments = relationship(
        "Appointment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), ForeignKey("clinics.uuid"), nullable=False)
    patient_uuid = Column(String(36), ForeignKey("patients.uuid"), nullable=False)
    doctor_uuid = Column(String(36), ForeignKey("doctors.uuid"), nullable=False)
    appointment_date = Column(String(40), nullable=False)
    status = Column(String(20), default="confirmed", nullable=False)
    sync_status = Column(String(20), default="pending", nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    patient = relationship("Patient", back_populates="appointments")


class LocalLicense(Base):
    __tablename__ = "local_licenses"

    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, default=generate_uuid, index=True)
    clinic_uuid = Column(String(36), unique=True, nullable=False)
    hwid = Column(String(128), nullable=False)
    first_run_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    trial_days = Column(Integer, default=14, nullable=False)
    is_licensed = Column(Boolean, default=False, nullable=False)
    license_key = Column(String(64), nullable=True)
    last_checked_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)