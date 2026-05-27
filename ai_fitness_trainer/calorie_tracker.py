import time

class CalorieTracker:
    # Metabolic Equivalent of Task (MET) values for different exercises
    MET_VALUES = {
        "bicep_curls": 3.5,
        "push_ups": 8.0,
        "squats": 5.5,
        "shoulder_press": 4.5,
        "pull_ups": 8.0,
        "lunges": 6.0,
        "plank": 3.0,
        "jumping_jacks": 8.5,
        "sit_ups": 4.5,
        "yoga_poses": 2.5,
        "resting": 1.2
    }

    def __init__(self, user_weight_kg=70.0):
        self.weight = user_weight_kg
        self.start_time = None
        self.elapsed_time = 0.0  # in seconds
        self.calories_burned = 0.0
        self.heart_rate = 70  # Mock/approximated heart rate (bpm)
        self.base_hr = 70
        self.current_exercise = "resting"
        self.intensity_level = "Low"

    def start_workout(self, exercise_name):
        self.start_time = time.time()
        self.current_exercise = exercise_name.lower().replace(" ", "_").replace("-", "_")
        if self.current_exercise not in self.MET_VALUES:
            self.current_exercise = "resting"

    def update(self, speed_reps_per_min=0, active=True):
        """
        Updates duration, calorie burn, and heart rate.
        Should be called every frame or once per second.
        """
        if self.start_time is None:
            return 0.0, 0.0, 70
            
        now = time.time()
        delta_time = now - self.start_time
        self.start_time = now
        
        self.elapsed_time += delta_time
        
        # Determine MET
        met = self.MET_VALUES.get(self.current_exercise, 1.2) if active else self.MET_VALUES["resting"]
        
        # Calorie calculation: Calories = MET * 3.5 * weight_kg / 200 * duration_minutes
        # Convert delta_time to minutes
        duration_mins = delta_time / 60.0
        cals = met * 3.5 * self.weight / 200.0 * duration_mins
        self.calories_burned += cals
        
        # Approximate Heart Rate based on MET and movement speed (reps/min)
        target_hr = self.base_hr + (met - 1.2) * 10
        if speed_reps_per_min > 0:
            target_hr += min(speed_reps_per_min * 1.5, 40)
            
        # Add smooth transitions to heart rate
        hr_diff = target_hr - self.heart_rate
        # Move heart rate closer to target
        self.heart_rate += hr_diff * 0.1  # smooth transition
        
        # Clamp heart rate between 55 and 190
        self.heart_rate = max(55, min(190, int(self.heart_rate)))
        
        # Determine Intensity Level
        if self.heart_rate < 100:
            self.intensity_level = "Low"
        elif self.heart_rate < 140:
            self.intensity_level = "Moderate"
        else:
            self.intensity_level = "High"
            
        return self.elapsed_time, self.calories_burned, self.heart_rate

    def change_exercise(self, new_exercise):
        self.current_exercise = new_exercise.lower().replace(" ", "_").replace("-", "_")
        if self.current_exercise not in self.MET_VALUES:
            self.current_exercise = "resting"
            
    def get_stats(self):
        return {
            "duration": int(self.elapsed_time),
            "calories": round(self.calories_burned, 2),
            "heart_rate": self.heart_rate,
            "intensity": self.intensity_level
        }
