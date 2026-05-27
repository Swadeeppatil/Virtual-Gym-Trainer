import numpy as np

class ExerciseCounter:
    def __init__(self):
        self.reset()

    def reset(self):
        self.reps = 0
        self.sets = 0
        self.reps_per_set = 10
        self.stage = "down"  # "down" or "up" for reps, "holding" or "idle" for static
        self.feedback = "Get Ready!"
        self.rom = 0.0  # Range of motion (0.0 to 1.0)
        self.wrong_joints = []  # List of landmarks violating posture rules
        self.hold_start_time = None
        self.hold_duration = 0.0
        self.accuracy_sum = 0.0
        self.rep_samples = 0
        
        # New Exercise States
        self.burpee_state = 0  # 0: Standing, 1: Squatting, 2: Plank, 3: Jumping
        self.last_climber_leg = None  # "left" or "right"
        
    def evaluate(self, exercise_name, landmarks, angles):
        """
        Main entry point for evaluating a frame.
        Returns:
            reps (int)
            stage (str)
            feedback (str)
            rom (float, 0.0 to 1.0)
            wrong_joints (list of indices)
            accuracy (float, 0.0 to 100.0)
        """
        if not landmarks or not angles:
            return self.reps, self.stage, "No body detected", 0.0, [], 80.0

        # Run exercise-specific tracker
        eval_func = getattr(self, f"_eval_{exercise_name.lower().replace(' ', '_').replace('-', '_')}", None)
        
        if eval_func:
            reps, stage, feedback, rom, wrong_joints, accuracy = eval_func(landmarks, angles)
            
            # Rep set counter accumulation
            if reps > self.reps:
                self.reps = reps
                if self.reps % self.reps_per_set == 0 and self.reps > 0:
                    self.sets += 1
                    feedback = f"Set {self.sets} completed! Take a break."
            
            self.stage = stage
            self.feedback = feedback
            self.rom = rom
            self.wrong_joints = wrong_joints
            
            # Keep running average of accuracy
            self.rep_samples += 1
            self.accuracy_sum += accuracy
            avg_accuracy = self.accuracy_sum / self.rep_samples
            
            return reps, stage, feedback, rom, wrong_joints, avg_accuracy
        else:
            return self.reps, self.stage, f"Unsupported: {exercise_name}", 0.0, [], 70.0

    # 1. BICEP CURLS
    def _eval_bicep_curls(self, lms, angles):
        # We track left/right elbow depending on visibility or active arm
        # For simplicity, we use the average or the arm with higher visibility
        left_vis = lms[13]['visibility']
        right_vis = lms[14]['visibility']
        
        arm = 'left' if left_vis > right_vis else 'right'
        elbow_angle = angles[f'{arm}_elbow']
        shoulder_angle = angles[f'{arm}_shoulder']
        
        feedback = "Keep curling!"
        wrong_joints = []
        accuracy = 100.0
        
        # Posture correction: Elbow flare (shoulder angle too wide)
        if shoulder_angle > 40:
            feedback = "Keep elbow close to body!"
            wrong_joints.append(11 if arm == 'left' else 12)
            accuracy -= 30
            
        # Range of motion: Full extension is ~165, full flexion is ~35
        # Maps 35-165 to 1.0-0.0
        rom = np.clip((165 - elbow_angle) / (165 - 35), 0.0, 1.0)
        
        # State machine
        reps = self.reps
        stage = self.stage
        
        if elbow_angle < 45:
            if stage == "down":
                stage = "up"
                feedback = "Good squeeze! Now lower slowly."
        elif elbow_angle > 150:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Great rep! Pull up."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 2. PUSH-UPS
    def _eval_push_ups(self, lms, angles):
        elbow_angle = (angles['left_elbow'] + angles['right_elbow']) / 2.0
        spine_angle = angles['spine_angle']
        
        feedback = "Push up and down!"
        wrong_joints = []
        accuracy = 100.0
        
        # Posture: Sagging hips / arched back
        # Spine angle should be close to 180 degrees (straight line hip-shoulder-ankle)
        # But our spine angle is relative to vertical. If pushing up, spine-to-vertical is around 70-80 deg.
        # Let's check hip angles instead. Hip angle should be > 160 deg for a straight body.
        left_hip = angles['left_hip']
        right_hip = angles['right_hip']
        avg_hip = (left_hip + right_hip) / 2.0
        
        if avg_hip < 145:
            feedback = "Keep your hips straight!"
            wrong_joints.extend([23, 24])
            accuracy -= 30
            
        # Range of motion: Elbow bends to 90 degrees or less
        # Maps 90-160 to 1.0-0.0
        rom = np.clip((165 - elbow_angle) / (165 - 90), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if elbow_angle < 95:
            if stage == "up":
                stage = "down"
                feedback = "Good depth! Push up."
        elif elbow_angle > 155:
            if stage == "down":
                reps += 1
                stage = "up"
                feedback = "Rep counted! Go down."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 3. SQUATS
    def _eval_squats(self, lms, angles):
        knee_angle = (angles['left_knee'] + angles['right_knee']) / 2.0
        left_hip = angles['left_hip']
        right_hip = angles['right_hip']
        avg_hip = (left_hip + right_hip) / 2.0
        
        feedback = "Squat down!"
        wrong_joints = []
        accuracy = 100.0
        
        # Posture check: Keep knees aligned, don't let knees extend past toes
        # We can also check if the back bends too much (hip angle too small)
        if avg_hip < 60:
            feedback = "Keep chest up, don't lean too forward!"
            wrong_joints.extend([11, 12, 23, 24])
            accuracy -= 20
            
        # Range of motion: Knee angle down to 90 degrees
        # Maps 90-170 to 1.0-0.0
        rom = np.clip((170 - knee_angle) / (170 - 90), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if knee_angle < 100:
            if stage == "up":
                stage = "down"
                feedback = "Good depth! Now stand up."
        elif knee_angle > 160:
            if stage == "down":
                reps += 1
                stage = "up"
                feedback = "Excellent squat! Squat down."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 4. SHOULDER PRESS
    def _eval_shoulder_press(self, lms, angles):
        elbow_angle = (angles['left_elbow'] + angles['right_elbow']) / 2.0
        shoulder_angle = (angles['left_shoulder'] + angles['right_shoulder']) / 2.0
        
        feedback = "Press overhead!"
        wrong_joints = []
        accuracy = 100.0
        
        # Posture check: Arms flared too wide or improper elbow angle
        if shoulder_angle < 45:
            feedback = "Lift elbows to shoulder height!"
            wrong_joints.extend([13, 14])
            accuracy -= 20
            
        # Range of motion: Elbows fully straight (>160) to bent (~90)
        # Maps 90-165 to 0.0-1.0
        rom = np.clip((elbow_angle - 90) / (165 - 90), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if elbow_angle > 155 and shoulder_angle > 140:
            if stage == "down":
                stage = "up"
                feedback = "Good lock out! Lower slowly."
        elif elbow_angle < 100 and shoulder_angle < 100:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Rep counted! Press up."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 5. PULL-UPS
    def _eval_pull_ups(self, lms, angles):
        # Pull ups: wrists go above head/shoulders, elbows bend to <60 degrees
        elbow_angle = (angles['left_elbow'] + angles['right_elbow']) / 2.0
        
        feedback = "Pull yourself up!"
        wrong_joints = []
        accuracy = 100.0
        
        # Range of motion: 60 (flexed) to 170 (extended)
        rom = np.clip((170 - elbow_angle) / (170 - 60), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if elbow_angle < 75:
            if stage == "down":
                stage = "up"
                feedback = "Chin above bar! Lower down."
        elif elbow_angle > 155:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Rep counted! Pull up."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 6. LUNGES
    def _eval_lunges(self, lms, angles):
        # One leg goes down to ~90 degrees, the other bends back
        # We check the minimum of left or right knee angles to find the active bending knee
        knee_angle = min(angles['left_knee'], angles['right_knee'])
        
        feedback = "Step forward and lunge!"
        wrong_joints = []
        accuracy = 100.0
        
        # Posture check: Knees collapsing too much or back arched
        # Back should remain vertical (spine_angle close to 0)
        if angles['spine_angle'] > 35:
            feedback = "Keep torso upright!"
            wrong_joints.extend([11, 12, 23, 24])
            accuracy -= 20
            
        rom = np.clip((170 - knee_angle) / (170 - 90), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if knee_angle < 100:
            if stage == "up":
                stage = "down"
                feedback = "Deep lunge! Step back up."
        elif knee_angle > 155:
            if stage == "down":
                reps += 1
                stage = "up"
                feedback = "Rep counted! Switch legs."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 7. PLANK
    def _eval_plank(self, lms, angles):
        # Plank is a timed exercise.
        # Body should be straight and flat (horizontal)
        # Hips should not sag (<150) or pike up (>210)
        left_hip = angles['left_hip']
        right_hip = angles['right_hip']
        avg_hip = (left_hip + right_hip) / 2.0
        
        feedback = "Hold the plank!"
        wrong_joints = []
        accuracy = 100.0
        
        # Check if posture is horizontal
        # The vertical angles of shoulders to hips should be close to 90 (horizontal alignment)
        # We can check hips alignment
        if avg_hip < 155:
            feedback = "Hips too low! Raise them."
            wrong_joints.extend([23, 24])
            accuracy -= 35
        elif avg_hip > 200:
            feedback = "Hips too high! Flatten your back."
            wrong_joints.extend([23, 24])
            accuracy -= 35
            
        # If posture is decent, we count it as holding
        reps = self.reps
        stage = self.stage
        
        if accuracy > 70:
            if stage != "holding":
                stage = "holding"
                feedback = "Plank active! Keep holding."
            # In the main loop, we'll increment reps based on time, but for logic we keep it 'holding'
        else:
            stage = "idle"
            feedback = "Correct form to start plank!"
            
        return reps, stage, feedback, 1.0, wrong_joints, accuracy

    # 8. JUMPING JACKS
    def _eval_jumping_jacks(self, lms, angles):
        # Feet width vs shoulder width
        # Wrists height relative to shoulders
        left_shoulder_x = lms[11]['x']
        right_shoulder_x = lms[12]['x']
        sh_width = abs(left_shoulder_x - right_shoulder_x)
        
        left_foot_x = lms[27]['x']
        right_foot_x = lms[28]['x']
        foot_dist = abs(left_foot_x - right_foot_x)
        
        left_wrist_y = lms[15]['y']
        right_wrist_y = lms[16]['y']
        shoulder_y = (lms[11]['y'] + lms[12]['y']) / 2.0
        
        feedback = "Start jumping jacks!"
        wrong_joints = []
        accuracy = 100.0
        
        # ROM is calculated by combination of arm height and foot spread
        # Feet spread should be > 1.8 * sh_width, hands should be above shoulder_y
        foot_ratio = min(foot_dist / (sh_width * 1.8 + 1e-6), 1.0)
        hands_ratio = min(max(0.0, (shoulder_y - (left_wrist_y + right_wrist_y)/2) / (shoulder_y + 1e-6)), 1.0)
        rom = (foot_ratio + hands_ratio) / 2.0
        
        reps = self.reps
        stage = self.stage
        
        # If hands are high and feet are wide, we are "up" (open)
        if foot_dist > sh_width * 1.5 and left_wrist_y < shoulder_y and right_wrist_y < shoulder_y:
            if stage == "down":
                stage = "up"
                feedback = "Good jump! Now land."
        # If hands are low and feet are closed, we are "down" (closed)
        elif foot_dist < sh_width * 1.1 and left_wrist_y > shoulder_y and right_wrist_y > shoulder_y:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Rep counted! Jump!"
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 9. SIT-UPS
    def _eval_sit_ups(self, lms, angles):
        # Lying down to sitting up
        # We track hip angle: straight (180) to bent (<60)
        left_hip = angles['left_hip']
        right_hip = angles['right_hip']
        avg_hip = (left_hip + right_hip) / 2.0
        
        feedback = "Lay flat and sit up!"
        wrong_joints = []
        accuracy = 100.0
        
        # ROM: 140 (lying) to 50 (up)
        # Maps 50-140 to 1.0-0.0
        rom = np.clip((140 - avg_hip) / (140 - 50), 0.0, 1.0)
        
        reps = self.reps
        stage = self.stage
        
        if avg_hip < 60:
            if stage == "down":
                stage = "up"
                feedback = "Great sit up! Lower body back."
        elif avg_hip > 130:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Rep counted! Curl up."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 10. YOGA POSES (Warrior & Tree Pose)
    def _eval_yoga_poses(self, lms, angles):
        # We check both Tree Pose and Warrior Pose signatures
        # For general yoga mode, we can detect which one is closer and guide the user
        left_knee = angles['left_knee']
        right_knee = angles['right_knee']
        
        # Check if Tree Pose: One leg straight, one knee highly bent (~45 deg) and turned outward
        # Hands above head (both wrists above shoulder y coordinate)
        left_wrist_y = lms[15]['y']
        right_wrist_y = lms[16]['y']
        shoulder_y = (lms[11]['y'] + lms[12]['y']) / 2.0
        hands_up = left_wrist_y < shoulder_y and right_wrist_y < shoulder_y
        
        is_tree = (left_knee < 80 and right_knee > 150) or (right_knee < 80 and left_knee > 150)
        
        feedback = "Hold the yoga pose!"
        wrong_joints = []
        accuracy = 100.0
        
        if is_tree:
            feedback = "Tree Pose detected!"
            if not hands_up:
                feedback = "Tree Pose: Raise hands above head!"
                wrong_joints.extend([15, 16])
                accuracy -= 30
        else:
            # Check Warrior Pose: one knee bent (~90), other straight (~180), arms horizontal
            left_shoulder = angles['left_shoulder']
            right_shoulder = angles['right_shoulder']
            is_warrior = (left_shoulder > 75 and right_shoulder > 75) and ((left_knee < 110 and right_knee > 150) or (right_knee < 110 and left_knee > 150))
            if is_warrior:
                feedback = "Warrior Pose detected! Hold form."
            else:
                feedback = "Get into Tree Pose or Warrior Pose!"
                accuracy = 50.0
                
        # If form is decent, we count it as holding
        reps = self.reps
        stage = self.stage
        
        if accuracy > 70:
            stage = "holding"
        else:
            stage = "idle"
            
        return reps, stage, feedback, 1.0, wrong_joints, accuracy

    # 11. TRICEP DIPS
    def _eval_tricep_dips(self, lms, angles):
        left_vis = lms[13]['visibility']
        right_vis = lms[14]['visibility']
        arm = 'left' if left_vis > right_vis else 'right'
        
        elbow_angle = angles[f'{arm}_elbow']
        shoulder_angle = angles[f'{arm}_shoulder']
        
        feedback = "Lower your body!"
        wrong_joints = []
        accuracy = 100.0
        
        if shoulder_angle > 50:
            feedback = "Keep elbows tucked back!"
            wrong_joints.append(11 if arm == 'left' else 12)
            accuracy -= 30
            
        rom = np.clip((165 - elbow_angle) / (165 - 85), 0.0, 1.0)
        reps = self.reps
        stage = self.stage
        
        if elbow_angle < 95:
            if stage == "up":
                stage = "down"
                feedback = "Good depth! Push up."
        elif elbow_angle > 150:
            if stage == "down":
                reps += 1
                stage = "up"
                feedback = "Rep counted! Dip down."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 12. LEG RAISES
    def _eval_leg_raises(self, lms, angles):
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        avg_knee = (angles['left_knee'] + angles['right_knee']) / 2.0
        
        feedback = "Raise your legs!"
        wrong_joints = []
        accuracy = 100.0
        
        if avg_knee < 145:
            feedback = "Keep legs straight!"
            wrong_joints.extend([25, 26])
            accuracy -= 30
            
        rom = np.clip((160 - avg_hip) / (160 - 90), 0.0, 1.0)
        reps = self.reps
        stage = self.stage
        
        if avg_hip < 100:
            if stage == "down":
                stage = "up"
                feedback = "Legs raised! Lower slowly."
        elif avg_hip > 150:
            if stage == "up":
                reps += 1
                stage = "down"
                feedback = "Rep counted! Raise legs."
                
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 13. BURPEES
    def _eval_burpees(self, lms, angles):
        left_wrist_y = lms[15]['y']
        right_wrist_y = lms[16]['y']
        shoulder_y = (lms[11]['y'] + lms[12]['y']) / 2.0
        hip_y = (lms[23]['y'] + lms[24]['y']) / 2.0
        knee_y = (lms[25]['y'] + lms[26]['y']) / 2.0
        
        avg_knee = (angles['left_knee'] + angles['right_knee']) / 2.0
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        
        feedback = "Stand straight to start!"
        wrong_joints = []
        accuracy = 100.0
        
        if self.burpee_state == 2:
            if avg_hip < 145:
                feedback = "Keep hips straight!"
                wrong_joints.extend([23, 24])
                accuracy -= 20
                
        reps = self.reps
        state = self.burpee_state
        
        if state == 0:
            feedback = "Squat down and place hands on floor!"
            if avg_knee < 110 and left_wrist_y > knee_y and right_wrist_y > knee_y:
                state = 1
                feedback = "Step/jump back to plank!"
        elif state == 1:
            if avg_hip > 150 and avg_knee > 150 and abs(shoulder_y - hip_y) < 120:
                state = 2
                feedback = "Jump back into a squat!"
        elif state == 2:
            if avg_knee < 110 and left_wrist_y > shoulder_y:
                state = 1
                feedback = "Jump up and clap!"
            elif avg_knee > 140 and hip_y < knee_y:
                state = 3
        elif state == 3:
            reps += 1
            state = 0
            feedback = "Rep counted! Repeat."
            
        if avg_knee > 155 and avg_hip > 155 and state != 3 and state != 0:
            state = 0
            
        self.burpee_state = state
        stage_names = ["standing", "squatting", "plank", "jumping"]
        stage = stage_names[state]
        rom = float(state) / 3.0
        
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 14. MOUNTAIN CLIMBERS
    def _eval_mountain_climbers(self, lms, angles):
        left_knee = angles['left_knee']
        right_knee = angles['right_knee']
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        
        feedback = "Hold plank and tuck knees!"
        wrong_joints = []
        accuracy = 100.0
        
        if avg_hip < 140:
            feedback = "Keep hips flat!"
            wrong_joints.extend([23, 24])
            accuracy -= 20
            
        reps = self.reps
        stage = self.stage
        rom = 0.0
        
        if left_knee < right_knee:
            rom = np.clip((160 - left_knee) / (160 - 90), 0.0, 1.0)
            if left_knee < 100 and self.last_climber_leg != "left":
                reps += 1
                self.last_climber_leg = "left"
                stage = "left_tuck"
                feedback = "Left knee tucked!"
        else:
            rom = np.clip((160 - right_knee) / (160 - 90), 0.0, 1.0)
            if right_knee < 100 and self.last_climber_leg != "right":
                reps += 1
                self.last_climber_leg = "right"
                stage = "right_tuck"
                feedback = "Right knee tucked!"
                
        if left_knee > 145 and right_knee > 145:
            stage = "plank"
            
        return reps, stage, feedback, rom, wrong_joints, accuracy

    # 15. RUSSIAN TWISTS
    def _eval_russian_twists(self, lms, angles):
        left_hip = angles['left_hip']
        right_hip = angles['right_hip']
        avg_hip = (left_hip + right_hip) / 2.0
        
        feedback = "Lean back and twist!"
        wrong_joints = []
        accuracy = 100.0
        
        if avg_hip > 140:
            feedback = "Lean back further (~45 degrees)!"
            wrong_joints.extend([23, 24])
            accuracy -= 20
            
        left_hip_x = lms[23]['x']
        right_hip_x = lms[24]['x']
        mid_hip_x = (left_hip_x + right_hip_x) / 2.0
        
        left_wrist_x = lms[15]['x']
        right_wrist_x = lms[16]['x']
        mid_wrist_x = (left_wrist_x + right_wrist_x) / 2.0
        
        reps = self.reps
        stage = self.stage
        rom = np.clip(abs(mid_wrist_x - mid_hip_x) / 100.0, 0.0, 1.0)
        
        if mid_wrist_x < mid_hip_x - 40:
            if stage == "right" or stage == "down":
                reps += 1
                stage = "left"
                feedback = "Twist right!"
        elif mid_wrist_x > mid_hip_x + 40:
            if stage == "left" or stage == "down":
                reps += 1
                stage = "right"
                feedback = "Twist left!"
                
        return reps, stage, feedback, rom, wrong_joints, accuracy
