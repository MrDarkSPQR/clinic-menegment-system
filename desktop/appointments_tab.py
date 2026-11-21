from PyQt6.QtCore import QDateTime
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QComboBox,
    QDateTimeEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
)
from database import SessionLocal
import models
from datetime import datetime
from sqlalchemy.orm import joinedload


class AppointmentsTab(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)

        form_layout = QHBoxLayout()

        self.patient_combo = QComboBox()
        self.doctor_combo = QComboBox()
        self.doctor_combo.addItems([
            "Д-р Ковальчук (Терапевт)",
            "Д-р Мельник (Стоматолог)",
            "Д-р Бондаренко (Хірург)",
        ])

        self.datetime_input = QDateTimeEdit(QDateTime.currentDateTime())
        self.datetime_input.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.datetime_input.setCalendarPopup(True)
        self.datetime_input.setMinimumDateTime(QDateTime.currentDateTime())

        self.add_button = QPushButton("Записати на прийом")
        self.add_button.clicked.connect(self.add_appointment)

        form_layout.addWidget(self.patient_combo, 2)
        form_layout.addWidget(self.doctor_combo, 2)
        form_layout.addWidget(self.datetime_input, 1)
        form_layout.addWidget(self.add_button, 1)
        self.delete_button = QPushButton("Видалити")
        self.delete_button.clicked.connect(self.delete_appointment)
        form_layout.addWidget(self.delete_button, 1)
        layout.addLayout(form_layout)

        self.table = QTableWidget()
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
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
        self.load_patients_combo()
        self.load_appointments()

    def load_patients_combo(self):
        db = SessionLocal()
        try:
            self.patient_combo.clear()
            patients = db.query(models.Patient).all()
            for patient in patients:
                self.patient_combo.addItem(
                    f"{patient.full_name} ({patient.phone_number})",
                    patient.uuid,
                )
        finally:
            db.close()

    def load_appointments(self):
        db = SessionLocal()
        try:
            appointments = (
                db.query(models.Appointment)
                .options(joinedload(models.Appointment.patient))
                .order_by(models.Appointment.appointment_date.desc())
                .all()
            )

            self.table.setRowCount(len(appointments))
            for row_idx, app in enumerate(appointments):
                patient_name = app.patient.full_name if app.patient else "Невідомий"
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(app.id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(patient_name))
                self.table.setItem(row_idx, 2, QTableWidgetItem(app.doctor_name))
                self.table.setItem(row_idx, 3, QTableWidgetItem(app.appointment_date))
                self.table.setItem(row_idx, 4, QTableWidgetItem(app.status))
                self.table.setItem(row_idx, 5, QTableWidgetItem(app.sync_status))
        finally:
            db.close()

    def add_appointment(self):
        patient_uuid = self.patient_combo.currentData()
        if not patient_uuid:
            QMessageBox.warning(self, "Помилка", "Спочатку додайте хоча б одного пацієнта.")
            return

        doctor_name = self.doctor_combo.currentText()
        appointment_date = self.datetime_input.dateTime().toString("yyyy-MM-dd HH:mm")

        if self.datetime_input.dateTime() < QDateTime.currentDateTime():
            QMessageBox.warning(self, "Помилка", "Неможливо записати пацієнта на минулий час.")
            return

        db = SessionLocal()
        try:
            new_dt = datetime.strptime(appointment_date, "%Y-%m-%d %H:%M")
            day_prefix = appointment_date[:10]

            existing_appointments = db.query(models.Appointment).filter(
                models.Appointment.doctor_name == doctor_name,
                models.Appointment.appointment_date.like(f"{day_prefix}%"),
                models.Appointment.status != "cancelled",
            ).all()

            for existing in existing_appointments:
                existing_dt = datetime.strptime(existing.appointment_date, "%Y-%m-%d %H:%M")
                if abs((existing_dt - new_dt).total_seconds()) < 1800:
                    QMessageBox.warning(
                        self,
                        "Конфлікт розкладу",
                        f"Час перетинається з іншим записом ({existing.appointment_date}). Мінімальний інтервал — 30 хв.",
                    )
                    return

            new_appointment = models.Appointment(
                patient_uuid=patient_uuid,
                doctor_name=doctor_name,
                appointment_date=appointment_date,
            )
            db.add(new_appointment)
            db.commit()
            self.load_appointments()
        except Exception as e:
            db.rollback()
            QMessageBox.critical(self, "Помилка бази даних", f"Не вдалося зберегти запис: {e}")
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