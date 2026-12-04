"""
Fall Detection Mini Project
Uses MediaPipe Pose landmarks and OpenCV webcam input.

Output states:
    NORMAL
    POSSIBLE_FALL

This is an educational prototype, not a certified safety or medical system.
"""

import math
import time
from collections import deque

import cv2
import mediapipe as mp


class FallDetector:
    """Rule-based fall detector using shoulder and hip pose landmarks."""

    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_HIP = 23
    RIGHT_HIP = 24

    def __init__(
        self,
        required_frames=5,
        horizontal_angle=30.0,
        upright_angle=55.0,
        transition_seconds=1.5,
        min_visibility=0.5,
        reset_upright_frames=10,
    ):
        self.history = deque(maxlen=required_frames)
        self.horizontal_angle = horizontal_angle
        self.upright_angle = upright_angle
        self.transition_seconds = transition_seconds
        self.min_visibility = min_visibility
        self.reset_upright_frames = reset_upright_frames

        self.last_upright_time = None
        self.upright_frames = 0
        self.fall_latched = False

    @staticmethod
    def _midpoint(point_a, point_b):
        return (
            (point_a[0] + point_b[0]) / 2.0,
            (point_a[1] + point_b[1]) / 2.0,
        )

    def update(self, landmarks):
        """
        Process one frame of MediaPipe pose landmarks.
        Returns (status, torso_angle).

        MediaPipe landmark indices:
        11/12 = left/right shoulder, 23/24 = left/right hip.
        """
        required_indices = (
            self.LEFT_SHOULDER,
            self.RIGHT_SHOULDER,
            self.LEFT_HIP,
            self.RIGHT_HIP,
        )

        # Ignore frames where any required landmark is poorly detected.
        for index in required_indices:
            if landmarks[index].visibility < self.min_visibility:
                self.history.clear()
                return self.get_status(), None

        left_shoulder = (
            landmarks[self.LEFT_SHOULDER].x,
            landmarks[self.LEFT_SHOULDER].y,
        )
        right_shoulder = (
            landmarks[self.RIGHT_SHOULDER].x,
            landmarks[self.RIGHT_SHOULDER].y,
        )
        left_hip = (
            landmarks[self.LEFT_HIP].x,
            landmarks[self.LEFT_HIP].y,
        )
        right_hip = (
            landmarks[self.RIGHT_HIP].x,
            landmarks[self.RIGHT_HIP].y,
        )

        shoulder_mid = self._midpoint(left_shoulder, right_shoulder)
        hip_mid = self._midpoint(left_hip, right_hip)

        dx = hip_mid[0] - shoulder_mid[0]
        dy = hip_mid[1] - shoulder_mid[1]

        if math.hypot(dx, dy) < 0.05:
            self.history.clear()
            return self.get_status(), None

        # 90 degrees means upright; 0 degrees means nearly horizontal.
        torso_angle = math.degrees(math.atan2(abs(dy), abs(dx)))
        now = time.monotonic()

        if torso_angle >= self.upright_angle:
            self.last_upright_time = now
            self.upright_frames += 1
        else:
            self.upright_frames = 0

        # A horizontal posture counts only if it followed an upright posture
        # recently. This helps avoid flagging someone who was already lying down.
        recent_upright_to_horizontal_change = (
            torso_angle <= self.horizontal_angle
            and self.last_upright_time is not None
            and (now - self.last_upright_time) <= self.transition_seconds
        )

        self.history.append(recent_upright_to_horizontal_change)

        # Require several consecutive qualifying frames.
        if len(self.history) == self.history.maxlen and all(self.history):
            self.fall_latched = True

        # Clear the alert after the person has returned upright for several frames.
        if self.upright_frames >= self.reset_upright_frames:
            self.fall_latched = False
            self.history.clear()

        return self.get_status(), torso_angle

    def get_status(self):
        return "POSSIBLE_FALL" if self.fall_latched else "NORMAL"


def main():
    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils

    detector = FallDetector()
    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        print("ERROR: Could not open webcam. Check that your camera is connected.")
        return

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print("Fall detection started. Press Q to quit.")

    try:
        with mp_pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        ) as pose:

            while True:
                success, frame = camera.read()
                if not success:
                    print("ERROR: Could not read a frame from the webcam.")
                    break

                # Mirror the webcam image for a natural preview.
                frame = cv2.flip(frame, 1)
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = pose.process(rgb_frame)

                angle_text = "Torso angle: --"

                if results.pose_landmarks:
                    mp_drawing.draw_landmarks(
                        frame,
                        results.pose_landmarks,
                        mp_pose.POSE_CONNECTIONS,
                    )
                    status, angle = detector.update(
                        results.pose_landmarks.landmark
                    )
                    if angle is not None:
                        angle_text = f"Torso angle: {angle:.1f} degrees"
                else:
                    # Keep an existing alert latched until the person stands upright.
                    detector.history.clear()
                    status = detector.get_status()

                if status == "POSSIBLE_FALL":
                    text_color = (0, 0, 255)  # Red
                else:
                    text_color = (0, 200, 0)  # Green

                cv2.putText(
                    frame,
                    f"Status: {status}",
                    (20, 45),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    text_color,
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    angle_text,
                    (20, 82),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.65,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    "Press Q to quit",
                    (20, 118),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )

                cv2.imshow("Fall Detection System", frame)

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
