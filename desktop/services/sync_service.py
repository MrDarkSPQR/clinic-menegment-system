from datetime import datetime
import requests
from PyQt6.QtCore import QThread, pyqtSignal
from sqlalchemy.orm import Session
from database import SessionLocal
import models
from services.auth_service import AuthService
from utils import check_doctor_conflict

API_BASE_URL = "http://127.0.0.1:8000"


class SyncService:
    @staticmethod
    def sync_clinic_data(db: Session, clinic_uuid: str) -> dict:
        AuthService._cache_clinic_and_doctors(db, clinic_uuid)

        pending_patients = db.query(models.Patient).filter(
            models.Patient.sync_status == "pending"
        ).all()

        pending_appointments = db.query(models.Appointment).filter(
            models.Appointment.clinic_uuid == clinic_uuid,
            models.Appointment.sync_status == "pending",
        ).all()

        payload = {
            "clinic_uuid": clinic_uuid,
            "patients": [
                {
                    "uuid": p.uuid,
                    "full_name": p.full_name,
                    "phone_number": p.phone_number,
                }
                for p in pending_patients
            ],
            "appointments": [
                {
                    "uuid": a.uuid,
                    "clinic_uuid": a.clinic_uuid,
                    "patient_uuid": a.patient_uuid,
                    "doctor_uuid": a.doctor_uuid,
                    "appointment_date": a.appointment_date,
                    "status": a.status,
                }
                for a in pending_appointments
            ],
        }

        response = requests.post(f"{API_BASE_URL}/sync/", json=payload, timeout=8)
        response.raise_for_status()
        data = response.json()

        for p_item in data.get("patients", []):
            local_p = db.query(models.Patient).filter(
                (models.Patient.uuid == p_item["uuid"])
                | (models.Patient.phone_number == p_item["phone_number"])
            ).first()

            if local_p:
                if local_p.uuid != p_item["uuid"]:
                    old_uuid = local_p.uuid
                    db.query(models.Appointment).filter(
                        models.Appointment.patient_uuid == old_uuid
                    ).update({"patient_uuid": p_item["uuid"]})
                    local_p.uuid = p_item["uuid"]
                local_p.full_name = p_item["full_name"]
                local_p.sync_status = "synced"
            else:
                db.add(
                    models.Patient(
                        uuid=p_item["uuid"],
                        full_name=p_item["full_name"],
                        phone_number=p_item["phone_number"],
                        sync_status="synced",
                    )
                )

        db.flush()

        for a in pending_appointments:
            a.sync_status = "synced"

        new_bookings = 0
        conflicts = 0

        for a_item in data.get("appointments", []):
            local_a = db.query(models.Appointment).filter(
                models.Appointment.uuid == a_item["uuid"]
            ).first()

            if local_a:
                local_a.doctor_uuid = a_item["doctor_uuid"]
                local_a.appointment_date = a_item["appointment_date"]
                local_a.status = a_item["status"]
                local_a.sync_status = "synced"
            else:
                try:
                    target_dt = datetime.fromisoformat(a_item["appointment_date"])
                    has_conflict = check_doctor_conflict(db, a_item["doctor_uuid"], target_dt)
                except ValueError:
                    has_conflict = False

                final_status = "conflict" if has_conflict else a_item["status"]
                final_sync = "pending" if has_conflict else "synced"

                if has_conflict:
                    conflicts += 1
                else:
                    new_bookings += 1

                db.add(
                    models.Appointment(
                        uuid=a_item["uuid"],
                        clinic_uuid=a_item["clinic_uuid"],
                        patient_uuid=a_item["patient_uuid"],
                        doctor_uuid=a_item["doctor_uuid"],
                        appointment_date=a_item["appointment_date"],
                        status=final_status,
                        sync_status=final_sync,
                    )
                )

        db.commit()

        return {
            "pushed_patients": len(pending_patients),
            "pushed_appointments": len(pending_appointments),
            "new_bookings": new_bookings,
            "conflicts": conflicts,
        }


class SyncWorker(QThread):
    finished_sync = pyqtSignal(bool, str)

    def __init__(self, clinic_uuid: str):
        super().__init__()
        self.clinic_uuid = clinic_uuid

    def run(self) -> None:
        db = SessionLocal()
        try:
            stats = SyncService.sync_clinic_data(db, self.clinic_uuid)
            msg = (
                f"Синхронізацію завершено.\n"
                f"Відправлено карток: {stats['pushed_patients']}, записів: {stats['pushed_appointments']}.\n"
                f"Завантажено нових заявок: {stats['new_bookings']}, конфліктів часу: {stats['conflicts']}."
            )
            self.finished_sync.emit(True, msg)
        except requests.RequestException:
            self.finished_sync.emit(False, "Не вдалося з'єднатися із сервером. Перевірте мережу.")
        except Exception as exc:
            db.rollback()
            self.finished_sync.emit(False, f"Помилка синхронізації: {exc}")
        finally:
            db.close()