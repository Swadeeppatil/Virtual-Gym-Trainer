import json
import os

class SettingsManager:
    DEFAULT_SETTINGS = {
        "camera_index": 0,
        "selected_level": "Beginner",  # Beginner, Intermediate, Advanced
        "selected_goal": "Fat Loss",    # Fat Loss, Muscle Gain, Cardio, Yoga
        "voice_feedback": True,
        "voice_commands": False,
        "rest_duration": 30,           # in seconds
        "model_complexity": 1,        # 0 (light), 1 (medium), 2 (heavy)
        "smoothing_alpha": 0.35,      # Pose landmark smoothing EMA alpha
        "target_reps_per_set": 10,
        "theme": "Dark Mode"
    }

    def __init__(self, settings_file="settings.json"):
        self.filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), settings_file)
        self.settings = self.DEFAULT_SETTINGS.copy()
        self.load_settings()

    def load_settings(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r") as f:
                    loaded = json.load(f)
                    # Update default dictionary with loaded keys (to handle version updates)
                    self.settings.update(loaded)
            except Exception as e:
                print("Error loading settings, using defaults:", e)
                
    def save_settings(self):
        try:
            with open(self.filepath, "w") as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print("Error saving settings:", e)

    def get(self, key):
        return self.settings.get(key, self.DEFAULT_SETTINGS.get(key))

    def set(self, key, value):
        self.settings[key] = value
        self.save_settings()
