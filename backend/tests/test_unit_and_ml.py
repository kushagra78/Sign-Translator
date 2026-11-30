"""
Unit tests for landmark normalization, static pose geometry, auth tokens,
and real ML model / MediaPipe HandLandmarker inference & evaluation metrics.
"""

import json
import zipfile
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pytest

from app.services.auth_service import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.services.landmark_service import (
    classify_static_word_pose,
    normalize_landmarks,
)
from ml.predict import GesturePredictor

BACKEND_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BACKEND_DIR / "ml" / "gesture_model.pkl"
META_PATH = BACKEND_DIR / "ml" / "model_metadata.json"
DATASET_CSV = BACKEND_DIR / "ml" / "dataset" / "asl_landmarks_dataset.csv"
DIGITS_ZIP = BACKEND_DIR / "ml" / "dataset" / "sign_language_digits.zip"


def test_normalize_landmarks_translation_and_scale_invariance():
    base = [(0.1 + i * 0.01, 0.2 + i * 0.02) for i in range(21)]
    shifted = [(x + 0.35, y - 0.12) for (x, y) in base]
    scaled = [(x * 2.5, y * 2.5) for (x, y) in base]

    v1 = normalize_landmarks(base, image_width=640, image_height=480)
    v2 = normalize_landmarks(shifted, image_width=640, image_height=480)
    v3 = normalize_landmarks(scaled, image_width=640, image_height=480)

    assert len(v1) == 42
    assert v1[0] == 0.0 and v1[1] == 0.0
    assert np.allclose(v1, v2, atol=1e-5)
    assert np.allclose(v1, v3, atol=1e-5)
    assert max(abs(x) for x in v1) == pytest.approx(1.0, rel=1e-5)


def test_normalize_landmarks_rejects_invalid_count():
    with pytest.raises(ValueError):
        normalize_landmarks([(0.0, 0.0)] * 10)


def test_static_word_pose_ily_detection():
    # Construct synthetic 21-landmark hand in ILY pose (thumb + index + pinky extended)
    pts = [(0.5, 0.8)] * 21
    pts[9] = (0.5, 0.5)   # middle MCP -> palm scale = 0.3
    pts[17] = (0.4, 0.55) # pinky MCP
    pts[4] = (0.75, 0.55) # thumb far out
    pts[6] = (0.58, 0.45)
    pts[8] = (0.58, 0.20) # index extended
    pts[10] = (0.50, 0.45)
    pts[12] = (0.50, 0.62) # middle curled
    pts[14] = (0.45, 0.48)
    pts[16] = (0.45, 0.64) # ring curled
    pts[18] = (0.40, 0.50)
    pts[20] = (0.36, 0.22) # pinky extended

    match = classify_static_word_pose(pts)
    assert match is not None
    assert match[0] == "LOVE_YOU"
    assert match[1] >= 0.85


def test_password_hashing_and_jwt_tokens():
    hashed = hash_password("MySecret@123")
    assert hashed != "MySecret@123"
    assert verify_password(hashed, "MySecret@123")
    assert not verify_password(hashed, "WrongPassword")

    token = create_access_token(7, "user@test.com", "user", "test-secret", expiry_hours=1)
    payload = decode_access_token(token, "test-secret")
    assert payload is not None
    assert payload["sub"] == 7
    assert payload["role"] == "user"
    assert decode_access_token(token, "wrong-secret") is None
    assert decode_access_token("tampered.token.value", "test-secret") is None


def test_model_evaluation_metrics_and_artifact_present():
    assert MODEL_PATH.exists(), "gesture_model.pkl should be generated"
    assert META_PATH.exists(), "model_metadata.json should be generated"

    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    assert meta["num_classes"] == 36
    assert meta["metrics"]["accuracy"] >= 0.85
    assert meta["metrics"]["precision_macro"] >= 0.85
    assert meta["metrics"]["recall_macro"] >= 0.85
    assert meta["metrics"]["f1_macro"] >= 0.85


def test_predictor_real_dataset_sample_and_image_inference():
    predictor = GesturePredictor(str(MODEL_PATH), str(META_PATH))
    assert predictor.model_available is True

    # Test real landmark vector from dataset CSV
    df = pd.read_csv(DATASET_CSV)
    sample_row = df[df["label"] == "A"].iloc[0]
    feature_pts = [(sample_row[f"x{i}"], sample_row[f"y{i}"]) for i in range(21)]
    res = predictor.predict_from_landmarks(feature_pts, mode="alphabet")
    assert res["predicted_label"] == "A"
    assert res["confidence"] >= 0.70

    # Test blank frame returns hand_detected=False gracefully
    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    blank_res = predictor.predict_from_bgr_image(blank)
    assert blank_res["hand_detected"] is False
    assert blank_res["predicted_label"] is None

    # Test real image frame from Apache-2.0 ASL Digits dataset through MediaPipe + Random Forest
    if DIGITS_ZIP.exists():
        with zipfile.ZipFile(DIGITS_ZIP, "r") as zf:
            img_name = next(
                m for m in zf.namelist()
                if "/Dataset/5/" in m and m.lower().endswith(".jpg")
            )
            arr = np.frombuffer(zf.read(img_name), dtype=np.uint8)
            bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            upscaled = cv2.resize(bgr, (320, 320), interpolation=cv2.INTER_CUBIC)
            padded = cv2.copyMakeBorder(upscaled, 60, 60, 60, 60, cv2.BORDER_REPLICATE)
            img_res = predictor.predict_from_bgr_image(padded, mode="number")
            assert img_res["hand_detected"] is True
            assert len(img_res["landmarks"]) == 21
            assert img_res["predicted_label"] == "5"


def test_predictor_fallback_when_model_missing(tmp_path):
    missing_model = tmp_path / "nonexistent_model.pkl"
    missing_meta = tmp_path / "nonexistent_meta.json"
    predictor = GesturePredictor(str(missing_model), str(missing_meta))
    assert predictor.model_available is False
    status = predictor.status()
    assert status["status_text"] == "Model Unavailable (Fallback)"
    pts = [(0.1 + i * 0.01, 0.1 + i * 0.01) for i in range(21)]
    res = predictor.predict_from_landmarks(pts, mode="all")
    assert res["model_available"] is False
    assert "fallback_message" in res
