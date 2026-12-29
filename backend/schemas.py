import re
from pydantic import BaseModel, Field, field_validator, ConfigDict

def normalize_ua_phone(raw: str) -> str:
    cleaned = re.sub(r"[\s\-\(\)]", "", raw.strip())
    if re.fullmatch(r"0\d{9}", cleaned):
        cleaned = "+38" + cleaned
    elif re.fullmatch(r"380\d{9}", cleaned):
        cleaned = "+" + cleaned

    if not re.fullmatch(r"\+?[0-9]{10,15}", cleaned):
        raise ValueError("Некоректний формат номера телефону")
    return cleaned

class ClinicCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    address: str = Field(..., min_length=5, max_length=255)
    uuid: str | None = None


class ClinicResponse(BaseModel):
    id: int
    uuid: str
    name: str
    address: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class DoctorCreate(BaseModel):
    clinic_uuid: str
    full_name: str = Field(..., min_length=2, max_length=100)
    specialty: str = Field(..., min_length=2, max_length=100)
    uuid: str | None = None


class DoctorResponse(BaseModel):
    id: int
    uuid: str
    clinic_uuid: str
    full_name: str
    specialty: str
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)


class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    phone_number: str = Field(..., min_length=10, max_length=20)
    uuid: str | None = None

    @field_validator("phone_number")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_ua_phone(value)


class PatientResponse(BaseModel):
    id: int
    uuid: str
    full_name: str
    phone_number: str

    model_config = ConfigDict(from_attributes=True)


class AppointmentCreate(BaseModel):
    clinic_uuid: str
    patient_uuid: str
    doctor_uuid: str
    appointment_date: str = Field(..., min_length=10, max_length=40)
    status: str = Field(default="pending", max_length=20)
    uuid: str | None = None


class AppointmentResponse(BaseModel):
    id: int
    uuid: str
    clinic_uuid: str
    patient_uuid: str
    doctor_uuid: str
    appointment_date: str
    status: str

    model_config = ConfigDict(from_attributes=True)


class SyncRequest(BaseModel):
    clinic_uuid: str | None = None
    patients: list[PatientCreate] = Field(default_factory=list)
    appointments: list[AppointmentCreate] = Field(default_factory=list)


class SyncResponse(BaseModel):
    patients: list[PatientResponse]
    appointments: list[AppointmentResponse]

class UserRegister(BaseModel):
    clinic_uuid: str
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="admin", max_length=20)


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    uuid: str
    clinic_uuid: str
    username: str
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class AppointmentUpdate(BaseModel):
    status: str | None = None
    appointment_date: str | None = None

class LicenseCheckRequest(BaseModel):
    clinic_uuid: str
    hwid: str


class LicenseActivateRequest(BaseModel):
    clinic_uuid: str
    hwid: str
    license_key: str


class LicenseStatusResponse(BaseModel):
    clinic_uuid: str
    hwid: str
    is_licensed: bool
    is_active: bool
    days_left: int
    message: str

class PatientCodeRequest(BaseModel):
    phone_number: str = Field(..., min_length=10, max_length=20)


class PatientCodeResponse(BaseModel):
    message: str
    demo_code: str
    expires_in_sec: int


class PatientCodeVerify(BaseModel):
    phone_number: str = Field(..., min_length=10, max_length=20)
    code: str = Field(..., min_length=4, max_length=6)


class PatientVisitsVerifiedResponse(BaseModel):
    patient: PatientResponse
    appointments: list[AppointmentResponse]