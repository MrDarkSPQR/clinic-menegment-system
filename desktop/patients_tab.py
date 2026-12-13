from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QMessageBox,
    QAbstractItemView
)
from sqlalchemy.exc import IntegrityError
from database import SessionLocal
import models
from PyQt6.QtCore import QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator
from utils import normalize_ua_phone
from visit_history_dialog import VisitHistoryDialog

class PatientsTab(QWidget):
    def __init__(self, user: models.User | None = None):
        super().__init__()
        self.current_user = user
        layout = QVBoxLayout(self)

        form_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("ПІБ пацієнта")
        self.name_input.setMaxLength(100)
        self.name_input.returnPressed.connect(self.add_patient)

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Номер телефону (+380...)")
        self.phone_input.setMaxLength(15)
        phone_validator = QRegularExpressionValidator(QRegularExpression(r"^\+?[0-9]{0,15}$"))
        self.phone_input.setValidator(phone_validator)
        self.phone_input.returnPressed.connect(self.add_patient)

        self.add_button = QPushButton("Додати пацієнта")
        self.add_button.clicked.connect(self.add_patient)

        self.history_button = QPushButton("Історія візитів")
        self.history_button.clicked.connect(self.open_visit_history)

        self.delete_button = QPushButton("Видалити")
        self.delete_button.clicked.connect(self.delete_patient)

        form_layout.addWidget(self.name_input)
        form_layout.addWidget(self.phone_input)
        form_layout.addWidget(self.add_button)
        form_layout.addWidget(self.history_button)
        form_layout.addWidget(self.delete_button)
        layout.addLayout(form_layout)

        if self.current_user and self.current_user.role == "doctor":
            self.delete_button.setVisible(False)

        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Пошук:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введіть ПІБ або номер телефону...")
        self.search_input.textChanged.connect(self.load_patients)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["ID", "ПІБ", "Телефон", "Статус синхронізації"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(self.open_visit_history)
        layout.addWidget(self.table)

        self.load_patients()

    def load_patients(self):
        query_text = self.search_input.text().strip().lower()
        db = SessionLocal()
        try:
            patients = db.query(models.Patient).order_by(models.Patient.full_name).all()
            if query_text:
                patients = [
                    p
                    for p in patients
                    if query_text in p.full_name.lower() or query_text in p.phone_number.lower()
                ]
            self.table.setRowCount(len(patients))

            for row_idx, patient in enumerate(patients):
                self.table.setItem(row_idx, 0, QTableWidgetItem(str(patient.id)))
                self.table.setItem(row_idx, 1, QTableWidgetItem(patient.full_name))
                self.table.setItem(row_idx, 2, QTableWidgetItem(patient.phone_number))
                self.table.setItem(row_idx, 3, QTableWidgetItem(patient.sync_status))
        finally:
            db.close()

    def add_patient(self):
        full_name = self.name_input.text().strip()
        phone_number = self.phone_input.text().strip()

        if not full_name or not phone_number:
            QMessageBox.warning(self, "Помилка", "Заповніть ПІБ та номер телефону.")
            return
        if len(full_name) < 2:
            QMessageBox.warning(self, "Помилка", "ПІБ має містити щонайменше 2 символи.")
            return

        try:
            phone_number = normalize_ua_phone(phone_number)
        except ValueError as exc:
            QMessageBox.warning(self, "Помилка", str(exc))
            return
        
        db = SessionLocal()
        try:
            new_patient = models.Patient(
                full_name=full_name,
                phone_number=phone_number,
            )
            db.add(new_patient)
            db.commit()

            self.name_input.clear()
            self.phone_input.clear()
            self.load_patients()
        except IntegrityError:
            db.rollback()
            QMessageBox.warning(self, "Дублікат", "Пацієнт із таким номером телефону вже існує.")
        finally:
            db.close()

    def open_visit_history(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Помилка", "Оберіть пацієнта у таблиці для перегляду історії.")
            return

        patient_id = int(self.table.item(current_row, 0).text())
        db = SessionLocal()
        try:
            patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
            if patient:
                dialog = VisitHistoryDialog(patient, self)
                dialog.exec()
        finally:
            db.close()

    def delete_patient(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Помилка", "Оберіть пацієнта у таблиці для видалення.")
            return

        patient_id = int(self.table.item(current_row, 0).text())
        patient_name = self.table.item(current_row, 1).text()

        reply = QMessageBox.question(
            self,
            "Підтвердження видалення",
            f"Видалити пацієнта {patient_name} та всі його записи на прийом?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        db = SessionLocal()
        try:
            patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
            if patient:
                db.delete(patient)
                db.commit()
            self.load_patients()
        except Exception as exc:
            db.rollback()
            QMessageBox.critical(self, "Помилка БД", f"Не вдалося видалити пацієнта: {exc}")
        finally:
            db.close()

    def delete_patient(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.warning(self, "Помилка", "Оберіть пацієнта у таблиці для видалення.")
            return

        patient_id = int(self.table.item(current_row, 0).text())
        patient_name = self.table.item(current_row, 1).text()

        reply = QMessageBox.question(
            self,
            "Підтвердження видалення",
            f"Видалити пацієнта {patient_name} та всі його записи на прийом?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        db = SessionLocal()
        try:
            patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
            if patient:
                db.delete(patient)
                db.commit()
            self.load_patients()
        finally:
            db.close()