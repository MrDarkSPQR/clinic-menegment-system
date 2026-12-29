import { useState } from 'react';
import type { FormEvent } from 'react';
import {
  getApiErrorMessage,
  getClinics,
  getDoctors,
  isApiStatus,
  requestPatientCode,
  verifyPatientCode,
} from '../api/clinicApi';
import type {
  AppointmentResponse,
  AppointmentStatus,
  ClinicResponse,
  DoctorResponse,
  PatientResponse,
} from '../types/clinic';

const STATUS_META: Record<AppointmentStatus, { label: string; className: string }> = {
  pending: { label: 'Очікує підтвердження', className: 'badge badge--pending' },
  confirmed: { label: 'Підтверджено', className: 'badge badge--free' },
  rejected: { label: 'Відхилено', className: 'badge badge--danger' },
  conflict: { label: 'Конфлікт часу', className: 'badge badge--danger' },
  completed: { label: 'Завершено', className: 'badge badge--info' },
  cancelled: { label: 'Скасовано', className: 'badge badge--busy' },
};

export function MyBookingsPage() {
  const [phoneNumber, setPhoneNumber] = useState('');
  const [codeInput, setCodeInput] = useState('');
  const [step, setStep] = useState<'phone' | 'code' | 'verified'>('phone');
  const [demoCodeToast, setDemoCodeToast] = useState('');

  const [patient, setPatient] = useState<PatientResponse | null>(null);
  const [appointments, setAppointments] = useState<AppointmentResponse[]>([]);
  const [clinics, setClinics] = useState<ClinicResponse[]>([]);
  const [doctors, setDoctors] = useState<DoctorResponse[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');

  const handleRequestCode = async (event?: FormEvent) => {
    event?.preventDefault();
    const trimmedPhone = phoneNumber.trim();
    if (!trimmedPhone) {
      return;
    }

    setIsLoading(true);
    setErrorMessage('');

    try {
      const response = await requestPatientCode(trimmedPhone);
      setDemoCodeToast(response.demo_code);
      setCodeInput('');
      setStep('code');
    } catch (error: unknown) {
      if (isApiStatus(error, 404)) {
        setErrorMessage('Пацієнта з таким номером телефону ще немає в базі.');
      } else {
        setErrorMessage(getApiErrorMessage(error));
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleVerifyCode = async (event: FormEvent) => {
    event.preventDefault();
    const trimmedCode = codeInput.trim();
    if (!trimmedCode) {
      return;
    }

    setIsLoading(true);
    setErrorMessage('');

    try {
      const result = await verifyPatientCode(phoneNumber.trim(), trimmedCode);
      const [clinicsData, doctorsData] = await Promise.all([getClinics(), getDoctors()]);

      setPatient(result.patient);
      setAppointments(result.appointments);
      setClinics(clinicsData);
      setDoctors(doctorsData);
      setDemoCodeToast('');
      setStep('verified');
    } catch (error: unknown) {
      setErrorMessage(getApiErrorMessage(error));
    } finally {
      setIsLoading(false);
    }
  };

  const handleReset = () => {
    setStep('phone');
    setCodeInput('');
    setDemoCodeToast('');
    setPatient(null);
    setAppointments([]);
    setErrorMessage('');
  };

  const clinicMap = new Map(clinics.map((clinic) => [clinic.uuid, clinic]));
  const doctorMap = new Map(doctors.map((doctor) => [doctor.uuid, doctor]));

  return (
    <div className="container">
      {demoCodeToast && (
        <div className="otp-toast" role="status">
          <div className="otp-toast__top">
            <span>SMS-сповіщення (демо)</span>
            <button
              type="button"
              className="otp-toast__close"
              onClick={() => setDemoCodeToast('')}
              aria-label="Закрити сповіщення"
            >
              ×
            </button>
          </div>
          <div className="otp-toast__code">{demoCodeToast}</div>
          <div className="otp-toast__note">
            Код дійсний 5 хв. У продакшені надсилається через SMS або Telegram.
          </div>
        </div>
      )}

      <h1 className="page-title">Мої записи</h1>
      <p className="page-subtitle">
        Введіть номер телефону та підтвердьте доступ одноразовим кодом.
      </p>

      {step === 'phone' && (
        <div className="card">
          <form
            onSubmit={handleRequestCode}
            style={{ display: 'flex', gap: '12px', alignItems: 'flex-end', flexWrap: 'wrap' }}
          >
            <div className="field" style={{ flex: '1 1 260px' }}>
              <label className="field__label" htmlFor="lookup-phone">
                Номер телефону
              </label>
              <input
                id="patient-phone"
                className="input"
                type="tel"
                required
                maxLength={15}
                pattern="^\+?[0-9]{10,15}$"
                placeholder="+380991234567"
                value={phoneNumber}
                onChange={(event) => {
                  const cleaned = event.target.value.replace(/[^\d+]/g, '');
                  setPhoneNumber(cleaned.startsWith('+') ? '+' + cleaned.slice(1).replace(/\+/g, '') : cleaned.replace(/\+/g, ''));
                }}
              />
            </div>

            <button type="submit" className="btn btn--primary" disabled={isLoading}>
              {isLoading ? 'Надсилання...' : 'Отримати код'}
            </button>
          </form>
        </div>
      )}

      {step === 'code' && (
        <div className="card">
          <form
            onSubmit={handleVerifyCode}
            style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}
          >
            <div className="doctor-card__meta">
              Код надіслано на номер <strong>{phoneNumber.trim()}</strong>.
            </div>

            <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
              <div className="field">
                <label className="field__label" htmlFor="otp-code">
                  4-значний код
                </label>
                <input
                  id="otp-code"
                  className="input otp-code-input"
                  type="text"
                  inputMode="numeric"
                  required
                  maxLength={6}
                  placeholder="0000"
                  value={codeInput}
                  onChange={(event) => setCodeInput(event.target.value)}
                />
              </div>

              <button type="submit" className="btn btn--primary" disabled={isLoading}>
                {isLoading ? 'Перевірка...' : 'Підтвердити код'}
              </button>

              <button
                type="button"
                className="btn btn--secondary"
                disabled={isLoading}
                onClick={() => handleRequestCode()}
              >
                Надіслати ще раз
              </button>

              <button type="button" className="btn btn--ghost" onClick={handleReset}>
                Інший номер
              </button>
            </div>
          </form>
        </div>
      )}

      {errorMessage && (
        <div className="alert alert--error" style={{ marginTop: '16px' }}>
          {errorMessage}
        </div>
      )}

      {step === 'verified' && patient && (
        <div className="bookings-list">
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '12px', flexWrap: 'wrap' }}>
            <div className="doctor-card__meta">
              Пацієнт: <strong>{patient.full_name}</strong> ({patient.phone_number})
            </div>
            <button type="button" className="btn btn--secondary btn--sm" onClick={handleReset}>
              Перевірити інший номер
            </button>
          </div>

          {appointments.length === 0 ? (
            <div className="card empty-state">Записів на прийом поки немає.</div>
          ) : (
            appointments.map((item) => {
              const doctor = doctorMap.get(item.doctor_uuid);
              const clinic = clinicMap.get(item.clinic_uuid);
              const statusMeta = STATUS_META[item.status] ?? {
                label: item.status,
                className: 'badge badge--busy',
              };
              const displayDate = item.appointment_date.replace('T', ' ').slice(0, 16);

              return (
                <div key={item.uuid} className="card booking-item">
                  <div>
                    <div className="doctor-card__name">
                      {doctor ? `${doctor.full_name} (${doctor.specialty})` : 'Лікар не вказаний'}
                    </div>
                    <div className="doctor-card__meta">
                      {clinic ? `${clinic.name} · ${clinic.address}` : 'Клініка не вказана'}
                    </div>
                  </div>

                  <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
                    <strong>{displayDate}</strong>
                    <span className={statusMeta.className}>{statusMeta.label}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}