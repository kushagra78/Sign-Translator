"""
Optional interactive webcam landmark collector to augment the ASL dataset
with user-recorded samples for custom gestures or words.

Usage:
    python ml/collect_custom_landmarks.py --label HELLO --samples 100
"""

import argparse
import csv
import sys
from pathlib import Path

import cv2
import mediapipe as mp

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.services.landmark_service import normalize_landmarks  # noqa: E402

ML_DIR = Path(__file__).resolve().parent
HAND_LANDMARKER_PATH = ML_DIR / "hand_landmarker.task"
DATASET_CSV = ML_DIR / "dataset" / "asl_landmarks_dataset.csv"


def collect(label: str, category: str, target_samples: int) -> None:
    if not HAND_LANDMARKER_PATH.exists():
        raise FileNotFoundError("hand_landmarker.task missing. Run ml/prepare_dataset.py first.")

    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(HAND_LANDMARKER_PATH)),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.55,
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Could not access local webcam (device 0).")

    collected = 0
    recording = False

    with mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker:
        with DATASET_CSV.open("a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            print(f"Press SPACE to toggle recording for '{label}'. Press Q to quit.")
            while cap.isOpened() and collected < target_samples:
                ok, frame = cap.read()
                if not ok:
                    break
                frame = cv2.flip(frame, 1)
                h, w = frame.shape[:2]
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                res = landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))

                if res.hand_landmarks:
                    lms = [(lm.x, lm.y) for lm in res.hand_landmarks[0]]
                    for x, y in lms:
                        cv2.circle(frame, (int(x * w), int(y * h)), 4, (37, 99, 235), -1)
                    if recording:
                        vec = normalize_landmarks(lms, image_width=w, image_height=h)
                        writer.writerow([label.upper(), category, "custom_webcam"] + vec)
                        collected += 1

                status = "RECORDING" if recording else "PAUSED (SPACE)"
                cv2.putText(
                    frame,
                    f"Label: {label} | {collected}/{target_samples} | {status}",
                    (12, 32),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.75,
                    (37, 99, 235),
                    2,
                )
                cv2.imshow("SignBridge AI - Landmark Collector", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord(" "):
                    recording = not recording

    cap.release()
    cv2.destroyAllWindows()
    print(f"Collected {collected} samples for '{label}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True, help="Gesture label, e.g., A or HELLO")
    parser.add_argument("--category", default="alphabet", choices=["alphabet", "number", "word"])
    parser.add_argument("--samples", type=int, default=100)
    args = parser.parse_args()
    collect(args.label, args.category, args.samples)
