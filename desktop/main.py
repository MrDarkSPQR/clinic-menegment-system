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
)
from database import engine
import models
from patients_tab import PatientsTab
from appointments_tab import AppointmentsTab

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Clinic Management System — Робоче місце адміністратора")
        self.resize(900, 600)

        # У QMainWindow усі елементи обов'язково кладуться всередину centralWidget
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

        # Вкладки для розділення розкладу та списку пацієнтів
        self.tabs = QTabWidget()
        self.appointments_tab = AppointmentsTab()
        self.tabs.addTab(self.appointments_tab, "Розклад прийомів")
        self.patients_tab = PatientsTab()
        self.tabs.addTab(self.patients_tab, "База пацієнтів")
        main_layout.addWidget(self.tabs)
        self.tabs.currentChanged.connect(self.on_tab_changed)

    def on_sync_clicked(self):
        print("Запуск синхронізації...")

    def on_tab_changed(self, index: int):
        if index == 0:
            self.appointments_tab.refresh_data()
        elif index == 1:
            self.patients_tab.load_patients()


if __name__ == "__main__":
    models.Base.metadata.create_all(bind=engine)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())