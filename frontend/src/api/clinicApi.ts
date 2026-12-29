import axios from 'axios';
import type {
  AppointmentCreate,
  AppointmentResponse,
  AppointmentUpdate,
  ClinicResponse,
  DoctorResponse,
  PatientCreate,
  PatientResponse,
  UserLogin,
  UserResponse,
  PatientCodeResponse,
  PatientVisitsVerifiedResponse,
} from '../types/clinic';

const api = axios.create({
  baseURL: 'http://127.0.0.1:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

export const getApiErrorMessage = (error: unknown): string => {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') {
      return detail;
    }
    if (Array.isArray(detail) && detail[0]?.msg) {
      return String(detail[0].msg);
    }
    if (!error.response) {
      return 'Не вдалося з’єднатися з сервером.';
    }
  }
  return 'Сталася неочікувана помилка. Спробуйте ще раз.';
};

export const getClinics = async (): Promise<ClinicResponse[]> => {
  const response = await api.get<ClinicResponse[]>('/clinics/');
  return response.data;
};

export const getDoctors = async (clinicUuid?: string): Promise<DoctorResponse[]> => {
  const response = await api.get<DoctorResponse[]>('/doctors/', {
    params: clinicUuid ? { clinic_uuid: clinicUuid } : undefined,
  });
  return response.data;
};

export const createPatient = async (data: PatientCreate): Promise<PatientResponse> => {
  const response = await api.post<PatientResponse>('/patients/', data);
  return response.data;
};

export const getPatientByPhone = async (phoneNumber: string): Promise<PatientResponse> => {
  const encodedPhone = encodeURIComponent(phoneNumber);
  const response = await api.get<PatientResponse>(`/patients/by-phone/${encodedPhone}`);
  return response.data;
};

export const getPatientAppointments = async (patientUuid: string): Promise<AppointmentResponse[]> => {
  const response = await api.get<AppointmentResponse[]>(`/patients/${patientUuid}/appointments`);
  return response.data;
};

export const createAppointment = async (data: AppointmentCreate): Promise<AppointmentResponse> => {
  const response = await api.post<AppointmentResponse>('/appointments/', data);
  return response.data;
};

export const updateAppointment = async (
  appointmentUuid: string,
  data: AppointmentUpdate,
): Promise<AppointmentResponse> => {
  const response = await api.patch<AppointmentResponse>(`/appointments/${appointmentUuid}`, data);
  return response.data;
};

export const loginUser = async (data: UserLogin): Promise<UserResponse> => {
  const response = await api.post<UserResponse>('/auth/login', data);
  return response.data;
};

export const getBusySlots = async (doctorUuid: string, date: string): Promise<string[]> => {
  const response = await api.get<string[]>(`/doctors/${doctorUuid}/busy-slots`, {
    params: { date },
  });
  return response.data;
};

export const isApiStatus = (error: unknown, status: number): boolean => {
  return axios.isAxiosError(error) && error.response?.status === status;
};

export const requestPatientCode = async (phoneNumber: string): Promise<PatientCodeResponse> => {
  const response = await api.post<PatientCodeResponse>('/patients/auth/request-code', {
    phone_number: phoneNumber,
  });
  return response.data;
};

export const verifyPatientCode = async (
  phoneNumber: string,
  code: string,
): Promise<PatientVisitsVerifiedResponse> => {
  const response = await api.post<PatientVisitsVerifiedResponse>('/patients/auth/verify-code', {
    phone_number: phoneNumber,
    code,
  });
  return response.data;
};