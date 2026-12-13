from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from database import SessionLocal
import models

STATUS_LABELS = {
    "pending": "Очікує підтвердження",
    "confirmed": "Підтверджено",
    "rejected": "Відхилено",
    "conflict": "Конфлікт часу",
    "completed": "Завершено",
}


class VisitHistoryDialog(QDialog):
    def __init__(self, patient: models.Patient, parent=None):
        super().__init__(parent)
        self.patient = patient
        self.setWindowTitle(f"Історія візитів — {patient.full_name}")
        self.resize(620, 380)
        self._init_ui()
        self._load_history()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        header = QLabel(f"Пацієнт: {self.patient.full_name} ({self.patient.phone_number})")
        header.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(header)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Дата та час", "Лікар", "Статус"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table)

        close_btn = QPushButton("Закрити")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

    def _load_history(self) -> None:
        db = SessionLocal()
        try:
            doctors = {
                doc.uuid: f"{doc.full_name} ({doc.specialty})"
                for doc in db.query(models.Doctor).all()
            }
            appointments = (
                db.query(models.Appointment)
                .filter(models.Appointment.patient_uuid == self.patient.uuid)
                .order_by(models.Appointment.appointment_date.desc())
                .all()
            )

            self.table.setRowCount(len(appointments))
            for row, item in enumerate(appointments):
                doctor_text = doctors.get(item.doctor_uuid, "Лікар не вказаний")
                status_text = STATUS_LABELS.get(item.status, item.status)

                self.table.setItem(row, 0, QTableWidgetItem(item.appointment_date))
                self.table.setItem(row, 1, QTableWidgetItem(doctor_text))
                self.table.setItem(row, 2, QTableWidgetItem(status_text))
        finally:
            db.close()