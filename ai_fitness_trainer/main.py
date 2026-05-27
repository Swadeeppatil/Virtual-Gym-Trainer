import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout, 
                             QVBoxLayout, QPushButton, QLabel, QStackedWidget, QFrame)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QFont, QColor

from database_manager import DatabaseManager
from settings import SettingsManager
from ai_coach import AICoach
from dashboard import DashboardWidget
from ui import WorkoutScreen, ProfileWidget, SettingsWidget

class FitnessTrainerApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Initialize Core Systems
        self.db = DatabaseManager()
        self.settings = SettingsManager()
        self.coach = AICoach()
        
        # Set Up Active User ID
        self.user_id = self.init_default_user()
        
        self.setWindowTitle("AURA FIT AI - Virtual Gym Trainer")
        self.setMinimumSize(1250, 680)
        self.setup_ui()
        
        # Load active user profile and update pages
        self.change_active_user(self.user_id)
        
        # Optional: Initialize Voice Commands callback if enabled
        if self.settings.get("voice_commands"):
            self.start_voice_control()

    def init_default_user(self):
        # Checks if we have at least one user, if not prompt with AccountCreationDialog
        users = self.db.get_all_users()
        if not users:
            from ui import AccountCreationDialog
            from PyQt5.QtWidgets import QDialog
            dialog = AccountCreationDialog(self.db, self)
            if dialog.exec_() == QDialog.Accepted and dialog.user_id:
                return dialog.user_id
            else:
                return self.db.add_user("Guest User", weight=75.0, height=178.0, age=28, gender="Male", level="Beginner", goal="Fat Loss")
        return users[0][0]

    def setup_ui(self):
        # Central Widget & Main Layout
        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 1. SIDEBAR NAVIGATION
        sidebar = QFrame()
        sidebar.setFixedWidth(200)
        sidebar.setObjectName("Sidebar")
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(10)
        
        # Glowing Logo Header
        logo_label = QLabel("AURA FIT")
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFont(QFont("Outfit", 18, QFont.Bold))
        logo_label.setStyleSheet("color: #00F0FF; padding: 25px 0 5px 0; letter-spacing: 2px;")
        
        logo_sub = QLabel("AI TRAINER")
        logo_sub.setAlignment(Qt.AlignCenter)
        logo_sub.setFont(QFont("Outfit", 8, QFont.Bold))
        logo_sub.setStyleSheet("color: #8c8c9a; padding-bottom: 25px; letter-spacing: 4px;")
        
        sidebar_layout.addWidget(logo_label)
        sidebar_layout.addWidget(logo_sub)
        
        # Navigation Buttons
        self.btn_dashboard = self.create_nav_button("Dashboard", 0)
        self.btn_workout = self.create_nav_button("Start Workout", 1)
        self.btn_profile = self.create_nav_button("User Profile", 2)
        self.btn_settings = self.create_nav_button("Settings", 3)
        
        sidebar_layout.addWidget(self.btn_dashboard)
        sidebar_layout.addWidget(self.btn_workout)
        sidebar_layout.addWidget(self.btn_profile)
        sidebar_layout.addWidget(self.btn_settings)
        
        # Add prominent + Create Account button in sidebar
        self.btn_new_user = QPushButton("+ Create Account")
        self.btn_new_user.setFont(QFont("Outfit", 9, QFont.Bold))
        self.btn_new_user.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #00F0FF;
                border: 1px dashed #00F0FF50;
                border-radius: 6px;
                margin: 10px 15px;
                padding: 8px;
                text-align: center;
            }
            QPushButton:hover {
                background-color: #00F0FF15;
                color: #ffffff;
            }
        """)
        self.btn_new_user.clicked.connect(self.create_new_account_wizard)
        sidebar_layout.addWidget(self.btn_new_user)
        
        sidebar_layout.addStretch()
        
        # Active User indicator card in sidebar footer
        self.user_card = QFrame()
        self.user_card.setObjectName("UserCard")
        self.user_card.setFixedHeight(65)
        uc_layout = QVBoxLayout(self.user_card)
        uc_layout.setContentsMargins(15, 10, 15, 10)
        
        self.lbl_card_title = QLabel("Active Profile:")
        self.lbl_card_title.setFont(QFont("Outfit", 8))
        self.lbl_card_title.setStyleSheet("color: #8c8c9a; border: none;")
        
        self.lbl_card_name = QLabel("Guest")
        self.lbl_card_name.setFont(QFont("Outfit", 11, QFont.Bold))
        self.lbl_card_name.setStyleSheet("color: #39FF14; border: none;")
        
        uc_layout.addWidget(self.lbl_card_title)
        uc_layout.addWidget(self.lbl_card_name)
        sidebar_layout.addWidget(self.user_card)
        
        main_layout.addWidget(sidebar)
        
        # 2. MAIN PAGES (Stacked Widget)
        self.pages = QStackedWidget()
        self.pages.setObjectName("MainContent")
        
        self.page_dashboard = DashboardWidget(self.db)
        self.page_workout = WorkoutScreen(self.db, self.settings, self.coach)
        self.page_profile = ProfileWidget(self.db)
        self.page_settings = SettingsWidget(self.settings)
        
        # Bind profile switches
        self.page_profile.profile_saved.connect(self.change_active_user)
        
        self.pages.addWidget(self.page_dashboard)
        self.pages.addWidget(self.page_workout)
        self.pages.addWidget(self.page_profile)
        self.pages.addWidget(self.page_settings)
        
        main_layout.addWidget(self.pages)
        
        # Apply Futuristic Stylesheet (QSS)
        self.apply_theme()
        
        # Default Page
        self.switch_page(0)

    def create_nav_button(self, text, index):
        btn = QPushButton(text)
        btn.setFont(QFont("Outfit", 10))
        btn.setFixedHeight(45)
        btn.setCheckable(True)
        btn.setAutoExclusive(True)
        btn.clicked.connect(lambda: self.switch_page(index))
        return btn

    def switch_page(self, index):
        # Stop camera streams if switching away from workout screen
        if self.pages.currentIndex() == 1 and index != 1:
            self.page_workout.stop_camera_if_running()
            
        self.pages.setCurrentIndex(index)
        
        # Set Active Style
        self.btn_dashboard.setChecked(index == 0)
        self.btn_workout.setChecked(index == 1)
        self.btn_profile.setChecked(index == 2)
        self.btn_settings.setChecked(index == 3)
        
        # Refresh Dashboard if selected
        if index == 0:
            self.page_dashboard.refresh_dashboard()

    def change_active_user(self, user_id):
        self.user_id = user_id
        user = self.db.get_user(user_id)
        if user:
            self.lbl_card_name.setText(user['name'])
            
            # Pass user settings downward
            self.page_dashboard.set_user(user_id)
            self.page_workout.set_user(user_id)
            self.page_profile.set_user(user_id)
            
            # Speak greeting
            self.coach.speak(f"Welcome back, {user['name']}. Let's get active!", category="motivation")

    def create_new_account_wizard(self):
        from ui import AccountCreationDialog
        from PyQt5.QtWidgets import QDialog
        dialog = AccountCreationDialog(self.db, self)
        if dialog.exec_() == QDialog.Accepted and dialog.user_id:
            self.change_active_user(dialog.user_id)
            self.page_profile.populate_user_list()
            self.page_profile.load_profile_details()

    def refresh_dashboard_page(self):
        self.page_dashboard.refresh_dashboard()

    def start_voice_control(self):
        def voice_callback(command):
            # Map spoken phrases to UI triggers
            print(f"Voice Command Received: {command}")
            if "start" in command:
                self.page_workout.btn_start.click()
            elif "stop" in command or "pause" in command:
                self.page_workout.stop_camera_if_running()
            elif "dashboard" in command:
                self.switch_page(0)
            elif "workout" in command:
                self.switch_page(1)
            elif "profile" in command:
                self.switch_page(2)
            elif "squat" in command:
                self.page_workout.combo_ex.setCurrentText("Squats")
            elif "curl" in command:
                self.page_workout.combo_ex.setCurrentText("Bicep Curls")
            elif "push" in command:
                self.page_workout.combo_ex.setCurrentText("Push-ups")
                
        self.coach.start_listening(voice_callback)

    def apply_theme(self):
        # QSS Stylesheet for premium futuristic dark theme
        theme_qss = """
            QMainWindow {
                background-color: #121216;
            }
            #CentralWidget {
                background-color: #121216;
            }
            #Sidebar {
                background-color: #0d0d10;
                border-right: 1px solid #282830;
            }
            QPushButton {
                background-color: transparent;
                color: #8c8c9a;
                border: none;
                border-left: 3px solid transparent;
                padding-left: 20px;
                text-align: left;
                font-weight: bold;
            }
            QPushButton:hover {
                color: #ffffff;
                background-color: #1e1e24;
            }
            QPushButton:checked {
                color: #00F0FF;
                background-color: #1e1e24;
                border-left: 3px solid #00F0FF;
            }
            #UserCard {
                background-color: #121216;
                border-top: 1px solid #282830;
                border-radius: 0px;
            }
            #MainContent {
                background-color: #121216;
            }
            QLabel {
                color: #ffffff;
            }
        """
        self.setStyleSheet(theme_qss)

    def closeEvent(self, event):
        # Ensure camera and background processes stop cleanly on window exit
        self.page_workout.stop_camera_if_running()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Modern font settings
    font = QFont("Outfit")
    if font.exactMatch():
        app.setFont(font)
    else:
        app.setFont(QFont("Segoe UI"))
        
    window = FitnessTrainerApp()
    window.show()
    sys.exit(app.exec_())
