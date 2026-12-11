from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)
from database import SessionLocal
import models
from services.auth_service import AuthService
from services.license_manager import LicenseManager


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Авторизація — Clinic Management System")
        self.setMinimumWidth(380)
        self.authenticated_user: models.User | None = None
        self.license_info: dict | None = None
        self._pending_user: models.User | None = None
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)

        form_layout = QFormLayout()
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Наприклад: admin")

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("Введіть пароль")
        self.password_input.returnPressed.connect(self._handle_login)

        form_layout.addRow("Логін:", self.username_input)
        form_layout.addRow("Пароль:", self.password_input)
        layout.addLayout(form_layout)

        self.login_btn = QPushButton("Увійти в систему")
        self.login_btn.clicked.connect(self._handle_login)
        layout.addWidget(self.login_btn)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.license_group = QGroupBox("Активація ліцензії")
        lic_layout = QVBoxLayout(self.license_group)

        self.hwid_label = QLabel(f"HWID ПК: {LicenseManager.get_machine_hwid()[:16]}...")
        lic_layout.addWidget(self.hwid_label)

        key_row = QHBoxLayout()
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("CLINIC-PRO-XXXXX")
        self.activate_btn = QPushButton("Активувати")
        self.activate_btn.clicked.connect(self._handle_activate)
        key_row.addWidget(self.key_input)
        key_row.addWidget(self.activate_btn)

        lic_layout.addLayout(key_row)
        self.license_group.setVisible(False)
        layout.addWidget(self.license_group)

    def _handle_login(self) -> None:
        db = SessionLocal()
        try:
            user, auth_msg = AuthService.login(
                db,
                self.username_input.text(),
                self.password_input.text(),
            )
            if not user:
                self.status_label.setText(auth_msg)
                return

            lic_status = LicenseManager.check_access(db, user.clinic_uuid)
            if not lic_status["is_active"]:
                self._pending_user = user
                self.status_label.setText(
                    f"Доступ заблоковано: {lic_status['message']}. Введіть ключ активації."
                )
                self.license_group.setVisible(True)
                return

            self.authenticated_user = user
            self.license_info = lic_status
            self.accept()
        finally:
            db.close()

    def _handle_activate(self) -> None:
        if not self._pending_user:
            return
        db = SessionLocal()
        try:
            ok, msg = LicenseManager.activate_key(
                db,
                self._pending_user.clinic_uuid,
                self.key_input.text(),
            )
            if not ok:
                QMessageBox.warning(self, "Помилка активації", msg)
                return

            lic_status = LicenseManager.check_access(db, self._pending_user.clinic_uuid)
            self.authenticated_user = self._pending_user
            self.license_info = lic_status
            QMessageBox.information(self, "Успіх", msg)
            self.accept()
        finally:
            db.close()