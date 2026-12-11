import requests
from sqlalchemy.orm import Session
import models

API_BASE_URL = "http://127.0.0.1:8000"


class AuthService:
    @staticmethod
    def _cache_clinic_and_doctors(db: Session, clinic_uuid: str) -> None:
        clinic_name = "Клініка"
        clinic_address = "Адреса не вказана"
        try:
            c_resp = requests.get(f"{API_BASE_URL}/clinics/", timeout=4)
            if c_resp.status_code == 200:
                for item in c_resp.json():
                    if item["uuid"] == clinic_uuid:
                        clinic_name = item["name"]
                        clinic_address = item["address"]
                        break
        except requests.RequestException:
            pass

        local_clinic = db.query(models.Clinic).filter(models.Clinic.uuid == clinic_uuid).first()
        if not local_clinic:
            local_clinic = models.Clinic(
                uuid=clinic_uuid,
                name=clinic_name,
                address=clinic_address,
                is_active=True,
            )
            db.add(local_clinic)
        else:
            local_clinic.name = clinic_name
            local_clinic.address = clinic_address

        db.flush()

        try:
            d_resp = requests.get(
                f"{API_BASE_URL}/doctors/",
                params={"clinic_uuid": clinic_uuid},
                timeout=4,
            )
            if d_resp.status_code == 200:
                for doc in d_resp.json():
                    local_doc = db.query(models.Doctor).filter(
                        models.Doctor.uuid == doc["uuid"]
                    ).first()
                    if not local_doc:
                        db.add(
                            models.Doctor(
                                uuid=doc["uuid"],
                                clinic_uuid=doc["clinic_uuid"],
                                full_name=doc["full_name"],
                                specialty=doc["specialty"],
                                is_active=doc["is_active"],
                            )
                        )
                    else:
                        local_doc.full_name = doc["full_name"]
                        local_doc.specialty = doc["specialty"]
                        local_doc.is_active = doc["is_active"]
        except requests.RequestException:
            pass

    @classmethod
    def login(cls, db: Session, username: str, password: str) -> tuple[models.User | None, str]:
        clean_username = username.strip()
        if not clean_username or not password:
            return None, "Введіть логін та пароль"

        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={"username": clean_username, "password": password},
                timeout=4,
            )
            if response.status_code == 200:
                data = response.json()
                cls._cache_clinic_and_doctors(db, data["clinic_uuid"])

                local_user = db.query(models.User).filter(
                    models.User.username == data["username"]
                ).first()
                if not local_user:
                    local_user = models.User(
                        uuid=data["uuid"],
                        clinic_uuid=data["clinic_uuid"],
                        username=data["username"],
                        role=data["role"],
                        is_active=data["is_active"],
                    )
                    db.add(local_user)
                else:
                    local_user.clinic_uuid = data["clinic_uuid"]
                    local_user.role = data["role"]
                    local_user.is_active = data["is_active"]

                local_user.set_password(password)
                db.commit()
                db.refresh(local_user)
                return local_user, "Вхід виконано (онлайн)"

            if response.status_code == 401:
                return None, "Невірний логін або пароль"
        except requests.RequestException:
            pass

        local_user = db.query(models.User).filter(
            models.User.username == clean_username,
            models.User.is_active == True,
        ).first()

        if local_user and local_user.verify_password(password):
            return local_user, "Вхід виконано (офлайн-режим)"

        return None, "Немає з'єднання із сервером або невірні локальні дані"