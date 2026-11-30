"""
Genuine Open-Licensed ASL Dataset Acquisition & Preprocessing Pipeline.

Data Sources:
1. ASL Alphabet (A-Z): AkramOM606/American-Sign-Language-Detection (MIT License)
   - Pre-extracted MediaPipe 21-landmark normalized 42-feature vectors.
2. ASL Digits (0-9): ardamavi/Sign-Language-Digits-Dataset (Apache-2.0 License)
   - Real RGB hand images processed through MediaPipe HandLandmarker and
     normalized identically via `normalize_landmarks`.

Outputs:
- ml/dataset/asl_landmarks_dataset.csv
- ml/dataset/DATASET_INFO.json
"""

import csv
import io
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.services.landmark_service import normalize_landmarks  # noqa: E402

ML_DIR = Path(__file__).resolve().parent
DATASET_DIR = ML_DIR / "dataset"
HAND_LANDMARKER_PATH = ML_DIR / "hand_landmarker.task"

HAND_LANDMARKER_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
)
AKRAM_KEYPOINTS_URL = (
    "https://raw.githubusercontent.com/AkramOM606/"
    "American-Sign-Language-Detection/main/model/keypoint_classifier/keypoint.csv"
)
DIGITS_ZIP_URL = (
    "https://github.com/ardamavi/Sign-Language-Digits-Dataset/"
    "archive/refs/heads/master.zip"
)

ALPHABET_LABELS = [chr(ord("A") + i) for i in range(26)]
FEATURE_COLUMNS = [f"{axis}{i}" for i in range(21) for axis in ("x", "y")]


def ensure_hand_landmarker() -> Path:
    if HAND_LANDMARKER_PATH.exists() and HAND_LANDMARKER_PATH.stat().st_size > 1_000_000:
        return HAND_LANDMARKER_PATH
    print(f"Downloading MediaPipe HandLandmarker model to {HAND_LANDMARKER_PATH}...")
    resp = requests.get(HAND_LANDMARKER_URL, timeout=60)
    resp.raise_for_status()
    HAND_LANDMARKER_PATH.write_bytes(resp.content)
    return HAND_LANDMARKER_PATH


def load_asl_alphabet_landmarks(max_per_class: int = 1200) -> tuple[list[list], Counter]:
    """
    Download and validate the MIT-licensed AkramOM606 ASL Alphabet landmark CSV.
    Caps each class at `max_per_class` to keep class distribution balanced during training.
    """
    raw_cache = DATASET_DIR / "akram_asl_alphabet_raw.csv"
    if not raw_cache.exists():
        print("Downloading MIT-licensed ASL Alphabet landmarks (AkramOM606)...")
        resp = requests.get(AKRAM_KEYPOINTS_URL, timeout=60)
        resp.raise_for_status()
        raw_cache.write_text(resp.text, encoding="utf-8")

    rows: list[list] = []
    counts: Counter = Counter()
    skipped = 0

    with raw_cache.open("r", encoding="utf-8") as f:
        for line in f:
            parts = [p.strip() for p in line.strip().split(",") if p.strip() != ""]
            if len(parts) != 43:
                skipped += 1
                continue
            try:
                class_idx = int(float(parts[0]))
                if not (0 <= class_idx < 26):
                    skipped += 1
                    continue
                label = ALPHABET_LABELS[class_idx]
                if counts[label] >= max_per_class:
                    continue
                coords = [float(v) for v in parts[1:]]
                if any(not np.isfinite(v) for v in coords):
                    skipped += 1
                    continue
                rows.append([label, "alphabet", "AkramOM606/ASL (MIT)"] + coords)
                counts[label] += 1
            except ValueError:
                skipped += 1

    print(
        f"Loaded {sum(counts.values())} ASL Alphabet samples across {len(counts)} classes "
        f"(skipped {skipped} malformed rows)."
    )
    return rows, counts


def extract_asl_digit_landmarks() -> tuple[list[list], Counter]:
    """
    Download Apache-2.0 Sign-Language-Digits-Dataset and extract 21 MediaPipe
    hand landmarks from each real RGB hand image (digits 0-9).
    """
    zip_cache = DATASET_DIR / "sign_language_digits.zip"
    if not zip_cache.exists():
        print("Downloading Apache-2.0 ASL Digits Dataset (ardamavi)...")
        resp = requests.get(DIGITS_ZIP_URL, timeout=90)
        resp.raise_for_status()
        zip_cache.write_bytes(resp.content)

    model_path = ensure_hand_landmarker()
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_path=str(model_path)),
        running_mode=mp.tasks.vision.RunningMode.IMAGE,
        num_hands=1,
        min_hand_detection_confidence=0.25,
    )

    rows: list[list] = []
    counts: Counter = Counter()
    total_images = 0

    with mp.tasks.vision.HandLandmarker.create_from_options(options) as landmarker:
        with zipfile.ZipFile(zip_cache, "r") as zf:
            for member in zf.namelist():
                if "/Dataset/" not in member or not member.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                parts = member.split("/")
                # Expected path: Sign-Language-Digits-Dataset-master/Dataset/<digit>/<file>.JPG
                try:
                    ds_idx = parts.index("Dataset")
                    digit_label = parts[ds_idx + 1]
                except (ValueError, IndexError):
                    continue
                if digit_label not in [str(d) for d in range(10)]:
                    continue

                total_images += 1
                img_bytes = zf.read(member)
                arr = np.frombuffer(img_bytes, dtype=np.uint8)
                bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if bgr is None:
                    continue

                # Upscale 100x100 images with border padding for reliable MediaPipe detection
                upscaled = cv2.resize(bgr, (320, 320), interpolation=cv2.INTER_CUBIC)
                padded = cv2.copyMakeBorder(
                    upscaled, 60, 60, 60, 60, cv2.BORDER_REPLICATE
                )
                rgb = cv2.cvtColor(padded, cv2.COLOR_BGR2RGB)
                mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                result = landmarker.detect(mp_img)

                if not result.hand_landmarks:
                    # Try lightly sharpened image if first pass misses small hand
                    blurred = cv2.GaussianBlur(rgb, (0, 0), 1.5)
                    sharp = cv2.addWeighted(rgb, 1.4, blurred, -0.4, 0)
                    result = landmarker.detect(
                        mp.Image(image_format=mp.ImageFormat.SRGB, data=sharp)
                    )

                if result.hand_landmarks:
                    lm_list = [(lm.x, lm.y) for lm in result.hand_landmarks[0]]
                    h, w = padded.shape[:2]
                    norm_vec = normalize_landmarks(lm_list, image_width=w, image_height=h)
                    rows.append([digit_label, "number", "ardamavi/Digits (Apache-2.0)"] + norm_vec)
                    counts[digit_label] += 1

    print(
        f"Extracted {sum(counts.values())} MediaPipe landmark samples from "
        f"{total_images} ASL Digit images across {len(counts)} digit classes."
    )
    return rows, counts


def build_dataset() -> Path:
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    alpha_rows, alpha_counts = load_asl_alphabet_landmarks(max_per_class=1000)
    digit_rows, digit_counts = extract_asl_digit_landmarks()

    all_rows = alpha_rows + digit_rows
    out_csv = DATASET_DIR / "asl_landmarks_dataset.csv"

    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["label", "category", "source"] + FEATURE_COLUMNS)
        writer.writerows(all_rows)

    info = {
        "dataset_path": str(out_csv),
        "total_samples": len(all_rows),
        "num_classes": len(alpha_counts) + len(digit_counts),
        "alphabet_classes": dict(sorted(alpha_counts.items())),
        "digit_classes": dict(sorted(digit_counts.items())),
        "feature_count": len(FEATURE_COLUMNS),
        "normalization": "Wrist-relative (landmark 0 origin), aspect-preserved, max-abs scaled to [-1, 1]",
        "sources": [
            {
                "name": "AkramOM606/American-Sign-Language-Detection",
                "license": "MIT",
                "scope": "ASL Alphabet A-Z (26 classes)",
                "url": "https://github.com/AkramOM606/American-Sign-Language-Detection",
            },
            {
                "name": "ardamavi/Sign-Language-Digits-Dataset",
                "license": "Apache-2.0",
                "scope": "ASL Digits 0-9 (10 classes), landmarks extracted via MediaPipe HandLandmarker",
                "url": "https://github.com/ardamavi/Sign-Language-Digits-Dataset",
            },
        ],
        "scope_note": (
            "Covers static American Sign Language (ASL) fingerspelling A-Z and digits 0-9. "
            "Dynamic ASL signs involving motion trajectories (e.g., J, Z motion arcs and "
            "dynamic conversational phrases) require temporal video sequence modeling."
        ),
    }
    info_path = DATASET_DIR / "DATASET_INFO.json"
    info_path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"Dataset saved to {out_csv} ({len(all_rows)} samples). Info written to {info_path}.")
    return out_csv


if __name__ == "__main__":
    build_dataset()
