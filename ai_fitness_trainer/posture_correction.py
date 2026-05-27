import numpy as np
from utils import calculate_angle

class PostureCorrector:
    def __init__(self):
        pass

    def analyze_posture(self, lms, angles, exercise_name):
        """
        Analyzes standard posture guidelines and exercise-specific errors.
        Returns:
            warnings (list of str) - urgent issues
            suggestions (list of str) - how to fix them
            wrong_joints (list of int) - joint indices that are out of position
        """
        warnings = []
        suggestions = []
        wrong_joints = []
        
        if len(lms) < 33:
            return warnings, suggestions, wrong_joints

        # 1. GENERAL POSTURE CHECKS (Applies to most standing postures)
        # Check shoulder level alignment (uneven shoulders)
        left_shoulder_y = lms[11]['y']
        right_shoulder_y = lms[12]['y']
        left_shoulder_x = lms[11]['x']
        right_shoulder_x = lms[12]['x']
        
        dy = abs(left_shoulder_y - right_shoulder_y)
        dx = abs(left_shoulder_x - right_shoulder_x) + 1e-6
        shoulder_slope = dy / dx
        
        if shoulder_slope > 0.08:  # more than ~5 degrees tilt
            warnings.append("Uneven shoulders")
            suggestions.append("Align your shoulders horizontally.")
            wrong_joints.extend([11, 12])
            
        # Check forward head posture (Text Neck)
        # Landmark 7 is Left Ear, 8 is Right Ear. 11 Left Shoulder, 12 Right Shoulder.
        # Check angle of ear-shoulder relative to virtual vertical
        left_vis = lms[7]['visibility']
        right_vis = lms[8]['visibility']
        ear_idx = 7 if left_vis > right_vis else 8
        shoulder_idx = 11 if left_vis > right_vis else 12
        
        if lms[ear_idx]['visibility'] > 0.4 and lms[shoulder_idx]['visibility'] > 0.4:
            ear_pt = [lms[ear_idx]['x'], lms[ear_idx]['y']]
            sh_pt = [lms[shoulder_idx]['x'], lms[shoulder_idx]['y']]
            vert_pt = [sh_pt[0], sh_pt[1] - 100]
            head_angle = calculate_angle(ear_pt, sh_pt, vert_pt)
            
            # If head angle leans forward too much (>32 degrees from vertical)
            if head_angle > 32:
                warnings.append("Forward head tilt")
                suggestions.append("Keep your head up and neck straight.")
                wrong_joints.append(ear_idx)

        # 2. EXERCISE-SPECIFIC CHECKS
        ex_lower = exercise_name.lower().replace(" ", "_")
        
        if "squat" in ex_lower:
            self._check_squats(lms, angles, warnings, suggestions, wrong_joints)
        elif "push_up" in ex_lower or "plank" in ex_lower:
            self._check_pushups_plank(lms, angles, warnings, suggestions, wrong_joints)
        elif "bicep" in ex_lower:
            self._check_bicep_curls(lms, angles, warnings, suggestions, wrong_joints)
        elif "press" in ex_lower:
            self._check_shoulder_press(lms, angles, warnings, suggestions, wrong_joints)
        elif "dips" in ex_lower:
            self._check_tricep_dips(lms, angles, warnings, suggestions, wrong_joints)
        elif "raises" in ex_lower:
            self._check_leg_raises(lms, angles, warnings, suggestions, wrong_joints)
        elif "burpee" in ex_lower or "climber" in ex_lower:
            self._check_pushups_plank(lms, angles, warnings, suggestions, wrong_joints)
        elif "twist" in ex_lower:
            self._check_russian_twists(lms, angles, warnings, suggestions, wrong_joints)
            
        return list(set(warnings)), list(set(suggestions)), list(set(wrong_joints))

    def _check_squats(self, lms, angles, warnings, suggestions, wrong_joints):
        # 1. Back angle (excessive forward lean)
        # Check average hip angle
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        # Check knee angle to make sure they are active
        avg_knee = (angles['left_knee'] + angles['right_knee']) / 2.0
        
        if avg_knee < 130:  # in active squat phase
            # If hip angle is too closed, user is bending at hips instead of squatting down
            if avg_hip < 70:
                warnings.append("Hunched back / Leaning forward")
                suggestions.append("Keep chest upright, hips back, and core engaged.")
                wrong_joints.extend([11, 12, 23, 24])
                
            # 2. Knee caving or sliding past toes
            # Compare knee X position to ankle X position (simplified front-view check)
            # If left knee goes too far inward compared to shoulder/hip line
            left_knee_x = lms[25]['x']
            left_ankle_x = lms[27]['x']
            right_knee_x = lms[26]['x']
            right_ankle_x = lms[28]['x']
            
            # Simple check: knees should stay tracked roughly vertically above ankles
            # In side-view, knee can slide past toes if knee_x - ankle_x > foot_length.
            # But let's check basic symmetry.
            if abs(left_knee_x - left_ankle_x) > 55:
                warnings.append("Knee-ankle misalignment")
                suggestions.append("Do not let your knees cave in or slide too far out.")
                wrong_joints.append(25)
            if abs(right_knee_x - right_ankle_x) > 55:
                warnings.append("Knee-ankle misalignment")
                suggestions.append("Align your knees with your feet.")
                wrong_joints.append(26)

    def _check_pushups_plank(self, lms, angles, warnings, suggestions, wrong_joints):
        # Check back sag
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        
        if avg_hip < 145:
            warnings.append("Sagging hips")
            suggestions.append("Squeeze your glutes and pull your navel to spine.")
            wrong_joints.extend([23, 24])
        elif avg_hip > 195:
            warnings.append("Piking hips")
            suggestions.append("Lower your hips to form a straight line shoulder-to-toe.")
            wrong_joints.extend([23, 24])

    def _check_bicep_curls(self, lms, angles, warnings, suggestions, wrong_joints):
        # Keep elbow fixed at side. If shoulder angle flares (arm swings forward/backward)
        left_sh = angles['left_shoulder']
        right_sh = angles['right_shoulder']
        
        if left_sh > 40:
            warnings.append("Elbow flaring (Left)")
            suggestions.append("Pin your left elbow to your side.")
            wrong_joints.append(13)
        if right_sh > 40:
            warnings.append("Elbow flaring (Right)")
            suggestions.append("Pin your right elbow to your side.")
            wrong_joints.append(14)

    def _check_shoulder_press(self, lms, angles, warnings, suggestions, wrong_joints):
        # Check if elbows cave forward too much or shoulders raise unevenly
        left_sh = angles['left_shoulder']
        right_sh = angles['right_shoulder']
        
        # When pressing up, shoulder angles should match. If difference is huge:
        if abs(left_sh - right_sh) > 25:
            warnings.append("Asymmetric press")
            suggestions.append("Push both arms up at the same rate and height.")
            wrong_joints.extend([13, 14])

    def _check_tricep_dips(self, lms, angles, warnings, suggestions, wrong_joints):
        left_sh = angles['left_shoulder']
        right_sh = angles['right_shoulder']
        if left_sh > 50 or right_sh > 50:
            warnings.append("Elbow flaring")
            suggestions.append("Keep your elbows pointing straight back.")
            wrong_joints.extend([11, 12, 13, 14])

    def _check_leg_raises(self, lms, angles, warnings, suggestions, wrong_joints):
        avg_knee = (angles['left_knee'] + angles['right_knee']) / 2.0
        if avg_knee < 145:
            warnings.append("Knee bending")
            suggestions.append("Lock your knees and keep your legs fully straight.")
            wrong_joints.extend([25, 26])

    def _check_russian_twists(self, lms, angles, warnings, suggestions, wrong_joints):
        avg_hip = (angles['left_hip'] + angles['right_hip']) / 2.0
        if avg_hip > 140:
            warnings.append("Leaning too far forward")
            suggestions.append("Lean back further (~45 degrees) to engage your core.")
            wrong_joints.extend([23, 24])

