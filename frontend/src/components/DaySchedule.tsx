import { useState } from 'react';

interface DayScheduleProps {
  selectedDate: string;
  busySlots: string[];
  selectedSlot: string;
  onSelectSlot: (slot: string) => void;
}

const HOUR_ROWS = [
  [9, 10, 11, 12],
  [13, 14, 15, 16],
];
const LUNCH_HOUR = 13;
const QUARTERS = [0, 15, 30, 45];

const pad = (value: number): string => String(value).padStart(2, '0');

const isPastSlot = (dateStr: string, hour: number, minute: number): boolean => {
  const [year, month, day] = dateStr.split('-').map(Number);
  const slotDate = new Date(year, month - 1, day, hour, minute, 0, 0);
  return slotDate < new Date();
};

export function DaySchedule({
  selectedDate,
  busySlots,
  selectedSlot,
  onSelectSlot,
}: DayScheduleProps) {
  const [expandedHour, setExpandedHour] = useState<number | null>(null);

  const busySet = new Set(
    busySlots.map((item) => item.replace('T', ' ').slice(0, 16)),
  );

  const buildIntervals = (hour: number) =>
    QUARTERS.map((minute) => {
      const fullValue = `${selectedDate} ${pad(hour)}:${pad(minute)}`;
      const endHour = minute === 45 ? hour + 1 : hour;
      const endMinute = minute === 45 ? 0 : minute + 15;
      const label = `${pad(hour)}:${pad(minute)}–${pad(endHour)}:${pad(endMinute)}`;

      let state: 'free' | 'busy' | 'past' = 'free';
      if (busySet.has(fullValue)) {
        state = 'busy';
      } else if (isPastSlot(selectedDate, hour, minute)) {
        state = 'past';
      }

      return { fullValue, label, state };
    });

  return (
    <div className="schedule-rows">
      {HOUR_ROWS.map((rowHours, rowIndex) => {
        const activeHourInRow = rowHours.includes(expandedHour ?? -1)
          ? expandedHour
          : null;
        const activeIntervals =
          activeHourInRow !== null ? buildIntervals(activeHourInRow) : [];

        return (
          <div key={rowIndex} className="schedule-rows">
            <div className="hours-grid">
              {rowHours.map((hour) => {
                if (hour === LUNCH_HOUR) {
                  return (
                    <div key={hour} className="hour-tile hour-tile--lunch">
                      <span className="hour-tile__time">{pad(hour)}:00</span>
                      <span className="hour-tile__status">Обідня перерва</span>
                    </div>
                  );
                }

                const intervals = buildIntervals(hour);
                const freeCount = intervals.filter((item) => item.state === 'free').length;
                const pastCount = intervals.filter((item) => item.state === 'past').length;
                const isOpen = expandedHour === hour;
                const isDisabled = freeCount === 0;

                let dotClass = 'status-dot status-dot--free';
                let statusText = `${freeCount} з 4 вільно`;

                if (freeCount === 0) {
                  dotClass = 'status-dot status-dot--busy';
                  statusText = pastCount === 4 ? 'Минуло' : 'Зайнято';
                } else if (freeCount < 4) {
                  dotClass = 'status-dot status-dot--partial';
                }

                const tileClass = [
                  'hour-tile',
                  isOpen ? 'hour-tile--open' : '',
                  isDisabled ? (pastCount === 4 ? 'hour-tile--past' : 'hour-tile--busy') : '',
                ]
                  .filter(Boolean)
                  .join(' ');

                return (
                  <button
                    key={hour}
                    type="button"
                    className={tileClass}
                    disabled={isDisabled}
                    onClick={() => setExpandedHour(isOpen ? null : hour)}
                  >
                    <span className="hour-tile__time">{pad(hour)}:00</span>
                    <span className="hour-tile__status">
                      {!isOpen && <span className={dotClass} />}
                      {statusText}
                    </span>
                  </button>
                );
              })}
            </div>

            {activeHourInRow !== null && (
              <div className="subgrid-panel">
                <div className="subgrid-panel__header">
                  <span>
                    {pad(activeHourInRow)}:00 – {pad(activeHourInRow + 1)}:00
                  </span>
                  <button
                    type="button"
                    className="btn btn--ghost btn--sm"
                    onClick={() => setExpandedHour(null)}
                  >
                    Закрити
                  </button>
                </div>

                <div className="subgrid-slots">
                  {activeIntervals.map((slot) => {
                    const isSelected = selectedSlot === slot.fullValue;
                    const stateLabel =
                      slot.state === 'free'
                        ? isSelected
                          ? 'Обрано'
                          : 'Вільно'
                        : slot.state === 'busy'
                          ? 'Зайнято'
                          : 'Минуло';

                    const slotClass = [
                      'slot-tile',
                      slot.state === 'busy' ? 'slot-tile--busy' : '',
                      slot.state === 'past' ? 'slot-tile--past' : '',
                      isSelected ? 'slot-tile--selected' : '',
                    ]
                      .filter(Boolean)
                      .join(' ');

                    return (
                      <button
                        key={slot.fullValue}
                        type="button"
                        className={slotClass}
                        disabled={slot.state !== 'free'}
                        onClick={() => onSelectSlot(slot.fullValue)}
                      >
                        <span className="slot-tile__range">{slot.label}</span>
                        <span className="slot-tile__meta">{stateLabel}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}