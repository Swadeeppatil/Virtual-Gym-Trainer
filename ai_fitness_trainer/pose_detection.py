import cv2
import mediapipe as mp
import numpy as np
import time
from utils import calculate_angle, EMAFilter

class PoseDetector:
    def __init__(self, static_image_mode=False, model_complexity=1, smooth_landmarks=True, 
                 min_detection_confidence=0.5, min_tracking_confidence=0.5, smoothing_alpha=0.35):
        
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            smooth_landmarks=smooth_landmarks,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        
        # Smooth landmark coordinates to eliminate noise/jitter
        self.smoothing_alpha = smoothing_alpha
        self.filters = {}  # Dict mapping landmark index to EMAFilter
        
        self.prev_time = 0
        self.fps = 0
        
    def find_pose(self, img, draw=True, custom_hud=True, wrong_joints=None):
        """
        Processes frame, calculates FPS, and returns landmarks list.
        Allows custom HUD rendering or default MediaPipe skeleton.
        """
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(img_rgb)
        
        # Calculate FPS
        current_time = time.time()
        time_diff = current_time - self.prev_time
        if time_diff > 0:
            self.fps = 1 / time_diff
        self.prev_time = current_time
        
        landmarks = []
        if self.results.pose_landmarks:
            h, w, c = img.shape
            for idx, lm in enumerate(self.results.pose_landmarks.landmark):
                # Setup EMA filter for this landmark index if not present
                if idx not in self.filters:
                    self.filters[idx] = EMAFilter(self.smoothing_alpha)
                
                # Apply filter to coords
                smoothed_coords = self.filters[idx].filter([lm.x, lm.y, lm.z])
                
                cx, cy = int(smoothed_coords[0] * w), int(smoothed_coords[1] * h)
                landmarks.append({
                    'id': idx,
                    'x': cx,
                    'y': cy,
                    'z': smoothed_coords[2],
                    'visibility': lm.visibility
                })
                
            if draw:
                if custom_hud:
                    self.draw_custom_hud_skeleton(img, landmarks, wrong_joints or [])
                else:
                    self.mp_draw.draw_landmarks(
                        img, 
                        self.results.pose_landmarks, 
                        self.mp_pose.POSE_CONNECTIONS,
                        landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style()
                    )
                    
        return landmarks

    def draw_custom_hud_skeleton(self, img, landmarks, wrong_joints):
        """
        Draws a modern neon skeleton outline. If a joint index is in 'wrong_joints', 
        it lights up in glowing RED; otherwise, it lights up in glowing GREEN.
        """
        if len(landmarks) < 33:
            return
            
        # Draw connection links
        connections = [
            (11, 12), # shoulders
            (11, 13), (13, 15), # left arm
            (12, 14), (14, 16), # right arm
            (11, 23), (12, 24), # shoulders to hips
            (23, 24), # hips
            (23, 25), (25, 27), # left leg
            (24, 26), (26, 28), # right leg
        ]
        
        # Color palettes
        green_neon = (0, 240, 0)
        red_neon = (0, 0, 255)
        blue_neon = (255, 128, 0)
        
        for p1_idx, p2_idx in connections:
            p1 = landmarks[p1_idx]
            p2 = landmarks[p2_idx]
            
            # Check visibility
            if p1['visibility'] > 0.4 and p2['visibility'] > 0.4:
                # If either end is an incorrect posture joint, color the segment RED
                color = green_neon
                if p1_idx in wrong_joints or p2_idx in wrong_joints:
                    color = red_neon
                
                # Glow effect: thick dark lines, thin bright overlay
                cv2.line(img, (p1['x'], p1['y']), (p2['x'], p2['y']), color, 4, cv2.LINE_AA)
                cv2.line(img, (p1['x'], p1['y']), (p2['x'], p2['y']), (255, 255, 255), 1, cv2.LINE_AA)

        # Draw key joints
        key_joints = [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
        for idx in key_joints:
            lm = landmarks[idx]
            if lm['visibility'] > 0.4:
                color = green_neon
                if idx in wrong_joints:
                    color = red_neon
                    
                # Glowing outer circle, solid inner
                cv2.circle(img, (lm['x'], lm['y']), 8, color, -1, cv2.LINE_AA)
                cv2.circle(img, (lm['x'], lm['y']), 4, (255, 255, 255), -1, cv2.LINE_AA)

    def get_angles(self, lms):
        """
        Calculates all key angles for exercise counting & posture correction:
        - Left & Right Elbows (Arms)
        - Left & Right Shoulders (Torso to arm)
        - Left & Right Hips (Back to thigh)
        - Left & Right Knees (Thigh to shin)
        """
        if len(lms) < 33:
            return {}
            
        angles = {}
        
        # Helper: coordinates retrieval
        def get_pt(idx):
            return [lms[idx]['x'], lms[idx]['y']]
            
        # Left Arm Angle (Shoulder - Elbow - Wrist)
        angles['left_elbow'] = calculate_angle(get_pt(11), get_pt(13), get_pt(15))
        # Right Arm Angle (Shoulder - Elbow - Wrist)
        angles['right_elbow'] = calculate_angle(get_pt(12), get_pt(14), get_pt(16))
        
        # Left Shoulder Angle (Elbow - Shoulder - Hip)
        angles['left_shoulder'] = calculate_angle(get_pt(13), get_pt(11), get_pt(23))
        # Right Shoulder Angle (Elbow - Shoulder - Hip)
        angles['right_shoulder'] = calculate_angle(get_pt(14), get_pt(12), get_pt(24))
        
        # Left Knee Angle (Hip - Knee - Ankle)
        angles['left_knee'] = calculate_angle(get_pt(23), get_pt(25), get_pt(27))
        # Right Knee Angle (Hip - Knee - Ankle)
        angles['right_knee'] = calculate_angle(get_pt(24), get_pt(26), get_pt(28))
        
        # Left Hip Angle (Shoulder - Hip - Knee)
        angles['left_hip'] = calculate_angle(get_pt(11), get_pt(23), get_pt(25))
        # Right Hip Angle (Shoulder - Hip - Knee)
        angles['right_hip'] = calculate_angle(get_pt(12), get_pt(24), get_pt(26))
        
        # Spine Angle (Neck - Mid Hip line) - Approximate using shoulder-hip angle or ear-shoulder-hip
        # We can calculate shoulder-hip-ankle line verticality
        # Vertical reference point: hip offset vertically
        left_hip = get_pt(23)
        right_hip = get_pt(24)
        mid_hip = [(left_hip[0] + right_hip[0])/2, (left_hip[1] + right_hip[1])/2]
        
        left_shoulder = get_pt(11)
        right_shoulder = get_pt(12)
        mid_shoulder = [(left_shoulder[0] + right_shoulder[0])/2, (left_shoulder[1] + right_shoulder[1])/2]
        
        # Calculate spine angle relative to virtual vertical line
        virtual_vert = [mid_hip[0], mid_hip[1] - 100]
        angles['spine_angle'] = calculate_angle(mid_shoulder, mid_hip, virtual_vert)

        return angles
