export type AppointmentStatus =
  | 'pending'
  | 'confirmed'
  | 'rejected'
  | 'conflict'
  | 'completed'
  | 'cancelled';

export interface ClinicResponse {
  id: number;
  uuid: string;
  name: string;
  address: string;
  is_active: boolean;
}

export interface DoctorResponse {
  id: number;
  uuid: string;
  clinic_uuid: string;
  full_name: string;
  specialty: string;
  is_active: boolean;
}

export interface PatientCreate {
  full_name: string;
  phone_number: string;
  uuid?: string;
}

export interface PatientResponse {
  id: number;
  uuid: string;
  full_name: string;
  phone_number: string;
}

export interface AppointmentCreate {
  clinic_uuid: string;
  patient_uuid: string;
  doctor_uuid: string;
  appointment_date: string;
  status?: AppointmentStatus;
  uuid?: string;
}

export interface AppointmentUpdate {
  status?: AppointmentStatus;
  appointment_date?: string;
}

export interface AppointmentResponse {
  id: number;
  uuid: string;
  clinic_uuid: string;
  patient_uuid: string;
  doctor_uuid: string;
  appointment_date: string;
  status: AppointmentStatus;
}

export interface UserLogin {
  username: string;
  password: string;
}

export interface UserResponse {
  id: number;
  uuid: string;
  clinic_uuid: string;
  username: string;
  role: string;
  is_active: boolean;
}

export interface PatientCodeResponse {
  message: string;
  demo_code: string;
  expires_in_sec: number;
}

export interface PatientVisitsVerifiedResponse {
  patient: PatientResponse;
  appointments: AppointmentResponse[];
}