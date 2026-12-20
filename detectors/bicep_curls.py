import math
from core.base_exercise import BaseExercise


class BicepCurlDetector(BaseExercise):
    # Angle thresholds and posture tolerances
    UP_THRESHOLD = 50
    DOWN_THRESHOLD = 160
    MIN_VISIBILITY = 0.7
    ELBOW_DRIFT_TOLERANCE = 0.06
    SWING_THRESHOLD = 15

    # MediaPipe Pose landmark indices
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_HIP = 23
    RIGHT_HIP = 24

    def __init__(self):
        super().__init__()
        self._shoulder_x_baseline = None

    def reset(self) -> None:
        self.reps = 0
        self.stage = None
        self._shoulder_x_baseline = None

    def process(self, landmarks) -> dict:
        # Select the arm with higher elbow visibility
        if landmarks[self.LEFT_ELBOW].visibility >= landmarks[self.RIGHT_ELBOW].visibility:
            shoulder_idx, elbow_idx, wrist_idx = self.LEFT_SHOULDER, self.LEFT_ELBOW, self.LEFT_WRIST
        else:
            shoulder_idx, elbow_idx, wrist_idx = self.RIGHT_SHOULDER, self.RIGHT_ELBOW, self.RIGHT_WRIST

        # Compute elbow flexion angle
        elbow_angle = self.calculate_angle(
            self.get_point(landmarks, shoulder_idx),
            self.get_point(landmarks, elbow_idx),
            self.get_point(landmarks, wrist_idx),
        )

        # Ensure required upper-body joints meet visibility threshold
        key_landmarks_visible = all(
            landmarks[idx].visibility > self.MIN_VISIBILITY
            for idx in (shoulder_idx, elbow_idx, wrist_idx)
        )

        # Rep counting state machine (flex < 50° -> "up", extend > 160° -> "down" + 1 rep)
        if key_landmarks_visible:
            if elbow_angle < self.UP_THRESHOLD and self.stage != "up":
                self.stage = "up"
            elif elbow_angle > self.DOWN_THRESHOLD and self.stage == "up":
                self.reps += 1
                self.stage = "down"

        # Check horizontal elbow drift relative to the shoulder
        shoulder_x = landmarks[shoulder_idx].x
        elbow_x = landmarks[elbow_idx].x
        elbow_drift = abs(elbow_x - shoulder_x)

        if elbow_drift <= self.ELBOW_DRIFT_TOLERANCE:
            shoulder_status = "STABLE"
        else:
            shoulder_status = "ELBOW DRIFTING"

        # Calculate torso lean angle from vertical using shoulder and hip midpoints
        shoulder_mid_x = (landmarks[self.LEFT_SHOULDER].x + landmarks[self.RIGHT_SHOULDER].x) / 2
        shoulder_mid_y = (landmarks[self.LEFT_SHOULDER].y + landmarks[self.RIGHT_SHOULDER].y) / 2
        hip_mid_x = (landmarks[self.LEFT_HIP].x + landmarks[self.RIGHT_HIP].x) / 2
        hip_mid_y = (landmarks[self.LEFT_HIP].y + landmarks[self.RIGHT_HIP].y) / 2

        dx = shoulder_mid_x - hip_mid_x
        dy = shoulder_mid_y - hip_mid_y
        torso_angle_from_vertical = self._safe_angle(dx, dy)

        if torso_angle_from_vertical <= self.SWING_THRESHOLD:
            swing_status = "NO SWING"
        else:
            swing_status = "SWINGING"

        # print(
        #     f"BICEP CURL | "
        #     f"Angle: {elbow_angle:.2f} | "
        #     f"Stage: {self.stage} | "
        #     f"Reps: {self.reps} | "
        #     f"Visible: {key_landmarks_visible}"
        # )

        return {
            "reps": self.reps,
            "elbow_angle": int(elbow_angle),
            "shoulder_status": shoulder_status,
            "swing_status": swing_status,
        }

    def _safe_angle(self, dx: float, dy: float) -> float:
        return math.degrees(math.atan2(abs(dx), abs(dy))) if dy != 0 else 0.0