import hashlib
import platform
import uuid
import winreg
from datetime import datetime, timezone
import requests
from sqlalchemy.orm import Session
import models

API_BASE_URL = "http://127.0.0.1:8000"


class LicenseManager:
    @staticmethod
    def get_machine_hwid() -> str:
        raw_id = ""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Cryptography",
                0,
                winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
            )
            raw_id, _ = winreg.QueryValueEx(key, "MachineGuid")
            winreg.CloseKey(key)
        except OSError:
            raw_id = f"{platform.node()}-{uuid.getnode()}"

        return hashlib.sha256(str(raw_id).encode("utf-8")).hexdigest()

    @classmethod
    def check_access(cls, db: Session, clinic_uuid: str) -> dict:
        hwid = cls.get_machine_hwid()
        now = datetime.now(timezone.utc)

        try:
            response = requests.post(
                f"{API_BASE_URL}/licenses/check",
                json={"clinic_uuid": clinic_uuid, "hwid": hwid},
                timeout=4,
            )
            if response.status_code == 200:
                data = response.json()
                local_lic = db.query(models.LocalLicense).filter(
                    models.LocalLicense.clinic_uuid == clinic_uuid
                ).first()

                if not local_lic:
                    local_lic = models.LocalLicense(
                        clinic_uuid=clinic_uuid,
                        hwid=hwid,
                        first_run_at=now,
                        trial_days=14,
                        is_licensed=data["is_licensed"],
                        last_checked_at=now,
                    )
                    db.add(local_lic)
                else:
                    local_lic.hwid = hwid
                    local_lic.is_licensed = data["is_licensed"]
                    local_lic.last_checked_at = now

                db.commit()
                return data
        except requests.RequestException:
            pass

        local_lic = db.query(models.LocalLicense).filter(
            models.LocalLicense.clinic_uuid == clinic_uuid
        ).first()

        if not local_lic:
            local_lic = models.LocalLicense(
                clinic_uuid=clinic_uuid,
                hwid=hwid,
                first_run_at=now,
                trial_days=14,
                is_licensed=False,
                last_checked_at=now,
            )
            db.add(local_lic)
            db.commit()
            return {
                "clinic_uuid": clinic_uuid,
                "hwid": hwid,
                "is_licensed": False,
                "is_active": True,
                "days_left": 14,
                "message": "Автономний пробний період: 14 дн.",
            }

        if local_lic.is_licensed:
            return {
                "clinic_uuid": clinic_uuid,
                "hwid": hwid,
                "is_licensed": True,
                "is_active": True,
                "days_left": 365,
                "message": "Комерційна ліцензія активна (офлайн)",
            }

        first_run = local_lic.first_run_at
        if first_run.tzinfo is None:
            first_run = first_run.replace(tzinfo=timezone.utc)

        elapsed_days = (now - first_run).days
        days_left = max(0, local_lic.trial_days - elapsed_days)
        is_valid = days_left > 0

        return {
            "clinic_uuid": clinic_uuid,
            "hwid": hwid,
            "is_licensed": False,
            "is_active": is_valid,
            "days_left": days_left,
            "message": f"Пробний період (офлайн): залишилось {days_left} дн."
            if is_valid
            else "Пробний період вичерпано",
        }

    @classmethod
    def activate_key(cls, db: Session, clinic_uuid: str, license_key: str) -> tuple[bool, str]:
        hwid = cls.get_machine_hwid()
        clean_key = license_key.strip().upper()
        try:
            response = requests.post(
                f"{API_BASE_URL}/licenses/activate",
                json={
                    "clinic_uuid": clinic_uuid,
                    "hwid": hwid,
                    "license_key": clean_key,
                },
                timeout=5,
            )
            if response.status_code == 200:
                data = response.json()
                local_lic = db.query(models.LocalLicense).filter(
                    models.LocalLicense.clinic_uuid == clinic_uuid
                ).first()
                if local_lic:
                    local_lic.is_licensed = True
                    local_lic.license_key = clean_key
                    local_lic.last_checked_at = datetime.now(timezone.utc)
                    db.commit()
                return True, data["message"]

            detail = response.json().get("detail", "Помилка активації ліцензії")
            return False, detail
        except requests.RequestException:
            return False, "Немає з'єднання з сервером для активації ключа"