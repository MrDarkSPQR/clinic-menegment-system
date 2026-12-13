from datetime import datetime, timezone
from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateTimeEdit,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy.orm import joinedload
from database import SessionLocal
import models
from utils import check_doctor_conflict, snap_to_15_min

STATUS_LABELS = {
    "pending": "Очікує підтвердження",
    "confirmed": "Підтверджено",
    "rejected": "Відхилено",
    "conflict": "Конфлікт часу",
    "completed": "Завершено",
}


class AppointmentsTab(QWidget):
    def __init__(self, user: models.User | None = None):
        super().__init__()
        self.current_user = user
        layout = QVBoxLayout(self)

        form_layout = QHBoxLayout()

        self.patient_combo = QComboBox()
        self.doctor_combo = QComboBox()

        self.datetime_input = QDateTimeEdit(QDateTime.currentDateTime())
        self.datetime_input.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.datetime_input.setCalendarPopup(True)
        self.datetime_input.setMinimumDateTime(QDateTime.currentDateTime())

        self.add_button = QPushButton("Записати на прийом")
        self.add_button.clicked.connect(self.add_appointment)

        self.delete_button = QPushButton("Видалити")
        self.delete_button.clicked.connect(self.delete_appointment)

        form_layout.addWidget(self.patient_combo, 2)
        form_layout.addWidget(self.doctor_combo, 2)
        form_layout.addWidget(self.datetime_input, 1)
        form_layout.addWidget(self.add_button, 1)
        form_layout.addWidget(self.delete_button, 1)
        layout.addLayout(form_layout)

        actions_layout = QHBoxLayout()
        actions_layout.addWidget(QLabel("Фільтр лікаря:"))

        self.filter_doctor_combo = QComboBox()
        self.filter_doctor_combo.currentIndexChanged.connect(self.load_appointments)
        actions_layout.addWidget(self.filter_doctor_combo, 2)

        actions_layout.addStretch()

        self.confirm_button = QPushButton("Підтвердити")
        self.confirm_button.clicked.connect(self.confirm_appointment)

        self.reschedule_button = QPushButton("Перенести на обраний час")
        self.reschedule_button.clicked.connect(self.reschedule_appointment)

        self.reject_button = QPushButton("Відхилити")
        self.reject_button.clicked.connect(self.reject_appointment)

        actions_layout.addWidget(self.confirm_button)
        actions_layout.addWidget(self.reschedule_button)
        actions_layout.addWidget(self.reject_button)
        layout.addLayout(actions_layout)

        if self.current_user and self.current_user.role == "doctor":
            self.delete_button.setVisible(False)
            self.reject_button.setVisible(False)

        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Пацієнт",
            "Лікар",
            "Дата і час",
            "Статус",
            "Синхронізація",
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

        self.refresh_data()

    def refresh_data(self):
        self.datetime_input.setMinimumDateTime(QDateTime.currentDateTime().addSecs(-60))
        self.load_patients_combo()
        self.load_doctors_combo()
        self.load_appointments()

    def load_patients_combo(self):
        db = SessionLocal()
        try:
            self.patient_combo.clear()
            patients = db.query(models.Patient).order_by(models.Patient.full_name).all()
            for patient in patients:
                self.patient_combo.addItem(
                    f"{patient.full_name} ({patient.phone_number})",
                    patient.uuid,
                )
        finally:
            db.close()

    def load_doctors_combo(self):
        db = SessionLocal()
        try:
            current_filter_uuid = self.filter_doctor_combo.currentData()
            self.doctor_combo.clear()

            self.filter_doctor_combo.blockSignals(True)
            self.filter_doctor_combo.clear()
            self.filter_doctor_combo.addItem("Усі лікарі клініки", None)

            query = db.query(models.Doctor).filter(models.Doctor.is_active == True)
            if self.current_user:
                query = query.filter(models.Doctor.clinic_uuid == self.current_user.clinic_uuid)

            doctors = query.order_by(models.Doctor.full_name).all()
            for doc in doctors:
                label = f"{doc.full_name} ({doc.specialty})"
                self.doctor_combo.addItem(label, doc.uuid)
                self.filter_doctor_combo.addItem(label, doc.uuid)

            if current_filter_uuid:
                idx = self.filter_doctor_combo.findData(current_filter_uuid)
                if idx >= 0:
                    self.filter_doctor_combo.setCurrentIndex(idx)
            self.filter_doctor_combo.blockSignals(False)
        finally:
            db.close()

    def load_appointments(self):
        db = SessionLocal()
        try:
            doctors_map = {
                doc.uuid: f"{doc.full_name} ({doc.specialty})"
                for doc in db.query(models.Doctor).all()
            }

            query = db.query(models.Appointment).options(
                joinedload(models.Appointment.patient)
            )
            if self.current_user:
                query = query.filter(
                    models.Appointment.clinic_uuid == self.current_user.clinic_uuid
                )

            selected_doctor_uuid = self.filter_doctor_combo.currentData()
            if selected_doctor_uuid:
                query = query.filter(models.Appointment.doctor_uuid == selected_doctor_uuid)

            appointments = query.order_by(models.Appointment.appointment_date.desc()).all()

            self.table.setRowCount(len(appointments))
            for row_idx, app in enumerate(appointments):
                patient_name = app.patient.full_name if app.patient else "Невідомий"
                doctor_label = doctors_map.get(app.doctor_uuid, "Лікар не вказаний")
                status_label = STATUS_LABELS.get(app.status, app.status)
                sync_label = "Синхронізовано" if app.sync_status == "synced" else "Очікує відправки"

                self.table.setItem(row_idx, 0, QTableWidgetItem(str(app.id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(patient_name))
                self.table.setItem(row_idx, 2, QTableWidgetItem(doctor_label))
                self.table.setItem(row_idx, 3, QTableWidgetItem(app.appointment_date))
                self.table.setItem(row_idx, 4, QTableWidgetItem(status_label))
                self.table.setItem(row_idx, 5, QTableWidgetItem(sync_label))
        finally:
            db.close()

    def _resolve_clinic_uuid(self, db) -> str | None:
        if self.current_user:
            return self.current_user.clinic_uuid
        clinic = db.query(models.Clinic).first()
        return clinic.uuid if clinic else None

    def add_appointment(self):
        patient_uuid = self.patient_combo.currentData()
        if not patient_uuid:
            QMessageBox.warning(self, "Помилка", "Спочатку додайте хоча б одного пацієнта.")
            return

        doctor_uuid = self.doctor_combo.currentData()
        if not doctor_uuid:
            QMessageBox.warning(self, "Помилка", "Оберіть лікаря зі списку.")
            return

        raw_dt = self.datetime_input.dateTime().toPyDateTime()
        snapped_dt = snap_to_15_min(raw_dt)
        if snapped_dt < datetime.now().replace(second=0, microsecond=0):
            QMessageBox.warning(self, "Помилка", "Неможливо записати пацієнта на минулий час.")
            return

        appointment_date = snapped_dt.strftime("%Y-%m-%d %H:%M")

        db = SessionLocal()
        try:
            clinic_uuid = self._resolve_clinic_uuid(db)
            if not clinic_uuid:
                QMessageBox.warning(self, "Помилка", "У локальній базі не знайдено клініку.")
                return

            if check_doctor_conflict(db, doctor_uuid, snapped_dt):
                QMessageBox.warning(
                    self,
                    "Конфлікт розкладу",
                    f"Слот {appointment_date} у цього лікаря вже зайнятий (сітка 15 хв).",
                )
                return

            new_appointment = models.Appointment(
                clinic_uuid=clinic_uuid,
                patient_uuid=patient_uuid,
                doctor_uuid=doctor_uuid,
                appointment_date=appointment_date,
                status="confirmed",
                sync_status="pending",
                updated_at=datetime.now(timezone.utc),
            )
            db.add(new_appointment)
            db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося зберегти запис: {e}")
        finally:
            db.close()

    def _get_selected_appointment_id(self) -> int | None:
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Помилка", "Оберіть запис у таблиці.")
            return None
        return int(self.table.item(current_row, 0).text())

    def confirm_appointment(self):
        appointment_id = self._get_selected_appointment_id()
        if appointment_id is None:
            return

        db = SessionLocal()
        try:
            app = db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
            if not app:
                return

            target_dt = datetime.fromisoformat(app.appointment_date)
            if check_doctor_conflict(db, app.doctor_uuid, target_dt, exclude_uuid=app.uuid):
                QMessageBox.warning(
                    self,
                    "Конфлікт розкладу",
                    "Цей час уже зайнятий іншим активним записом. Перенесіть візит на інший слот.",
                )
                return

            app.status = "confirmed"
            app.sync_status = "pending"
            app.updated_at = datetime.now(timezone.utc)
            db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося підтвердити запис: {e}")
        finally:
            db.close()

    def reschedule_appointment(self):
        appointment_id = self._get_selected_appointment_id()
        if appointment_id is None:
            return

        raw_dt = self.datetime_input.dateTime().toPyDateTime()
        snapped_dt = snap_to_15_min(raw_dt)
        if snapped_dt < datetime.now().replace(second=0, microsecond=0):
            QMessageBox.warning(self, "Помилка", "Оберіть майбутній час у полі дати зверху.")
            return

        new_date_str = snapped_dt.strftime("%Y-%m-%d %H:%M")

        db = SessionLocal()
        try:
            app = db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
            if not app:
                return

            if check_doctor_conflict(db, app.doctor_uuid, snapped_dt, exclude_uuid=app.uuid):
                QMessageBox.warning(
                    self,
                    "Конфлікт розкладу",
                    f"Слот {new_date_str} у цього лікаря вже зайнятий.",
                )
                return

            app.appointment_date = new_date_str
            app.status = "confirmed"
            app.sync_status = "pending"
            app.updated_at = datetime.now(timezone.utc)
            db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося перенести запис: {e}")
        finally:
            db.close()

    def reject_appointment(self):
        appointment_id = self._get_selected_appointment_id()
        if appointment_id is None:
            return

        db = SessionLocal()
        try:
            app = db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
            if not app:
                return

            app.status = "rejected"
            app.sync_status = "pending"
            app.updated_at = datetime.now(timezone.utc)
            db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося відхилити запис: {e}")
        finally:
            db.close()

    def delete_appointment(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Помилка", "Оберіть запис у таблиці для видалення.")
            return

        appointment_id = int(self.table.item(current_row, 0).text())

        reply = QMessageBox.question(
            self,
            "Підтвердження видалення",
            "Видалити обраний запис на прийом?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        db = SessionLocal()
        try:
            appointment = db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
            if appointment:
                db.delete(appointment)
                db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося видалити запис: {e}")
        finally:
            db.close()