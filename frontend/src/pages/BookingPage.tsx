import { useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import {
  createAppointment,
  createPatient,
  getApiErrorMessage,
  getBusySlots,
  getClinics,
  getDoctors,
  getPatientByPhone,
  isApiStatus,
} from '../api/clinicApi';
import { DaySchedule } from '../components/DaySchedule';
import type { ClinicResponse, DoctorResponse } from '../types/clinic';

const WEEKDAYS = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт'];
const MONTHS_SHORT = ['січ', 'лют', 'бер', 'кві', 'тра', 'чер', 'лип', 'сер', 'вер', 'жов', 'лис', 'гру'];

const toLocalMidnight = (date: Date): Date =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate());

const addDays = (date: Date, days: number): Date =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate() + days);

const formatLocalDate = (date: Date): string => {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
};

const getMonday = (date: Date): Date => {
  const midnight = toLocalMidnight(date);
  const day = midnight.getDay();
  const diff = day === 0 ? -6 : 1 - day;
  return addDays(midnight, diff);
};

const isWorkdayDisabled = (date: Date): boolean => {
  const now = new Date();
  const todayStr = formatLocalDate(now);
  const dateStr = formatLocalDate(date);
  if (dateStr < todayStr) {
    return true;
  }
  return dateStr === todayStr && now.getHours() >= 16;
};

const getInitialWeekStart = (): Date => {
  const now = new Date();
  const day = now.getDay();
  const monday = getMonday(now);
  if (day === 6 || day === 0 || (day === 5 && now.getHours() >= 16)) {
    return addDays(monday, 7);
  }
  return monday;
};

const getWeekDays = (weekStart: Date): Date[] =>
  [0, 1, 2, 3, 4].map((offset) => addDays(weekStart, offset));

const getFirstAvailableDateStr = (weekStart: Date): string => {
  const days = getWeekDays(weekStart);
  const firstOpen = days.find((day) => !isWorkdayDisabled(day)) ?? days[0];
  return formatLocalDate(firstOpen);
};

const formatWeekRange = (weekStart: Date): string => {
  const friday = addDays(weekStart, 4);
  return `${weekStart.getDate()} ${MONTHS_SHORT[weekStart.getMonth()]} – ${friday.getDate()} ${MONTHS_SHORT[friday.getMonth()]}`;
};

const formatSlotRange = (slot: string): string => {
  const [datePart, timePart] = slot.split(' ');
  if (!timePart) {
    return slot;
  }
  const [hour, minute] = timePart.split(':').map(Number);
  const endHour = minute === 45 ? hour + 1 : hour;
  const endMinute = minute === 45 ? 0 : minute + 15;
  const pad = (value: number) => String(value).padStart(2, '0');
  return `${datePart} · ${pad(hour)}:${pad(minute)}–${pad(endHour)}:${pad(endMinute)}`;
};

interface FeedbackState {
  type: 'success' | 'error';
  text: string;
}

export function BookingPage() {
  const [clinics, setClinics] = useState<ClinicResponse[]>([]);
  const [doctors, setDoctors] = useState<DoctorResponse[]>([]);
  const [isLoadingCatalog, setIsLoadingCatalog] = useState(true);
  const [catalogError, setCatalogError] = useState('');

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedSpecialty, setSelectedSpecialty] = useState('all');
  const [selectedClinicUuid, setSelectedClinicUuid] = useState('all');
  const [selectedDoctorUuid, setSelectedDoctorUuid] = useState('');

  const [initialWeekStart] = useState<Date>(() => getInitialWeekStart());
  const [weekStart, setWeekStart] = useState<Date>(initialWeekStart);
  const [selectedDate, setSelectedDate] = useState<string>(() =>
    getFirstAvailableDateStr(initialWeekStart),
  );

  const [busySlots, setBusySlots] = useState<string[]>([]);
  const [isLoadingSlots, setIsLoadingSlots] = useState(false);
  const [slotsRefreshKey, setSlotsRefreshKey] = useState(0);
  const [selectedSlot, setSelectedSlot] = useState('');

  const [fullName, setFullName] = useState('');
  const [phoneNumber, setPhoneNumber] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);

  useEffect(() => {
    let active = true;
    setIsLoadingCatalog(true);
    setCatalogError('');

    Promise.all([getClinics(), getDoctors()])
      .then(([clinicsData, doctorsData]) => {
        if (!active) {
          return;
        }
        setClinics(clinicsData);
        setDoctors(doctorsData);
      })
      .catch((error: unknown) => {
        if (active) {
          setCatalogError(getApiErrorMessage(error));
        }
      })
      .finally(() => {
        if (active) {
          setIsLoadingCatalog(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!selectedDoctorUuid) {
      setBusySlots([]);
      return;
    }

    let active = true;
    setIsLoadingSlots(true);

    getBusySlots(selectedDoctorUuid, selectedDate)
      .then((slots) => {
        if (active) {
          setBusySlots(slots);
        }
      })
      .catch(() => {
        if (active) {
          setBusySlots([]);
        }
      })
      .finally(() => {
        if (active) {
          setIsLoadingSlots(false);
        }
      });

    return () => {
      active = false;
    };
  }, [selectedDoctorUuid, selectedDate, slotsRefreshKey]);

  const clinicMap = new Map(clinics.map((clinic) => [clinic.uuid, clinic]));
  const specialties = Array.from(new Set(doctors.map((doctor) => doctor.specialty)));

  const normalizedQuery = searchQuery.trim().toLowerCase();
  const filteredDoctors = doctors.filter((doctor) => {
    if (selectedClinicUuid !== 'all' && doctor.clinic_uuid !== selectedClinicUuid) {
      return false;
    }
    if (selectedSpecialty !== 'all' && doctor.specialty !== selectedSpecialty) {
      return false;
    }
    if (normalizedQuery) {
      const clinicName = clinicMap.get(doctor.clinic_uuid)?.name.toLowerCase() ?? '';
      return (
        doctor.full_name.toLowerCase().includes(normalizedQuery) ||
        doctor.specialty.toLowerCase().includes(normalizedQuery) ||
        clinicName.includes(normalizedQuery)
      );
    }
    return true;
  });

  const selectedDoctor =
    doctors.find((doctor) => doctor.uuid === selectedDoctorUuid) ?? null;
  const selectedClinic = selectedDoctor
    ? clinicMap.get(selectedDoctor.clinic_uuid) ?? null
    : null;

  const weekDays = getWeekDays(weekStart);
  const canGoPrevWeek = weekStart.getTime() > initialWeekStart.getTime();

  const handleSelectDoctor = (doctorUuid: string) => {
    setSelectedDoctorUuid(doctorUuid);
    setSelectedSlot('');
    setFeedback(null);
  };

  const handleBackToList = () => {
    setSelectedDoctorUuid('');
    setSelectedSlot('');
    setFeedback(null);
  };

  const handleDateChange = (nextDate: string) => {
    setSelectedDate(nextDate);
    setSelectedSlot('');
    setFeedback(null);
  };

  const handleShiftWeek = (offsetDays: number) => {
    const nextStart = addDays(weekStart, offsetDays);
    if (nextStart.getTime() < initialWeekStart.getTime()) {
      return;
    }
    setWeekStart(nextStart);
    setSelectedDate(getFirstAvailableDateStr(nextStart));
    setSelectedSlot('');
    setFeedback(null);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    if (!selectedDoctor || !selectedSlot) {
      setFeedback({
        type: 'error',
        text: 'Оберіть вільний інтервал у розкладі.',
      });
      return;
    }

    setIsSubmitting(true);
    setFeedback(null);

    try {
      const trimmedName = fullName.trim();
      const trimmedPhone = phoneNumber.trim();

      let patient;
      try {
        patient = await getPatientByPhone(trimmedPhone);
      } catch (error: unknown) {
        if (isApiStatus(error, 404)) {
          patient = await createPatient({
            full_name: trimmedName,
            phone_number: trimmedPhone,
          });
        } else {
          throw error;
        }
      }

      await createAppointment({
        clinic_uuid: selectedDoctor.clinic_uuid,
        patient_uuid: patient.uuid,
        doctor_uuid: selectedDoctor.uuid,
        appointment_date: selectedSlot,
        status: 'pending',
      });

      setFeedback({
        type: 'success',
        text: `Заявку на ${formatSlotRange(selectedSlot)} подано. Очікує підтвердження адміністратора.`,
      });
      setFullName('');
      setPhoneNumber('');
      setSelectedSlot('');
      setSlotsRefreshKey((prev) => prev + 1);
    } catch (error: unknown) {
      setFeedback({
        type: 'error',
        text: getApiErrorMessage(error),
      });
      if (isApiStatus(error, 409)) {
        setSelectedSlot('');
        setSlotsRefreshKey((prev) => prev + 1);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  if (!selectedDoctor) {
    return (
      <div className="container">
        <h1 className="page-title">Лікарі та запис</h1>

        <section className="filters-section">
          <div className="filters-bar">
            <div className="field">
              <label className="field__label" htmlFor="doctor-search">
                Пошук лікаря, спеціальності або клініки
              </label>
              <input
                id="doctor-search"
                className="input"
                type="text"
                placeholder="Терапевт, Мельник..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
              />
            </div>

            <div className="field">
              <label className="field__label" htmlFor="clinic-filter">
                Клініка
              </label>
              <select
                id="clinic-filter"
                className="input"
                value={selectedClinicUuid}
                onChange={(event) => setSelectedClinicUuid(event.target.value)}
              >
                <option value="all">Усі клініки</option>
                {clinics.map((clinic) => (
                  <option key={clinic.uuid} value={clinic.uuid}>
                    {clinic.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="chips-row">
            <button
              type="button"
              className={`chip${selectedSpecialty === 'all' ? ' chip--active' : ''}`}
              onClick={() => setSelectedSpecialty('all')}
            >
              Усі спеціальності
            </button>
            {specialties.map((specialty) => (
              <button
                key={specialty}
                type="button"
                className={`chip${selectedSpecialty === specialty ? ' chip--active' : ''}`}
                onClick={() => setSelectedSpecialty(specialty)}
              >
                {specialty}
              </button>
            ))}
          </div>
        </section>

        {catalogError && (
          <div className="alert alert--error" style={{ marginBottom: '16px' }}>
            {catalogError}
          </div>
        )}

        {isLoadingCatalog ? (
          <div className="empty-state">Завантаження каталогу лікарів...</div>
        ) : filteredDoctors.length === 0 ? (
          <div className="empty-state">За вашим запитом лікарів не знайдено.</div>
        ) : (
          <div className="doctors-grid">
            {filteredDoctors.map((doctor) => {
              const clinic = clinicMap.get(doctor.clinic_uuid);

              return (
                <button
                  key={doctor.uuid}
                  type="button"
                  className="doctor-tile"
                  onClick={() => handleSelectDoctor(doctor.uuid)}
                >
                  <span className="doctor-tile__specialty">{doctor.specialty}</span>
                  <span className="doctor-tile__name">{doctor.full_name}</span>
                  <span className="doctor-tile__clinic">
                    {clinic ? `${clinic.name} · ${clinic.address}` : 'Клініка не вказана'}
                  </span>
                  <span className="doctor-tile__cta">Обрати час →</span>
                </button>
              );
            })}
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="container">
      <button type="button" className="back-btn" onClick={handleBackToList}>
        ← Назад до списку лікарів
      </button>

      <div className="doctor-topbar">
        <div>
          <span className="doctor-tile__specialty">{selectedDoctor.specialty}</span>
          <h1 className="doctor-topbar__name">{selectedDoctor.full_name}</h1>
          <div className="doctor-card__meta">
            {selectedClinic
              ? `${selectedClinic.name} · ${selectedClinic.address}`
              : 'Клініка не вказана'}
          </div>
        </div>
      </div>

      <section className="week-panel">
        <div className="week-panel__header">
          <span className="week-panel__title">{formatWeekRange(weekStart)}</span>
          <div className="week-panel__controls">
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              disabled={!canGoPrevWeek}
              onClick={() => handleShiftWeek(-7)}
            >
              ← Попередній
            </button>
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={() => handleShiftWeek(7)}
            >
              Наступний →
            </button>
          </div>
        </div>

        <div className="week-days">
          {weekDays.map((day, index) => {
            const dateStr = formatLocalDate(day);
            const disabled = isWorkdayDisabled(day);
            const isActive = selectedDate === dateStr;
            const cardClass = [
              'day-card',
              isActive ? 'day-card--active' : '',
              disabled ? 'day-card--disabled' : '',
            ]
              .filter(Boolean)
              .join(' ');

            return (
              <button
                key={dateStr}
                type="button"
                className={cardClass}
                disabled={disabled}
                onClick={() => handleDateChange(dateStr)}
              >
                <span className="day-card__weekday">{WEEKDAYS[index]}</span>
                <span className="day-card__num">{day.getDate()}</span>
                <span className="day-card__month">{MONTHS_SHORT[day.getMonth()]}</span>
              </button>
            );
          })}
        </div>
      </section>

      <div className="schedule-workspace">
        <div>
          <div className="legend-row">
            <span className="legend-item">
              <span className="status-dot status-dot--free" />
              Вільно
            </span>
            <span className="legend-item">
              <span className="status-dot status-dot--partial" />
              Частково зайнято
            </span>
            <span className="legend-item">
              <span className="status-dot status-dot--busy" />
              Зайнято / минуло
            </span>
          </div>

          {isLoadingSlots ? (
            <div className="empty-state">Завантаження розкладу...</div>
          ) : (
            <DaySchedule
              key={`${selectedDoctor.uuid}-${selectedDate}`}
              selectedDate={selectedDate}
              busySlots={busySlots}
              selectedSlot={selectedSlot}
              onSelectSlot={(slot) => {
                setSelectedSlot(slot);
                setFeedback(null);
              }}
            />
          )}
        </div>

        <aside className="booking-sidebar">
          <h2 className="booking-sidebar__title">Оформлення заявки</h2>

          <div className="selected-slot-box">
            <span className="selected-slot-box__label">Обраний інтервал</span>
            <span className="selected-slot-box__value">
              {selectedSlot ? formatSlotRange(selectedSlot) : 'Оберіть годину ліворуч'}
            </span>
          </div>

          <form className="booking-form" onSubmit={handleSubmit}>
            <div className="field">
              <label className="field__label" htmlFor="patient-name">
                ПІБ пацієнта
              </label>
              <input
                id="patient-name"
                className="input"
                type="text"
                required
                minLength={2}
                maxLength={100}
                placeholder="Іваненко Іван Іванович"
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
              />
            </div>

            <div className="field">
              <label className="field__label" htmlFor="patient-phone">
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

            <button
              type="submit"
              className="btn btn--primary btn--block"
              disabled={isSubmitting || !selectedSlot}
            >
              {isSubmitting ? 'Відправка...' : 'Подати заявку'}
            </button>

            {feedback && (
              <div
                className={`alert ${feedback.type === 'success' ? 'alert--success' : 'alert--error'}`}
              >
                {feedback.text}
              </div>
            )}
          </form>
        </aside>
      </div>
    </div>
  );
}