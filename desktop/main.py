import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QDialog,
    QMessageBox
)
from database import engine
import models
from patients_tab import PatientsTab
from appointments_tab import AppointmentsTab
from login_dialog import LoginDialog
from services.sync_service import SyncWorker

class MainWindow(QMainWindow):
    def __init__(self, user: models.User, license_info: dict):
        super().__init__()
        self.current_user = user
        self.license_info = license_info
        self.sync_worker: SyncWorker | None = None

        self.setWindowTitle(f"Clinic Management System — {user.username} ({user.role})")
        self.resize(900, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        top_bar = QHBoxLayout()
        title_label = QLabel("Система обліку клініки")
        title_label.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.sync_button = QPushButton("Синхронізувати")
        self.sync_button.clicked.connect(self.on_sync_clicked)

        top_bar.addWidget(title_label)
        top_bar.addStretch()
        top_bar.addWidget(self.sync_button)
        main_layout.addLayout(top_bar)

        self.tabs = QTabWidget()
        self.appointments_tab = AppointmentsTab(self.current_user)
        self.tabs.addTab(self.appointments_tab, "Розклад прийомів")
        self.patients_tab = PatientsTab(self.current_user)
        self.tabs.addTab(self.patients_tab, "База пацієнтів")
        main_layout.addWidget(self.tabs)
        self.tabs.currentChanged.connect(self.on_tab_changed)

        self.statusBar().showMessage(
            f"Роль: {user.role} | {license_info.get('message', '')}"
        )
        if self.current_user.role == "doctor":
            self.sync_button.setVisible(False)

    def on_sync_clicked(self):
        if self.sync_worker and self.sync_worker.isRunning():
            return

        self.sync_button.setEnabled(False)
        self.sync_button.setText("Синхронізація...")

        self.sync_worker = SyncWorker(self.current_user.clinic_uuid)
        self.sync_worker.finished_sync.connect(self.on_sync_finished)
        self.sync_worker.start()

    def on_sync_finished(self, success: bool, message: str):
        self.sync_button.setEnabled(True)
        self.sync_button.setText("Синхронізувати")

        if success:
            self.appointments_tab.refresh_data()
            self.patients_tab.load_patients()
            QMessageBox.information(self, "Синхронізація", message)
        else:
            QMessageBox.warning(self, "Помилка синхронізації", message)

    def on_tab_changed(self, index: int):
        if index == 0:
            self.appointments_tab.refresh_data()
        elif index == 1:
            self.patients_tab.load_patients()


if __name__ == "__main__":
    models.Base.metadata.create_all(bind=engine)

    app = QApplication(sys.argv)
    login_dialog = LoginDialog()
    if login_dialog.exec() == QDialog.DialogCode.Accepted and login_dialog.authenticated_user:
        window = MainWindow(
            user=login_dialog.authenticated_user,
            license_info=login_dialog.license_info or {},
        )
        window.show()
        sys.exit(app.exec())