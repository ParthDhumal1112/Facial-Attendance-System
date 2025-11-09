# utils/liveness.py
from typing import Tuple, List, Dict
import numpy as np
import time

def ear(eye_pts: List[Tuple[int,int]]) -> float:
    # 6 landmark points around each eye (face_recognition)
    A = np.linalg.norm(np.array(eye_pts[1]) - np.array(eye_pts[5]))
    B = np.linalg.norm(np.array(eye_pts[2]) - np.array(eye_pts[4]))
    C = np.linalg.norm(np.array(eye_pts[0]) - np.array(eye_pts[3]))
    return (A + B) / (2.0 * C + 1e-6)

class BlinkLiveness:
    """
    Robust blink detector:
      - Considered a blink when EAR < ear_thresh for >= consec_frames, then rises above the threshold.
      - After one blink, liveness is "OK" for cooldown_sec (no need to keep blinking each frame).
      - Returns (is_live, ear_avg) on update().
    """
    def __init__(self, ear_thresh: float = 0.23, consec_frames: int = 2, require_blink: bool = True, cooldown_sec: float = 3.0):
        self.ear_thresh     = ear_thresh
        self.consec_frames  = consec_frames
        self.require_blink  = require_blink
        self.cooldown_sec   = cooldown_sec

        self.closed_count   = 0
        self.live_until_ts  = 0.0  # timestamp until which we consider face "live"

    def update(self, landmarks: Dict) -> Tuple[bool, float]:
        # Handle missing landmarks gracefully
        if not landmarks or ('left_eye' not in landmarks) or ('right_eye' not in landmarks):
            # If blink required, not live; otherwise live by default
            return (not self.require_blink, 0.0)

        ear_left = ear(landmarks['left_eye'])
        ear_right = ear(landmarks['right_eye'])
        ear_avg = (ear_left + ear_right) / 2.0

        now = time.time()

        # Already live within cooldown window?
        if now < self.live_until_ts:
            return (True, ear_avg)

        # Not currently live; watch for a blink pattern
        if ear_avg < self.ear_thresh:
            self.closed_count += 1
        else:
            # Transition from closed streak to open => blink event
            if self.closed_count >= self.consec_frames:
                self.live_until_ts = now + self.cooldown_sec
                self.closed_count = 0
                return (True, ear_avg)
            self.closed_count = 0

        if not self.require_blink:
            return (True, ear_avg)

        return (False, ear_avg)

    def reset(self):
        self.closed_count = 0
        self.live_until_ts = 0.0
