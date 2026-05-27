import sys
import cv2
import time
import numpy as np
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QComboBox, QLineEdit, QFormLayout, 
                             QStackedWidget, QFrame, QCheckBox, QProgressBar, QDialog)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer, QPoint
from PyQt5.QtGui import QImage, QPixmap, QFont, QColor, QIcon, QPainter, QPen

from pose_detection import PoseDetector
from exercise_counter import ExerciseCounter
from posture_correction import PostureCorrector
from calorie_tracker import CalorieTracker

# Step-by-Step Neon Pose Guides for all 15 Exercises
EXERCISE_GUIDES = {
    "Bicep Curls": (
        "<b>Target:</b> Biceps, Forearms<br><br>"
        "• Stand tall, hold weights at sides, elbows locked to body.<br>"
        "• Curl weights up by bending elbows, keeping upper arms still.<br>"
        "• Squeeze biceps, then lower weights slowly."
    ),
    "Push-ups": (
        "<b>Target:</b> Chest, Shoulders, Triceps, Core<br><br>"
        "• High plank posture, feet together, hands under shoulders.<br>"
        "• Lower chest until elbows reach 90 degrees.<br>"
        "• Push straight up, keeping hips aligned with spine."
    ),
    "Squats": (
        "<b>Target:</b> Quads, Glutes, Hamstrings<br><br>"
        "• Feet shoulder-width apart, chest tall, shoulders relaxed.<br>"
        "• Send hips back and bend knees as if sitting down.<br>"
        "• Drive through heels to stand, keeping knees aligned."
    ),
    "Shoulder Press": (
        "<b>Target:</b> Deltoids, Triceps, Core<br><br>"
        "• Stand tall, hold weights at shoulder height, palms forward.<br>"
        "• Push weights straight up until arms lock overhead.<br>"
        "• Lower weights slowly back to shoulder height."
    ),
    "Pull-ups": (
        "<b>Target:</b> Lats, Back, Biceps<br><br>"
        "• Hang with straight arms, grip slightly wider than shoulders.<br>"
        "• Pull chest up to bar, leading with elbows.<br>"
        "• Lower body slowly to full extension."
    ),
    "Lunges": (
        "<b>Target:</b> Quadriceps, Hamstrings, Glutes<br><br>"
        "• Step forward, lower hips to bend front knee to 90 degrees.<br>"
        "• Back knee should hover just above floor.<br>"
        "• Push back up to standing, alternate sides."
    ),
    "Plank": (
        "<b>Target:</b> Abdominals, Obliques, Shoulders<br><br>"
        "• Place elbows under shoulders, body in a straight line.<br>"
        "• Squeeze abs, glutes, and thighs to stabilize.<br>"
        "• Keep neck relaxed, do not let hips sag or peak."
    ),
    "Jumping Jacks": (
        "<b>Target:</b> Full Body, Calves, Cardio<br><br>"
        "• Stand feet together, arms at sides.<br>"
        "• Jump feet wide apart while clapping hands overhead.<br>"
        "• Jump back to start, landing softly."
    ),
    "Sit-ups": (
        "<b>Target:</b> Core, Rectus Abdominis<br><br>"
        "• Lie flat on back, knees bent, feet anchored on floor.<br>"
        "• Contract abs to curl torso off ground toward knees.<br>"
        "• Roll spine slowly down to flat position."
    ),
    "Yoga Poses": (
        "<b>Target:</b> Balance, Flexors, Static Strength<br><br>"
        "• <b>Tree Pose:</b> Stand single-leg, place sole of other foot on inner thigh, hands up.<br>"
        "• <b>Warrior Pose:</b> Wide side stance, bend front knee, arms horizontal."
    ),
    "Tricep Dips": (
        "<b>Target:</b> Triceps, Front Shoulders<br><br>"
        "• Place palms on bench edge behind you, legs out.<br>"
        "• Bend elbows to 90 degrees, lowering hips close to bench.<br>"
        "• Push back up to straight arm extension."
    ),
    "Leg Raises": (
        "<b>Target:</b> Lower Abs, Hip Flexors<br><br>"
        "• Lie on back, palms under hips for support.<br>"
        "• Keep legs straight, lift to 90 degrees.<br>"
        "• Lower legs slowly, hovering above floor."
    ),
    "Burpees": (
        "<b>Target:</b> Full Body, Endurance, Cardio<br><br>"
        "• Squat and put hands down $\rightarrow$ Jump back into plank.<br>"
        "• Do a push-up $\rightarrow$ Jump feet back to hands.<br>"
        "• Jump vertically with hands clapping overhead."
    ),
    "Mountain Climbers": (
        "<b>Target:</b> Obliques, Abs, Cardio<br><br>"
        "• Pushup plank posture, core locked, hips flat.<br>"
        "• Alternately pull knees to chest in running motion.<br>"
        "• Keep feet hovering, do not elevate hips."
    ),
    "Russian Twists": (
        "<b>Target:</b> Obliques, Transverse Abs<br><br>"
        "• Sit with knees bent, lean torso back at ~45 degrees.<br>"
        "• Clasp hands, twist shoulders side-to-side.<br>"
        "• Lift feet off floor to increase core difficulty."
    )
}

class ExerciseGuideWidget(QWidget):
    """
    Custom painting widget displaying neon starting and action forms 
    side-by-side using high-performance vector line drawings.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.exercise_name = "Bicep Curls"
        self.setFixedSize(260, 160)
        
    def set_exercise(self, name):
        self.exercise_name = name
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # Draw background card
        painter.fillRect(self.rect(), QColor("#121216"))
        
        # Border
        pen_border = QPen(QColor("#2d2d35"), 1)
        painter.setPen(pen_border)
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 8, 8)
        
        # Stage headers
        painter.setPen(QColor("#8c8c9a"))
        painter.setFont(QFont("Outfit", 7, QFont.Bold))
        painter.drawText(20, 20, "START POSTURE")
        painter.drawText(150, 20, "TARGET POSTURE")
        
        # Draw stick figure templates
        self.draw_stick_figure(painter, cx=65, cy=95, color=QColor("#00F0FF"), stage="start")
        self.draw_stick_figure(painter, cx=185, cy=95, color=QColor("#FF007F"), stage="end")
        
    def draw_stick_figure(self, painter, cx, cy, color, stage):
        def get_pose_points(ex, stage):
            head = (0, -35)
            shoulder = (0, -22)
            hip = (0, 0)
            knee = (0, 22)
            ankle = (0, 44)
            elbow = (8, -15)
            wrist = (12, 0)
            knee_b, ankle_b = None, None
            
            ex_lower = ex.lower()
            if "curl" in ex_lower:
                if stage == "end":
                    wrist = (4, -26)
            elif "squat" in ex_lower:
                if stage == "end":
                    head = (-8, -20)
                    shoulder = (-6, -8)
                    hip = (-15, 8)
                    knee = (12, 15)
                    ankle = (0, 36)
                    elbow = (0, -8)
                    wrist = (12, -12)
            elif "push_up" in ex_lower or "plank" in ex_lower or "climber" in ex_lower:
                if stage == "start":
                    head = (-30, 8)
                    shoulder = (-22, 12)
                    elbow = (-22, 30)
                    wrist = (-22, 38)
                    hip = (0, 15)
                    knee = (18, 18)
                    ankle = (38, 22)
                else:
                    head = (-30, 20)
                    shoulder = (-22, 24)
                    elbow = (-15, 30)
                    wrist = (-22, 38)
                    hip = (0, 26)
                    knee = (18, 30)
                    ankle = (38, 34)
            elif "press" in ex_lower:
                if stage == "start":
                    elbow = (12, -15)
                    wrist = (12, -11)
                else:
                    elbow = (8, -26)
                    wrist = (8, -42)
            elif "pull_up" in ex_lower:
                if stage == "start":
                    head = (0, -18)
                    shoulder = (0, -10)
                    elbow = (8, 0)
                    wrist = (8, -18)
                else:
                    head = (0, -30)
                    shoulder = (0, -22)
                    elbow = (8, -15)
                    wrist = (8, -18)
            elif "lunge" in ex_lower:
                if stage == "end":
                    head = (0, -22)
                    shoulder = (0, -11)
                    hip = (0, 8)
                    knee = (11, 18)
                    ankle = (11, 38)
                    knee_b = (-11, 22)
                    ankle_b = (-18, 38)
            elif "jack" in ex_lower:
                if stage == "start":
                    knee = (4, 22)
                    ankle = (4, 44)
                    elbow = (8, -11)
                    wrist = (8, 4)
                else:
                    knee = (11, 22)
                    ankle = (18, 44)
                    elbow = (15, -34)
                    wrist = (18, -45)
            elif "sit_up" in ex_lower or "twist" in ex_lower:
                if stage == "start":
                    head = (30, 34)
                    shoulder = (18, 34)
                    elbow = (8, 26)
                    wrist = (11, 22)
                    hip = (0, 38)
                    knee = (-15, 22)
                    ankle = (-26, 38)
                else:
                    head = (8, 11)
                    shoulder = (6, 18)
                    elbow = (11, 18)
                    wrist = (15, 15)
                    hip = (0, 38)
                    knee = (-15, 22)
                    ankle = (-26, 38)
            elif "yoga" in ex_lower:
                if stage == "start":
                    elbow = (8, -15)
                    wrist = (11, 0)
                else:
                    elbow = (11, -34)
                    wrist = (0, -45)
                    knee = (-11, 26)
                    ankle = (0, 26)
            elif "dips" in ex_lower:
                if stage == "start":
                    head = (-8, -26)
                    shoulder = (-8, -15)
                    elbow = (-18, -11)
                    wrist = (-18, 8)
                    hip = (0, 0)
                    knee = (15, 11)
                    ankle = (15, 34)
                else:
                    head = (-8, -11)
                    shoulder = (-8, 0)
                    elbow = (-18, 8)
                    wrist = (-18, 18)
                    hip = (0, 15)
                    knee = (15, 22)
                    ankle = (15, 34)
            elif "raises" in ex_lower:
                if stage == "start":
                    head = (-30, 30)
                    shoulder = (-18, 30)
                    hip = (0, 34)
                    knee = (18, 34)
                    ankle = (38, 34)
                else:
                    head = (-30, 30)
                    shoulder = (-18, 30)
                    hip = (0, 34)
                    knee = (8, 11)
                    ankle = (15, -11)
            elif "burpee" in ex_lower:
                if stage == "start":
                    pass
                else:
                    head = (-30, 18)
                    shoulder = (-22, 22)
                    elbow = (-15, 30)
                    wrist = (-22, 38)
                    hip = (0, 26)
                    knee = (18, 30)
                    ankle = (38, 34)
            return head, shoulder, elbow, wrist, hip, knee, ankle, knee_b, ankle_b
            
        pts = get_pose_points(self.exercise_name, stage)
        hd, sh, el, wr, hp, kn, ak, kn_b, ak_b = pts
        
        hd_pt = QPoint(cx + hd[0], cy + hd[1])
        sh_pt = QPoint(cx + sh[0], cy + sh[1])
        el_pt = QPoint(cx + el[0], cy + el[1])
        wr_pt = QPoint(cx + wr[0], cy + wr[1])
        hp_pt = QPoint(cx + hp[0], cy + hp[1])
        kn_pt = QPoint(cx + kn[0], cy + kn[1])
        ak_pt = QPoint(cx + ak[0], cy + ak[1])
        
        pen = QPen(color, 2)
        painter.setPen(pen)
        
        painter.drawEllipse(hd_pt, 4, 4)
        painter.drawLine(sh_pt, hp_pt)
        painter.drawLine(sh_pt, el_pt)
        painter.drawLine(el_pt, wr_pt)
        painter.drawLine(hp_pt, kn_pt)
        painter.drawLine(kn_pt, ak_pt)
        
        if kn_b is not None:
            kn_b_pt = QPoint(cx + kn_b[0], cy + kn_b[1])
            ak_b_pt = QPoint(cx + ak_b[0], cy + ak_b[1])
            pen_b = QPen(QColor(color.red(), color.green(), color.blue(), 100), 2, Qt.DashLine)
            painter.setPen(pen_b)
            painter.drawLine(hp_pt, kn_b_pt)
            painter.drawLine(kn_b_pt, ak_b_pt)

class AccountCreationDialog(QDialog):
    """
    Premium modal window prompting for profile setup / registration.
    """
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.user_id = None
        self.setWindowTitle("Create Gym Account")
        self.setFixedSize(360, 440)
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e24;
            }
            QLabel {
                color: #ffffff;
            }
            QLineEdit, QComboBox {
                background-color: #121216;
                color: #ffffff;
                padding: 8px;
                border: 1px solid #2d2d35;
                border-radius: 6px;
            }
            QPushButton {
                padding: 10px;
                border-radius: 6px;
                font-weight: bold;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        
        title = QLabel("CREATE FITNESS ACCOUNT")
        title.setFont(QFont("Outfit", 13, QFont.Bold))
        title.setStyleSheet("color: #00F0FF; padding-bottom: 5px; letter-spacing: 1px;")
        layout.addWidget(title)
        
        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        
        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("Enter full name")
        self.input_weight = QLineEdit("70.0")
        self.input_height = QLineEdit("175")
        self.input_age = QLineEdit("25")
        
        self.combo_gender = QComboBox()
        self.combo_gender.addItems(["Male", "Female", "Other"])
        
        self.combo_level = QComboBox()
        self.combo_level.addItems(["Beginner", "Intermediate", "Advanced"])
        
        self.combo_goal = QComboBox()
        self.combo_goal.addItems(["Fat Loss", "Muscle Gain", "Cardio", "Yoga"])
        
        form_layout.addRow(QLabel("Full Name:"), self.input_name)
        form_layout.addRow(QLabel("Weight (kg):"), self.input_weight)
        form_layout.addRow(QLabel("Height (cm):"), self.input_height)
        form_layout.addRow(QLabel("Age (years):"), self.input_age)
        form_layout.addRow(QLabel("Gender:"), self.combo_gender)
        form_layout.addRow(QLabel("Fitness Level:"), self.combo_level)
        form_layout.addRow(QLabel("Workout Goal:"), self.combo_goal)
        
        layout.addLayout(form_layout)
        
        btn_layout = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setStyleSheet("background-color: #121216; color: #ffffff; border: 1px solid #2d2d35;")
        btn_cancel.clicked.connect(self.reject)
        
        btn_save = QPushButton("Create Account")
        btn_save.setStyleSheet("background-color: #39FF14; color: #121216; border: none;")
        btn_save.clicked.connect(self.save_account)
        
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)
        
    def save_account(self):
        name = self.input_name.text().strip()
        if not name:
            return
        try:
            w = float(self.input_weight.text())
            h = float(self.input_height.text())
            age = int(self.input_age.text())
        except ValueError:
            return
            
        gender = self.combo_gender.currentText()
        level = self.combo_level.currentText()
        goal = self.combo_goal.currentText()
        
        self.user_id = self.db.add_user(name, w, h, age, gender, level, goal)
        self.accept()

class CameraWorker(QThread):
    """
    Background worker thread to capture webcam feed, run pose estimation, 
    evaluate forms/reps, update calorie burn telemetry, and output frames.
    """
    frame_ready = pyqtSignal(np.ndarray)
    stats_ready = pyqtSignal(dict)
    voice_trigger = pyqtSignal(str, str, float)  # (text, category, min_interval)

    def __init__(self, settings, db, user_id):
        super().__init__()
        self.settings = settings
        self.db = db
        self.user_id = user_id
        
        self.running = False
        self.exercise_name = "Bicep Curls"
        self.camera_index = int(self.settings.get("camera_index"))
        
        # Load user specifications
        user = self.db.get_user(self.user_id)
        weight = user['weight'] if user else 70.0
        
        # Initialize modules
        self.detector = PoseDetector(
            model_complexity=int(self.settings.get("model_complexity")),
            smoothing_alpha=float(self.settings.get("smoothing_alpha"))
        )
        self.counter = ExerciseCounter()
        self.corrector = PostureCorrector()
        self.tracker = CalorieTracker(user_weight_kg=weight)
        
        self.reps_target = int(self.settings.get("target_reps_per_set"))
        self.counter.reps_per_set = self.reps_target
        
        self.tracker.start_workout(self.exercise_name)
        self.last_rep_count = 0
        self.last_set_count = 0
        self.last_update_time = time.time()
        self.session_accuracy = 0.0
        self.fatigue = 0.0
        self.warning_streak = 0
        self.last_injury_risk = False

    def run(self):
        self.running = True
        cap = cv2.VideoCapture(self.camera_index)
        
        # Optimize camera pipeline settings
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        while self.running:
            ret, frame = cap.read()
            if not ret:
                # If camera is missing/busy, generate a black frame with telemetry warning
                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                cv2.putText(frame, "Webcam feed offline or busy.", (80, 240), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2, cv2.LINE_AA)
                cv2.putText(frame, "Check camera settings or permissions.", (80, 280), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
                self.frame_ready.emit(frame)
                self.msleep(100)
                continue

            # Mirror frame for natural visual feedback
            frame = cv2.flip(frame, 1)

            # 1. Pose Landmark Estimation
            lms = self.detector.find_pose(frame, draw=False)
            
            # Posture rules
            warnings = []
            suggestions = []
            wrong_joints = []
            
            if lms:
                # 2. Angle Calculations
                angles = self.detector.get_angles(lms)
                
                # 3. Form Evaluation & Counting
                reps, stage, feedback, rom, _, accuracy = self.counter.evaluate(self.exercise_name, lms, angles)
                self.session_accuracy = accuracy
                
                # 4. Posture Warnings & Violations
                warnings, suggestions, wrong_joints = self.corrector.analyze_posture(lms, angles, self.exercise_name)
                
                # Draw skeleton (colored red for warnings, green for good)
                self.detector.draw_custom_hud_skeleton(frame, lms, wrong_joints)
                
                # Triggers speech cues for rep increases
                if reps > self.last_rep_count:
                    self.voice_trigger.emit(str(reps), "counting", 0.5)
                    self.last_rep_count = reps
                    
                # Triggers speech cues for set increases
                if self.counter.sets > self.last_set_count:
                    self.voice_trigger.emit(f"Set {self.counter.sets} done! Great job.", "motivation", 3.0)
                    self.last_set_count = self.counter.sets
                
                # Triggers voice correction alerts
                if warnings:
                    self.voice_trigger.emit(suggestions[0], "posture", 4.0)
                    self.warning_streak += 1
                else:
                    self.warning_streak = max(0, self.warning_streak - 2)
                    
                injury_risk = self.warning_streak > 75  # ~1.5 - 2 seconds bad form
                if injury_risk and not self.last_injury_risk:
                    self.voice_trigger.emit("Warning: High injury risk! Correct your form immediately.", "posture", 1.0)
                    self.last_injury_risk = True
                elif not injury_risk:
                    self.last_injury_risk = False
                    
                # Fatigue accumulation math
                warnings_penalty = 0.5 if warnings else 0.0
                reps_penalty = 1.0 if reps > self.last_rep_count else 0.0
                self.fatigue = min(100.0, self.fatigue + (0.01 + warnings_penalty + reps_penalty))
            else:
                feedback = "No body detected. Stand back."
                rom = 0.0
                injury_risk = False

            # 5. Calorie & Heart Rate updates
            # Determine workout active phase
            is_active = (self.counter.stage == "up" or self.counter.stage == "holding")
            elapsed, cals, hr = self.tracker.update(speed_reps_per_min=0, active=is_active)
            intensity = self.tracker.intensity_level

            # Output stats summary
            stats = {
                "exercise": self.exercise_name,
                "reps": self.counter.reps,
                "sets": self.counter.sets,
                "stage": self.counter.stage,
                "rom": rom,
                "feedback": feedback,
                "warnings": warnings,
                "suggestions": suggestions,
                "duration": int(elapsed),
                "calories": round(cals, 2),
                "heart_rate": hr,
                "intensity": intensity,
                "accuracy": self.session_accuracy,
                "fatigue": self.fatigue,
                "injury_risk": injury_risk
            }
            self.stats_ready.emit(stats)

            # Draw HUD details inside OpenCV frame
            # FPS Overlay
            fps_text = f"FPS: {int(self.detector.fps)}"
            cv2.putText(frame, fps_text, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 240, 0), 1, cv2.LINE_AA)
            
            # Emit processed image
            self.frame_ready.emit(frame)
            self.msleep(20)  # ~50 FPS caps

        cap.release()

    def stop(self):
        self.running = False
        self.wait()
        
        # Log workout to DB on stop
        if self.counter.reps > 0 or self.tracker.elapsed_time > 5:
            self.db.log_workout(
                user_id=self.user_id,
                exercise_name=self.exercise_name,
                reps=self.counter.reps,
                sets=self.counter.sets,
                duration=int(self.tracker.elapsed_time),
                calories=self.tracker.calories_burned,
                accuracy_score=self.session_accuracy,
                intensity=self.tracker.intensity_level
            )

    def change_exercise(self, new_ex):
        self.exercise_name = new_ex
        self.counter.reset()
        self.tracker.change_exercise(new_ex)
        self.last_rep_count = 0
        self.last_set_count = 0


class WorkoutScreen(QWidget):
    def __init__(self, db_manager, settings, ai_coach, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.settings = settings
        self.coach = ai_coach
        self.user_id = None
        self.camera_worker = None
        
        self.init_ui()

    def set_user(self, user_id):
        self.user_id = user_id

    def init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(15)
        
        # LEFT: Camera Stream & Exercise Demo Guide Side-by-Side!
        left_layout = QVBoxLayout()
        
        # Horizontal stack for Camera (left) and Demo Guide Panel (right)
        cam_demo_layout = QHBoxLayout()
        cam_demo_layout.setSpacing(12)
        
        self.lbl_camera = QLabel()
        self.lbl_camera.setFixedSize(640, 480)
        self.lbl_camera.setStyleSheet("background-color: #121216; border-radius: 12px; border: 2px solid #2d2d35;")
        self.lbl_camera.setAlignment(Qt.AlignCenter)
        cam_demo_layout.addWidget(self.lbl_camera)
        
        # DEMO GUIDE PANEL (visible next to camera viewport to guide user)
        self.guide_panel = QFrame()
        self.guide_panel.setFixedWidth(280)
        self.guide_panel.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        gp_layout = QVBoxLayout(self.guide_panel)
        gp_layout.setContentsMargins(12, 12, 12, 12)
        gp_layout.setSpacing(10)
        
        lbl_guide_title = QLabel("HOW-TO-DO DEMO")
        lbl_guide_title.setFont(QFont("Outfit", 10, QFont.Bold))
        lbl_guide_title.setStyleSheet("color: #00F0FF; border: none; letter-spacing: 1px;")
        gp_layout.addWidget(lbl_guide_title)
        
        # Neon Guide Canvas
        self.guide_canvas = ExerciseGuideWidget()
        gp_layout.addWidget(self.guide_canvas)
        
        # Step label instructions
        self.lbl_guide_instructions = QLabel()
        self.lbl_guide_instructions.setWordWrap(True)
        self.lbl_guide_instructions.setFont(QFont("Outfit", 9))
        self.lbl_guide_instructions.setStyleSheet("color: #e0e0e6; border: none; line-height: 140%;")
        self.lbl_guide_instructions.setText(EXERCISE_GUIDES.get("Bicep Curls", ""))
        gp_layout.addWidget(self.lbl_guide_instructions)
        gp_layout.addStretch()
        
        cam_demo_layout.addWidget(self.guide_panel)
        left_layout.addLayout(cam_demo_layout)
        
        # Controls Card
        ctrl_card = QFrame()
        ctrl_card.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        ctrl_layout = QHBoxLayout(ctrl_card)
        
        lbl_ex = QLabel("Select Workout:")
        lbl_ex.setFont(QFont("Outfit", 10))
        lbl_ex.setStyleSheet("color: #ffffff; border: none;")
        
        self.combo_ex = QComboBox()
        self.combo_ex.addItems([
            "Bicep Curls", "Push-ups", "Squats", "Shoulder Press", 
            "Pull-ups", "Lunges", "Plank", "Jumping Jacks", "Sit-ups", "Yoga Poses",
            "Tricep Dips", "Leg Raises", "Burpees", "Mountain Climbers", "Russian Twists"
        ])
        self.combo_ex.setStyleSheet("""
            QComboBox {
                background-color: #121216;
                color: #ffffff;
                padding: 6px;
                border: 1px solid #2d2d35;
                border-radius: 6px;
            }
        """)
        self.combo_ex.currentTextChanged.connect(self.on_exercise_changed)
        
        self.btn_start = QPushButton("Start Workout")
        self.btn_start.setFont(QFont("Outfit", 10, QFont.Bold))
        self.btn_start.setStyleSheet("background-color: #39FF14; color: #121216; padding: 8px 15px; border-radius: 6px; font-weight: bold;")
        self.btn_start.clicked.connect(self.toggle_workout)
        
        ctrl_layout.addWidget(lbl_ex)
        ctrl_layout.addWidget(self.combo_ex)
        ctrl_layout.addWidget(self.btn_start)
        left_layout.addWidget(ctrl_card)
        
        layout.addLayout(left_layout)
        
        # RIGHT: Real-time Telemetry Panel
        right_panel = QFrame()
        right_panel.setFixedWidth(300)
        right_panel.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35;")
        rp_layout = QVBoxLayout(right_panel)
        rp_layout.setContentsMargins(15, 15, 15, 15)
        rp_layout.setSpacing(12)
        
        title = QLabel("LIVE STATISTICS")
        title.setFont(QFont("Outfit", 12, QFont.Bold))
        title.setStyleSheet("color: #00F0FF; border: none;")
        rp_layout.addWidget(title)
        
        # Reps and Sets HUD
        self.card_reps = self.create_telemetry_box("REPETITIONS", "0", "#39FF14")
        self.card_sets = self.create_telemetry_box("SETS COMPLETED", "0", "#00F0FF")
        rp_layout.addWidget(self.card_reps)
        rp_layout.addWidget(self.card_sets)
        
        # Range of Motion progress bar
        rom_lbl = QLabel("Range of Motion")
        rom_lbl.setFont(QFont("Outfit", 9))
        rom_lbl.setStyleSheet("color: #8c8c9a; border: none;")
        self.bar_rom = QProgressBar()
        self.bar_rom.setRange(0, 100)
        self.bar_rom.setValue(0)
        self.bar_rom.setTextVisible(True)
        self.bar_rom.setStyleSheet("""
            QProgressBar {
                background-color: #121216;
                color: #ffffff;
                border: 1px solid #2d2d35;
                border-radius: 8px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F0FF, stop:1 #39FF14);
                border-radius: 8px;
            }
        """)
        rp_layout.addWidget(rom_lbl)
        rp_layout.addWidget(self.bar_rom)
        
        # Calories, Duration, HR, Accuracy
        self.lbl_calories = QLabel("Calories: 0.0 kcal")
        self.lbl_duration = QLabel("Duration: 0s")
        self.lbl_hr = QLabel("Heart Rate: 70 bpm")
        self.lbl_accuracy = QLabel("Accuracy Form: 100%")
        
        # New: Fatigue Progress Bar
        fatigue_lbl = QLabel("Muscle Fatigue Index")
        fatigue_lbl.setFont(QFont("Outfit", 9))
        fatigue_lbl.setStyleSheet("color: #8c8c9a; border: none;")
        
        self.bar_fatigue = QProgressBar()
        self.bar_fatigue.setRange(0, 100)
        self.bar_fatigue.setValue(0)
        self.bar_fatigue.setStyleSheet("""
            QProgressBar {
                background-color: #121216;
                color: #ffffff;
                border: 1px solid #2d2d35;
                border-radius: 8px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #FFD700, stop:1 #FF007F);
                border-radius: 8px;
            }
        """)
        
        # New: Injury Risk Flashing alert
        self.lbl_injury_alert = QLabel("FORM STATUS: COMPLIANT")
        self.lbl_injury_alert.setFont(QFont("Outfit", 10, QFont.Bold))
        self.lbl_injury_alert.setStyleSheet("color: #39FF14; background-color: #121216; padding: 5px; border-radius: 6px; border: 1px solid #39FF1430; qproperty-alignment: AlignCenter;")
        
        # New: AI Recommendations Label
        self.lbl_recommendation = QLabel("AI Recommendation: Curls next")
        self.lbl_recommendation.setFont(QFont("Outfit", 8, QFont.Bold))
        self.lbl_recommendation.setStyleSheet("color: #00F0FF; border: none;")
        
        for lbl in [self.lbl_calories, self.lbl_duration, self.lbl_hr, self.lbl_accuracy]:
            lbl.setFont(QFont("Outfit", 10))
            lbl.setStyleSheet("color: #ffffff; border: none;")
            rp_layout.addWidget(lbl)
            
        rp_layout.addWidget(fatigue_lbl)
        rp_layout.addWidget(self.bar_fatigue)
        rp_layout.addWidget(self.lbl_injury_alert)
        rp_layout.addWidget(self.lbl_recommendation)
            
        # Posture Coach Warning Box
        coach_frame = QFrame()
        coach_frame.setStyleSheet("background-color: #121216; border-radius: 8px; border: 1px solid #FF007F30;")
        coach_layout = QVBoxLayout(coach_frame)
        self.lbl_feedback = QLabel("Coach AI: Get ready!")
        self.lbl_feedback.setWordWrap(True)
        self.lbl_feedback.setFont(QFont("Outfit", 9, QFont.Bold))
        self.lbl_feedback.setStyleSheet("color: #FF007F; border: none;")
        coach_layout.addWidget(self.lbl_feedback)
        
        rp_layout.addWidget(coach_frame)
        layout.addWidget(right_panel)

    def create_telemetry_box(self, title, val, color):
        box = QFrame()
        box.setFixedHeight(75)
        box.setStyleSheet(f"background-color: #121216; border-radius: 8px; border: 1px solid #2d2d35;")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(10, 8, 10, 8)
        bl.setSpacing(2)
        
        lbl_t = QLabel(title)
        lbl_t.setFont(QFont("Outfit", 8))
        lbl_t.setStyleSheet("color: #8c8c9a; border: none;")
        
        lbl_v = QLabel(val)
        lbl_v.setFont(QFont("Outfit", 16, QFont.Bold))
        lbl_v.setStyleSheet(f"color: {color}; border: none;")
        
        bl.addWidget(lbl_t)
        bl.addWidget(lbl_v)
        box.val_lbl = lbl_v
        return box

    def toggle_workout(self):
        if self.camera_worker and self.camera_worker.isRunning():
            # Stop workout
            self.btn_start.setText("Start Workout")
            self.btn_start.setStyleSheet("background-color: #39FF14; color: #121216; padding: 8px 15px; border-radius: 6px; font-weight: bold;")
            self.combo_ex.setEnabled(True)
            self.camera_worker.stop()
            self.lbl_camera.clear()
            self.lbl_camera.setText("Camera stream offline.")
            
            # Speak termination
            self.coach.speak("Workout completed and saved to database.", category="motivation", min_interval=0.1)
            
            # Trigger page refresh in Parent window (to update stats dashboard)
            parent_window = self.window()
            if hasattr(parent_window, "refresh_dashboard_page"):
                parent_window.refresh_dashboard_page()
        else:
            # Start workout
            self.btn_start.setText("Stop / Log Workout")
            self.btn_start.setStyleSheet("background-color: #FF007F; color: #ffffff; padding: 8px 15px; border-radius: 6px; font-weight: bold;")
            self.combo_ex.setEnabled(False)
            
            self.camera_worker = CameraWorker(self.settings, self.db, self.user_id)
            self.camera_worker.change_exercise(self.combo_ex.currentText())
            self.camera_worker.frame_ready.connect(self.on_frame_ready)
            self.camera_worker.stats_ready.connect(self.on_stats_ready)
            self.camera_worker.voice_trigger.connect(self.on_voice_trigger)
            self.camera_worker.start()
            
            self.coach.speak(f"Starting {self.combo_ex.currentText()}. Please stand in full camera view.", category="motivation", min_interval=0.1)

    def on_frame_ready(self, frame):
        # Convert OpenCV image (BGR) to QImage
        h, w, c = frame.shape
        bytes_per_line = c * w
        q_img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_BGR888)
        self.lbl_camera.setPixmap(QPixmap.fromImage(q_img))

    def on_stats_ready(self, stats):
        self.card_reps.val_lbl.setText(str(stats['reps']))
        self.card_sets.val_lbl.setText(str(stats['sets']))
        
        self.bar_rom.setValue(int(stats['rom'] * 100))
        self.bar_fatigue.setValue(int(stats['fatigue']))
        
        self.lbl_calories.setText(f"Calories: {stats['calories']:.1f} kcal")
        self.lbl_duration.setText(f"Duration: {stats['duration'] // 60}m {stats['duration'] % 60}s")
        self.lbl_hr.setText(f"Heart Rate: {stats['heart_rate']} bpm")
        
        # Update Form Badge
        acc = stats['accuracy']
        if acc >= 90:
            self.lbl_accuracy.setText(f"Form Accuracy: {acc:.1f}% (ELITE)")
            self.lbl_accuracy.setStyleSheet("color: #39FF14; border: none;")
        elif acc >= 75:
            self.lbl_accuracy.setText(f"Form Accuracy: {acc:.1f}% (GOOD)")
            self.lbl_accuracy.setStyleSheet("color: #00F0FF; border: none;")
        elif acc >= 60:
            self.lbl_accuracy.setText(f"Form Accuracy: {acc:.1f}% (MODERATE)")
            self.lbl_accuracy.setStyleSheet("color: #FFD700; border: none;")
        else:
            self.lbl_accuracy.setText(f"Form Accuracy: {acc:.1f}% (CRITICAL)")
            self.lbl_accuracy.setStyleSheet("color: #FF007F; border: none;")
            
        # Update Injury Risk status indicator
        if stats['injury_risk']:
            self.lbl_injury_alert.setText("⚠️ HIGH INJURY RISK!")
            self.lbl_injury_alert.setStyleSheet("color: #ffffff; background-color: #FF007F; padding: 5px; border-radius: 6px; border: 1px solid #FF007F; qproperty-alignment: AlignCenter; font-weight: bold;")
        elif stats['warnings']:
            self.lbl_injury_alert.setText("⚠️ INCONSISTENT FORM")
            self.lbl_injury_alert.setStyleSheet("color: #FFD700; background-color: #121216; padding: 5px; border-radius: 6px; border: 1px solid #FFD70030; qproperty-alignment: AlignCenter;")
        else:
            self.lbl_injury_alert.setText("✓ FORM COMPLIANT")
            self.lbl_injury_alert.setStyleSheet("color: #39FF14; background-color: #121216; padding: 5px; border-radius: 6px; border: 1px solid #39FF1430; qproperty-alignment: AlignCenter;")
            
        # Update Dynamic Recommendation
        recommendations = {
            "Bicep Curls": "Shoulder Press (shoulders)",
            "Push-ups": "Plank (core stability)",
            "Squats": "Lunges (quad symmetry)",
            "Shoulder Press": "Pull-ups (back activation)",
            "Pull-ups": "Bicep Curls (arms balance)",
            "Lunges": "Squats (lower body strength)",
            "Plank": "Sit-ups (abs balance)",
            "Jumping Jacks": "Yoga Poses (heart cool down)",
            "Sit-ups": "Plank (abdominal posture)",
            "Yoga Poses": "Leg Raises (lower abs)",
            "Tricep Dips": "Push-ups (chest strength)",
            "Leg Raises": "Russian Twists (obliques)",
            "Burpees": "Yoga Poses (total cool down)",
            "Mountain Climbers": "Plank (hold structural endurance)",
            "Russian Twists": "Leg Raises (core synergy)"
        }
        rec = recommendations.get(stats['exercise'], "Squats")
        self.lbl_recommendation.setText(f"AI Suggests Next: {rec}")

        # Warning boxes
        if stats['warnings']:
            self.lbl_feedback.setText(f"Coach AI: {stats['warnings'][0]}.\n{stats['suggestions'][0]}")
            self.lbl_feedback.setStyleSheet("color: #FF007F; border: none;")
        else:
            self.lbl_feedback.setText(f"Coach AI: {stats['feedback']}")
            self.lbl_feedback.setStyleSheet("color: #39FF14; border: none;")

    def on_voice_trigger(self, text, category, interval):
        self.coach.speak(text, category=category, min_interval=interval)

    def on_exercise_changed(self, val):
        self.guide_canvas.set_exercise(val)
        self.lbl_guide_instructions.setText(EXERCISE_GUIDES.get(val, ""))
        if self.camera_worker and self.camera_worker.isRunning():
            self.camera_worker.change_exercise(val)

    def stop_camera_if_running(self):
        if self.camera_worker and self.camera_worker.isRunning():
            self.camera_worker.stop()
            self.btn_start.setText("Start Workout")
            self.btn_start.setStyleSheet("background-color: #39FF14; color: #121216; padding: 8px 15px; border-radius: 6px; font-weight: bold;")
            self.combo_ex.setEnabled(True)
            self.lbl_camera.clear()
            self.lbl_camera.setText("Camera stream offline.")


class ProfileWidget(QWidget):
    profile_saved = pyqtSignal(int)

    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.user_id = None
        self.init_ui()

    def set_user(self, user_id):
        self.user_id = user_id
        self.load_profile_details()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        title = QLabel("User Profile Information")
        title.setFont(QFont("Outfit", 18, QFont.Bold))
        title.setStyleSheet("color: #00F0FF; padding-bottom: 10px;")
        layout.addWidget(title)
        
        form_frame = QFrame()
        form_frame.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35; padding: 15px;")
        form_layout = QFormLayout(form_frame)
        form_layout.setSpacing(15)
        
        # User picker combo
        self.combo_user_select = QComboBox()
        self.combo_user_select.setStyleSheet("background-color: #121216; color: #ffffff; padding: 6px;")
        self.combo_user_select.currentIndexChanged.connect(self.on_user_selection_changed)
        form_layout.addRow(QLabel("Switch Profile:"), self.combo_user_select)

        self.input_name = QLineEdit()
        self.input_weight = QLineEdit()
        self.input_height = QLineEdit()
        self.input_age = QLineEdit()
        
        self.combo_gender = QComboBox()
        self.combo_gender.addItems(["Male", "Female", "Other"])
        
        self.combo_level = QComboBox()
        self.combo_level.addItems(["Beginner", "Intermediate", "Advanced"])
        
        self.combo_goal = QComboBox()
        self.combo_goal.addItems(["Fat Loss", "Muscle Gain", "Cardio", "Yoga"])
        
        # Styling form controls
        for widget in [self.input_name, self.input_weight, self.input_height, self.input_age, 
                       self.combo_gender, self.combo_level, self.combo_goal]:
            widget.setStyleSheet("""
                QLineEdit, QComboBox {
                    background-color: #121216;
                    color: #ffffff;
                    padding: 8px;
                    border: 1px solid #2d2d35;
                    border-radius: 6px;
                }
            """)
            
        form_layout.addRow(QLabel("Full Name:"), self.input_name)
        form_layout.addRow(QLabel("Weight (kg):"), self.input_weight)
        form_layout.addRow(QLabel("Height (cm):"), self.input_height)
        form_layout.addRow(QLabel("Age (years):"), self.input_age)
        form_layout.addRow(QLabel("Gender:"), self.combo_gender)
        form_layout.addRow(QLabel("Fitness Level:"), self.combo_level)
        form_layout.addRow(QLabel("Workout Goal:"), self.combo_goal)
        
        layout.addWidget(form_frame)
        
        # Save Buttons
        btn_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save / Create Profile")
        self.btn_save.setFont(QFont("Outfit", 11, QFont.Bold))
        self.btn_save.setStyleSheet("background-color: #00F0FF; color: #121216; padding: 10px 20px; border-radius: 6px; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_profile)
        
        self.btn_new = QPushButton("New Profile")
        self.btn_new.setFont(QFont("Outfit", 11, QFont.Bold))
        self.btn_new.setStyleSheet("background-color: #121216; color: #ffffff; border: 1px solid #2d2d35; padding: 10px 20px; border-radius: 6px;")
        self.btn_new.clicked.connect(self.clear_for_new)
        
        btn_layout.addWidget(self.btn_new)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)
        
        layout.addStretch()
        self.populate_user_list()

    def populate_user_list(self):
        self.combo_user_select.blockSignals(True)
        self.combo_user_select.clear()
        users = self.db.get_all_users()
        for u_id, name in users:
            self.combo_user_select.addItem(name, u_id)
        self.combo_user_select.blockSignals(False)

    def on_user_selection_changed(self):
        u_id = self.combo_user_select.currentData()
        if u_id:
            self.profile_saved.emit(u_id)

    def load_profile_details(self):
        if not self.user_id:
            return
        user = self.db.get_user(self.user_id)
        if user:
            self.input_name.setText(user['name'])
            self.input_weight.setText(str(user['weight']))
            self.input_height.setText(str(user['height']))
            self.input_age.setText(str(user['age']))
            
            idx = self.combo_gender.findText(user['gender'])
            if idx >= 0: self.combo_gender.setCurrentIndex(idx)
            
            idx = self.combo_level.findText(user['level'])
            if idx >= 0: self.combo_level.setCurrentIndex(idx)
            
            idx = self.combo_goal.findText(user['goal'])
            if idx >= 0: self.combo_goal.setCurrentIndex(idx)
            
            # Select matching index in selection combo
            idx = self.combo_user_select.findData(self.user_id)
            if idx >= 0:
                self.combo_user_select.blockSignals(True)
                self.combo_user_select.setCurrentIndex(idx)
                self.combo_user_select.blockSignals(False)

    def clear_for_new(self):
        self.user_id = None
        self.input_name.clear()
        self.input_weight.setText("70.0")
        self.input_height.setText("175")
        self.input_age.setText("25")
        self.combo_gender.setCurrentIndex(0)
        self.combo_level.setCurrentIndex(0)
        self.combo_goal.setCurrentIndex(0)

    def save_profile(self):
        from PyQt5.QtWidgets import QMessageBox
        
        name = self.input_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Validation Error", "Full Name cannot be empty.")
            return
            
        try:
            w = float(self.input_weight.text())
            h = float(self.input_height.text())
            age = int(self.input_age.text())
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Please ensure Weight, Height, and Age are correct numerical values.")
            return
            
        gender = self.combo_gender.currentText()
        level = self.combo_level.currentText()
        goal = self.combo_goal.currentText()
        
        if self.user_id:
            # Update existing
            success = self.db.update_user(self.user_id, name, w, h, age, gender, level, goal)
            if not success:
                QMessageBox.warning(self, "Database Error", f"A profile with the name '{name}' already exists. Please choose a unique name.")
                return
            u_id = self.user_id
            QMessageBox.information(self, "Success", "Profile updated successfully!")
        else:
            # Create new
            u_id = self.db.add_user(name, w, h, age, gender, level, goal)
            self.user_id = u_id
            QMessageBox.information(self, "Success", "New profile created successfully!")
            
        self.populate_user_list()
        self.profile_saved.emit(u_id)


class SettingsWidget(QWidget):
    def __init__(self, settings_manager, parent=None):
        super().__init__(parent)
        self.settings = settings_manager
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        
        title = QLabel("System Settings Configuration")
        title.setFont(QFont("Outfit", 18, QFont.Bold))
        title.setStyleSheet("color: #00F0FF; padding-bottom: 10px;")
        layout.addWidget(title)
        
        form_frame = QFrame()
        form_frame.setStyleSheet("background-color: #1e1e24; border-radius: 12px; border: 1px solid #2d2d35; padding: 15px;")
        form_layout = QFormLayout(form_frame)
        form_layout.setSpacing(15)
        
        self.combo_camera = QComboBox()
        self.combo_camera.addItems(["Camera Index 0", "Camera Index 1", "Camera Index 2"])
        self.combo_camera.setCurrentIndex(self.settings.get("camera_index"))
        
        self.combo_complexity = QComboBox()
        self.combo_complexity.addItems(["0 (Low Spec GPU/CPU)", "1 (Balanced)", "2 (High Accuracy)"])
        self.combo_complexity.setCurrentIndex(self.settings.get("model_complexity"))
        
        self.input_reps = QLineEdit(str(self.settings.get("target_reps_per_set")))
        
        self.chk_voice = QCheckBox("Enable AI Coach voice guidance")
        self.chk_voice.setChecked(self.settings.get("voice_feedback"))
        
        self.chk_voice_commands = QCheckBox("Enable Voice Command listener (Microphone)")
        self.chk_voice_commands.setChecked(self.settings.get("voice_commands"))
        
        for w in [self.combo_camera, self.combo_complexity, self.input_reps, self.chk_voice, self.chk_voice_commands]:
            w.setStyleSheet("""
                QLineEdit, QComboBox, QCheckBox {
                    background-color: #121216;
                    color: #ffffff;
                    padding: 8px;
                    border: 1px solid #2d2d35;
                    border-radius: 6px;
                }
            """)
            
        form_layout.addRow(QLabel("Camera Device:"), self.combo_camera)
        form_layout.addRow(QLabel("Pose Model Complexity:"), self.combo_complexity)
        form_layout.addRow(QLabel("Reps Target per Set:"), self.input_reps)
        form_layout.addRow(QLabel("Audio Settings:"), self.chk_voice)
        form_layout.addRow(QLabel("Voice Control:"), self.chk_voice_commands)
        
        layout.addWidget(form_frame)
        
        # Save Button
        self.btn_save = QPushButton("Save Settings")
        self.btn_save.setFont(QFont("Outfit", 11, QFont.Bold))
        self.btn_save.setStyleSheet("background-color: #39FF14; color: #121216; padding: 10px 20px; border-radius: 6px; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_settings)
        layout.addWidget(self.btn_save)
        
        layout.addStretch()

    def save_settings(self):
        self.settings.set("camera_index", self.combo_camera.currentIndex())
        self.settings.set("model_complexity", self.combo_complexity.currentIndex())
        self.settings.set("voice_feedback", self.chk_voice.isChecked())
        self.settings.set("voice_commands", self.chk_voice_commands.isChecked())
        try:
            self.settings.set("target_reps_per_set", int(self.input_reps.text()))
        except ValueError:
            pass
        self.settings.save_settings()
