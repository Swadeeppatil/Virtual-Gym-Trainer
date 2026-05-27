import cv2
import numpy as np

def calculate_angle(a, b, c):
    """
    Calculates the angle between three points a, b, c, where b is the vertex.
    Returns the angle in degrees (0 - 180).
    """
    a = np.array(a)  # First point [x, y]
    b = np.array(b)  # Mid point [x, y] (vertex)
    c = np.array(c)  # End point [x, y]

    # Vector representations
    ba = a - b
    bc = c - b

    # Cosine formula
    cosine_angle = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
    angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
    
    # Convert to degrees
    angle_deg = np.degrees(angle)
    return angle_deg

class EMAFilter:
    """
    Exponential Moving Average filter for smoothing coordinates/angles.
    Formula: smoothed = alpha * current + (1 - alpha) * previous
    """
    def __init__(self, alpha=0.3):
        self.alpha = alpha
        self.value = None

    def filter(self, new_val):
        if self.value is None:
            self.value = new_val
        else:
            if isinstance(new_val, (list, tuple, np.ndarray)):
                self.value = self.alpha * np.array(new_val) + (1 - self.alpha) * np.array(self.value)
            else:
                self.value = self.alpha * new_val + (1 - self.alpha) * self.value
        return self.value

def draw_hud_card(img, text_lines, x, y, width, height, bg_color=(20, 20, 20), text_color=(255, 255, 255), border_color=(0, 255, 0)):
    """
    Draws a stylized, glassmorphic HUD card with a header border on the OpenCV frame.
    """
    overlay = img.copy()
    
    # Draw background box
    cv2.rectangle(overlay, (x, y), (x + width, y + height), bg_color, -1)
    
    # Alpha blend to make it glassmorphic (semi-transparent)
    alpha = 0.7
    cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
    
    # Draw border outline
    cv2.rectangle(img, (x, y), (x + width, y + height), border_color, 2)
    
    # Draw text lines
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.5
    thickness = 1
    line_height = 20
    
    for i, line in enumerate(text_lines):
        text_y = y + 25 + (i * line_height)
        if text_y < y + height:
            cv2.putText(img, line, (x + 15, text_y), font, font_scale, text_color, thickness, cv2.LINE_AA)

def draw_glow_line(img, pt1, pt2, color, thickness=3):
    """
    Draws a line with a slight neon glow effect.
    """
    cv2.line(img, pt1, pt2, color, thickness + 4, cv2.LINE_AA)
    cv2.line(img, pt1, pt2, (255, 255, 255), thickness, cv2.LINE_AA)

def draw_hud_gauge(img, center, radius, percentage, label, color=(0, 255, 0)):
    """
    Draws a round gauges/dial for showing reps progress, range of motion or calorie burn.
    """
    cx, cy = center
    # Draw background arc
    cv2.circle(img, (cx, cy), radius, (50, 50, 50), 4, cv2.LINE_AA)
    
    # Calculate end angle
    end_angle = int(360 * percentage)
    
    # Draw progress arc (drawn clock-wise starting from -90 degrees, i.e., 12 o'clock)
    axes = (radius, radius)
    cv2.ellipse(img, (cx, cy), axes, -90, 0, end_angle, color, 4, cv2.LINE_AA)
    
    # Center text
    font = cv2.FONT_HERSHEY_SIMPLEX
    val_text = f"{int(percentage * 100)}%"
    cv2.putText(img, val_text, (cx - 18, cy + 5), font, 0.4, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(img, label, (cx - 20, cy + radius + 15), font, 0.4, color, 1, cv2.LINE_AA)
