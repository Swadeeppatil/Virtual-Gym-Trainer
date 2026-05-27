# AURA FIT AI - Virtual Gym Trainer
A professional AI virtual fitness trainer desktop application utilizing real-time computer vision, pose estimation, and a multi-threaded PyQt5 dashboard.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
Make sure you have Python 3.8+ installed on your system. 

### 2. Installation
Install the required dependencies using pip. Running this command from the project root will install all required packages:
```bash
pip install -r requirements.txt
```

### 3. Running the Application
Launch the trainer application by executing the main launcher script at the root:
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

### Decoupling Engine (Performance Optimizations)
1. **Webcam Processing QThread**: Frames are fetched and processed inside `CameraWorker` (inheriting from `QThread`). This prevents the GUI thread from blocking, sustaining a smooth 60 FPS viewport.
2. **Non-Blocking TTS Queue**: Speech cues are queued and spoken inside a background Python worker thread. This eliminates micro-stutters during heavy speech delivery.
3. **Landmark Smoothing**: An Exponential Moving Average (EMA) filter is applied to the 33 tracked 3D landmarks to eliminate high-frequency webcam noise, preventing false counts.

---

## 📊 Database Schema (SQLite)

The application uses an SQLite database saved in `ai_fitness_tracker/database/fitness_tracker.db` containing the following schemas:

### 1. `users` Table
Stores user parameters for calorie math and history tracking.

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | INTEGER | Primary Key (Auto-Increment) |
| `name` | TEXT | Unique Name |
| `weight` | REAL | Body Weight (kg) |
| `height` | REAL | Height (cm) |
| `age` | INTEGER | Age (Years) |
| `gender` | TEXT | Gender (Male / Female / Other) |
| `level` | TEXT | Level (Beginner / Intermediate / Advanced) |
| `goal` | TEXT | Target (Fat Loss / Muscle Gain / Cardio / Yoga) |
| `created_at`| TIMESTAMP| Profile creation date |

### 2. `workouts` Table
Logs each completed workout session.

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | INTEGER | Primary Key (Auto-Increment) |
| `user_id` | INTEGER | Foreign Key linking to `users.id` |
| `exercise_name` | TEXT | Name of exercise (e.g., Push-ups) |
| `reps` | INTEGER | Number of repetitions logged |
| `sets` | INTEGER | Number of sets logged |
| `duration` | INTEGER | Active duration (seconds) |
| `calories` | REAL | Total estimated calorie burn (kcal) |
| `accuracy_score`| REAL | Average posture form score (0-100%) |
| `intensity` | TEXT | Heart-rate based intensity (Low/Mod/High) |
| `timestamp` | TIMESTAMP| Date & Time of logging |

### 3. `goals` Table
Logs daily fitness targets for active users.

| Column | Type | Description |
| :--- | :--- | :--- |
| `id` | INTEGER | Primary Key (Auto-Increment) |
| `user_id` | INTEGER | Foreign Key linking to `users.id` |
| `calorie_goal` | REAL | Daily target energy expenditure (kcal) |
| `workout_duration_goal`| INTEGER| Daily target exercise time (seconds) |
| `reps_goal` | INTEGER | Daily target repetitions count |
| `date` | TEXT | Target Date (YYYY-MM-DD) |

---

## 📐 Joint Angle Calculations & Form Rules

Joint angles are computed in 2D space using the cosine rule:
$$\theta = \arccos\left(\frac{\vec{ba} \cdot \vec{bc}}{\|\vec{ba}\| \|\vec{bc}\|}\right) \times \frac{180}{\pi}$$

Where **b** is the joint vertex (elbow, knee, hip), and **a** and **c** are the adjacent joint segments.

### Key Landmark Index Mapping (MediaPipe Pose)
```
          (7) Ear L        (8) Ear R
              \               /
               (11) Shoulder L ---- (12) Shoulder R
                    |                     |
               (13) Elbow L         (14) Elbow R
                    |                     |
               (15) Wrist L         (16) Wrist R
                   /                       \
             (23) Hip L ---------------- (24) Hip R
                   |                       |
             (25) Knee L                (26) Knee R
                   |                       |
             (27) Ankle L               (28) Ankle R
```

### Exercise Evaluation Thresholds (15 Exercises)

| Exercise | Primary Joint(s) | Starting (Down) Threshold | Contracted (Up) Threshold | ROM Equation | Posture Faults Tracked |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Bicep Curls** | Elbow | Angle $> 150^{\circ}$ | Angle $< 45^{\circ}$ | $\frac{165 - \theta}{165 - 35}$ | Elbow flare, body swinging |
| **Squats** | Knee | Angle $> 160^{\circ}$ | Angle $< 100^{\circ}$ | $\frac{170 - \theta}{170 - 90}$ | Leaning forward, knees caving |
| **Push-ups** | Elbow & Hips | Angle $> 155^{\circ}$ | Angle $< 95^{\circ}$ | $\frac{165 - \theta}{165 - 90}$ | Sagging hips, arched back |
| **Shoulder Press** | Elbow & Shoulder | Angle $< 100^{\circ}$ | Angle $> 155^{\circ}$ | $\frac{\theta - 90}{165 - 90}$ | Uneven press, low elbows |
| **Plank** | Hip & Back | Flat hold ($155^{\circ} - 195^{\circ}$) | N/A (Timed) | Static ($100\%$) | Sagging hips, piking hips |
| **Yoga (Tree)** | Knee & Wrist | One Knee $< 80^{\circ}$ | Wrists above shoulders | Static | Hands dropped |
| **Tricep Dips** | Elbow | Angle $> 150^{\circ}$ | Angle $< 95^{\circ}$ | $\frac{165 - \theta}{165 - 85}$ | Elbows flared outwards |
| **Leg Raises** | Hip & Knee | Angle $> 150^{\circ}$ | Angle $< 100^{\circ}$ | $\frac{160 - \theta}{160 - 90}$ | Bending knees |
| **Burpees** | Hips & Knees | Stand -> Squat -> Plank -> Jump | N/A (Sequential) | $\frac{State}{3}$ | Sagging hips in plank |
| **Mountain Climbers** | Knees & Hips | Alternating Knees $< 100^{\circ}$ | N/A (Plank Hold) | $\frac{160 - \theta_{active}}{160 - 90}$ | Hips raised or sagging |
| **Russian Twists** | Hips & Wrists | Lean Back ($90^{\circ}-135^{\circ}$) | Wrist crosses hip sagittal | Relative twist | Leaning too far forward |

---

## ⚡ Live Telemetry & Guide Features

AURA FIT AI integrates advanced real-time coaching metrics:
* **Interactive Account Creation**: On launching the application, if no profiles exist, the user is presented with a sleek dialog wizard. Users can also add accounts anytime using the `+ Create Account` button in the sidebar.
* **Side-by-Side Reference Guides**: The workout dashboard features an integrated guide panel displaying step-by-step target instructions and dynamically rendered stick-figure models of both starting (cyan) and contracted (pink) body postures for all 15 movements.
* **Automatic Workspace Exports**: When clicking export, files are generated using timestamps (e.g. `report_john_doe_20260527_160500.pdf`) and saved immediately in the project's root `reports/` folder. The folder/file is then automatically opened on screen.
* **Interactive Daily Goals Progress**: A sleek, dark-themed panel tracking Calorie, Workout Duration, and Repetition Targets complete with dynamic, neon color-coded progress bars. Let's you view daily training performance relative to target values.
* **Daily Goal Editor Dialog**: Click the `🎯 Set Goals` button to bring up a custom dialog wizard where target daily metrics are specified and stored to SQLite.
* **Muscle Fatigue Index**: Tracks muscular strain as a function of workout duration, reps completed, and posture warnings. Displays a colored progress bar (Gold to Fuchsia) in the UI.
* **Injury Risk Detector**: Tracks consecutive frames of posture violation. If warnings persist for more than ~2 seconds, it triggers a red warning banner: `⚠️ HIGH INJURY RISK!` and instructs the AI Coach to voice an immediate warning.
* **Form Rating Badges**: Evaluates form accuracy into badges:
  * **ELITE FORM** ($>90\%$ accuracy) - Neon Green
  * **GOOD FORM** ($75-90\%$ accuracy) - Cyan
  * **MODERATE FORM** ($60-75\%$ accuracy) - Yellow Gold
  * **CRITICAL FORM** ($<60\%$ accuracy) - Neon Pink / Red
* **AI Workout Recommendations**: Automatically suggests the next complementary exercise to perform (e.g. following Squats with Lunges, or Push-ups with a Plank) to promote muscular symmetry.

---

## 🎙️ Voice Assistant Commands

When "Voice Control" is enabled in settings, you can speak directly to the assistant (requires standard microphone):
* **"Start" / "Go"** - Begins camera stream and initiates exercise telemetry tracking.
* **"Stop" / "Pause" / "Log"** - Suspends active capture and logs stats to the SQLite database.
* **"Dashboard"** - Switches main panel to the progress visualization charts.
* **"Workout"** - Switches panel to the webcam exercise trainer.
* **"Profile"** - Switches panel to user info configuration.
* **"Squat" / "Curl" / "Pushup"** - Automatically switches active exercise preset.

---

## 🛠️ Troubleshooting & Support

1. **Camera Not Detected**: 
   * Ensure no other application (Zoom, MS Teams, Browser) is using your webcam.
   * Go to the **Settings** tab and try changing the "Camera Device" index (from 0 to 1 or 2).
2. **Missing Speech Output**:
   * Windows users: Ensure the default system text-to-speech engine (SAPI5) is functional.
   * Verify "Voice feedback" is checked in Settings.
3. **Jittery Landmarks**:
   * Improve room lighting. High contrast between the user's clothing and background enhances tracking.
   * Keep the entire body (including feet) inside the camera's field of view.
