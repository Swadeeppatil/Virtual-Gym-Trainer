# 🏋️‍♂️ AURA FIT AI - Virtual Gym Trainer

A professional-grade, AI-powered desktop virtual gym coach utilizing real-time computer vision, pose estimation, and a multi-threaded PyQt5 dashboard. **AURA FIT AI** detects full-body movement, automatically counts repetitions across 15 exercises, corrections posture faults, estimates energy expenditure, tracks daily target goals, and generates downloadable workout reports.

---

## ✨ Features

* **🎥 Real-Time Skeleton Tracking**: Tracks 33 body landmarks at 60 FPS utilizing MediaPipe Pose. Smooths skeletal jitter using an Exponential Moving Average (EMA) filter.
* **📏 Form Correction & ROM Estimation**: Computes 2D joint angles dynamically. Evaluates Range of Motion (ROM) percentiles and warns the athlete about posture faults.
* **🎙️ Voice Assistant Coaching**: Asynchronous, non-blocking text-to-speech assistant providing live guidance, rep counts, and verbal posture corrections. Supports voice command listening.
* **🎯 Daily Goals Progress Tracker**: Sleek dashboard widget tracking daily calorie, duration, and rep goals with animated neon progress bars and an interactive goals wizard.
* **📈 Automated Reports Export**: Automatic report creation inside the project's root `reports/` folder:
  * **Export PDF**: Generates a high-contrast training summary report containing athlete biometrics, total workout summaries, and detailed history tables. Automatically opens on save.
  * **Export CSV**: Logs full session telemetry (reps, sets, durations, calories, form scores) to a spreadsheet format.
* **🧠 Complementary Exercise Recommender**: Auto-suggests the next exercise in your rotation (e.g. following Squats with Lunges) to promote muscular symmetry.
* **🚨 Injury Risk Detector**: Monitors persistent posture violations and displays a flashing red alert: `⚠️ HIGH INJURY RISK!` accompanied by emergency voice commands.

---

## 🛠️ Installation & Setup

### 1. Prerequisites
Make sure you have Python 3.8 or higher installed.

### 2. Install Dependencies
Navigate to the project root directory and run:
```bash
pip install -r requirements.txt
```

### 3. Launch the Application
Start the trainer dashboard by running:
```bash
python main.py
```

---

## 📂 Project Architecture

```mermaid
graph TD
    A[main.py Launcher] --> B[PyQt5 GUI - main.py]
    B --> C[Dashboard Tab - dashboard.py]
    B --> D[Workout Tab - ui.py]
    B --> E[Profile Tab - ui.py]
    B --> F[Settings Tab - ui.py]
    
    D --> G[CameraWorker QThread]
    G --> H[OpenCV Video Capture]
    G --> I[PoseDetector - pose_detection.py]
    G --> J[ExerciseCounter - exercise_counter.py]
    G --> K[PostureCorrector - posture_correction.py]
    G --> L[CalorieTracker - calorie_tracker.py]
    
    G -->|Thread Signal| B
    
    B --> M[AICoach Voice Queue - ai_coach.py]
    M --> N[pyttsx3 Offline TTS Engine]
    O[SQLite DB - database_manager.py] <--> B
    O <--> G
```

### Decoupling Optimization
* **PyQt5 Threading**: Frame capturing and pose estimation runs in a dedicated `CameraWorker(QThread)`. This ensures that your graphical interface remains fully interactive and responsive at all times.
* **Voice Engine Threading**: The text-to-speech engine speaks via an isolated thread queue to prevent audio playback from blocking camera frame rendering.

---

## 📊 Database Schemas (SQLite)

The system manages accounts and histories via an SQLite file located in `ai_fitness_trainer/database/fitness_tracker.db`.

### 1. Users Profile
* Stores biometric parameters (Height, Weight, Age, Level, Training Goals) used by the metabolic equations.

### 2. Workouts History
* Logs all completed training blocks containing repetitions, active time, exact calories burned, intensity, and average form accuracy.

### 3. Daily Goals
* Logs target progress values configured inside the dashboard goals setting dialog.

---

## 📐 Supported Exercises & Rules

Joint angles are computed in 2D space using the cosine rule:
$$\theta = \arccos\left(\frac{\vec{ba} \cdot \vec{bc}}{\|\vec{ba}\| \|\vec{bc}\|}\right) \times \frac{180}{\pi}$$

The virtual coach evaluates **15 exercises** including:

1. **Bicep Curls** (Tracks elbow flare and body swinging)
2. **Squats** (Tracks forward lean and knee caving)
3. **Push-ups** (Tracks hip piking/sagging)
4. **Shoulder Press** (Tracks uneven extensions)
5. **Planks** (Timed hold tracking hip sag)
6. **Yoga (Tree Pose)** (Tracks stability and hand elevation)
7. **Tricep Dips** (Tracks elbow flare angle)
8. **Leg Raises** (Tracks straight knee compliance)
9. **Burpees** (Sequential transition tracking: Stand ➔ Squat ➔ Plank ➔ Jump)
10. **Mountain Climbers** (Alternating leg flexion)
11. **Russian Twists** (Tracks torso rotation angle)
12. **Lunges** (Tracks front and back knee angle thresholds)
13. **Jumping Jacks** (Tracks arm and leg abduction/adduction)
14. **Sit-ups** (Tracks torso raise thresholds relative to hips)
15. **High Knees** (Tracks knee-to-hip height compliance)

---

## 🎙️ Voice Assistant Commands

Enable **Voice Control** in Settings to control AURA FIT AI hands-free during a workout:
* **"Start"** / **"Go"** — Starts active webcam capture.
* **"Stop"** / **"Pause"** — Pauses webcam capture and logs stats to the database.
* **"Dashboard"** — Navigates to progress graphs.
* **"Workout"** — Navigates to the webcam view.
* **"Profile"** — Navigates to user profile details.
* **"Squat"** / **"Curl"** / **"Pushup"** (and others) — Switches active exercise preset instantly.

---

## 🛠️ Troubleshooting

* **No camera display**: Close other programs that might be using the webcam (e.g. Zoom, MS Teams) and verify your device camera index in the Settings tab.
* **Missing speech output**: Ensure your OS default speech synthesis engine is enabled. You can toggle audio cues on/off inside Settings.
* **Low accuracy / unstable landmarks**: Ensure your workout area is well-lit and keep your entire body (from head to toe) inside the camera's view.
