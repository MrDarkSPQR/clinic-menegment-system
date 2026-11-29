from pydantic import BaseModel

class ClinicCreate(BaseModel):
    name: str
    address: str
    uuid: str | None = None


class ClinicResponse(BaseModel):
    id: int
    uuid: str
    name: str
    address: str
    is_active: bool

    class Config:
        from_attributes = True


class DoctorCreate(BaseModel):
    clinic_uuid: str
    full_name: str
    specialty: str
    uuid: str | None = None


class DoctorResponse(BaseModel):
    id: int
    uuid: str
    clinic_uuid: str
    full_name: str
    specialty: str
    is_active: bool

    class Config:
        from_attributes = True

class PatientCreate(BaseModel):
    full_name: str
    phone_number: str
    uuid: str | None = None


class PatientResponse(BaseModel):
    id: int
    uuid: str
    full_name: str
    phone_number: str

    class Config:
        from_attributes = True


class AppointmentCreate(BaseModel):
    clinic_uuid: str
    patient_uuid: str
    doctor_uuid: str
    appointment_date: str
    status: str = "pending"
    uuid: str | None = None


class AppointmentResponse(BaseModel):
    id: int
    uuid: str
    clinic_uuid: str
    patient_uuid: str
    doctor_uuid: str
    appointment_date: str
    status: str

    class Config:
        from_attributes = True


class SyncRequest(BaseModel):
    clinic_uuid: str | None = None
    patients: list[PatientCreate] = []
    appointments: list[AppointmentCreate] = []


class SyncResponse(BaseModel):
    patients: list[PatientResponse]
    appointments: list[AppointmentResponse]