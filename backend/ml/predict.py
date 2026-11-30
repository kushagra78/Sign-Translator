"""
Real-time ASL hand gesture inference module using MediaPipe HandLandmarker
and a Joblib-serialized Scikit-learn Random Forest classifier.
"""

import base64
import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import cv2
import joblib
import mediapipe as mp
import numpy as np

from app.services.landmark_service import (
    classify_static_word_pose,
    normalize_landmarks,
)

ML_DIR = Path(__file__).resolve().parent
DEFAULT_HAND_LANDMARKER = ML_DIR / "hand_landmarker.task"

WORD_DISPLAY_MAP = {
    "HELLO": "Hello",
    "YES": "Yes",
    "NO": "No",
    "LOVE_YOU": "I Love You",
    "OK": "OK",
    "STOP": "Stop",
}


class GesturePredictor:
    """Encapsulates MediaPipe hand detection and Scikit-learn gesture classification."""

    def __init__(self, model_path: str, meta_path: str):
        self.model_path = Path(model_path)
        self.meta_path = Path(meta_path)
        self._lock = threading.Lock()
        self._bundle: Optional[Dict[str, Any]] = None
        self._metadata: Dict[str, Any] = {}
        self._landmarker: Optional[mp.tasks.vision.HandLandmarker] = None
        self._load_error: Optional[str] = None
        self.reload()

    def reload(self) -> None:
        """Load or reload the trained Joblib model bundle and metadata."""
        with self._lock:
            self._bundle = None
            self._load_error = None
            if self.model_path.exists():
                try:
                    loaded = joblib.load(self.model_path)
                    if isinstance(loaded, dict) and "model" in loaded:
                        self._bundle = loaded
                    else:
                        self._bundle = {
                            "model": loaded,
                            "classes": list(getattr(loaded, "classes_", [])),
                        }
                except Exception as exc:
                    self._load_error = f"Failed to load gesture model: {exc}"
            else:
                self._load_error = (
                    f"Trained model file not found at '{self.model_path}'. "
                    "Run 'python ml/train_model.py' to train and generate gesture_model.pkl."
                )

            if self.meta_path.exists():
                try:
                    self._metadata = json.loads(self.meta_path.read_text(encoding="utf-8"))
                except Exception:
                    self._metadata = {}

    def _get_landmarker(self) -> Optional[mp.tasks.vision.HandLandmarker]:
        if self._landmarker is not None:
            return self._landmarker
        if not DEFAULT_HAND_LANDMARKER.exists():
            return None
        with self._lock:
            if self._landmarker is None:
                options = mp.tasks.vision.HandLandmarkerOptions(
                    base_options=mp.tasks.BaseOptions(
                        model_asset_path=str(DEFAULT_HAND_LANDMARKER)
                    ),
                    running_mode=mp.tasks.vision.RunningMode.IMAGE,
                    num_hands=1,
                    min_hand_detection_confidence=0.45,
                    min_hand_presence_confidence=0.45,
                    min_tracking_confidence=0.45,
                )
                self._landmarker = mp.tasks.vision.HandLandmarker.create_from_options(options)
        return self._landmarker

    @property
    def model_available(self) -> bool:
        return self._bundle is not None

    def status(self) -> Dict[str, Any]:
        """Return model readiness, supported classes, and evaluation metrics."""
        classes = list(self._bundle.get("classes", [])) if self._bundle else []
        return {
            "model_available": self.model_available,
            "landmarker_available": DEFAULT_HAND_LANDMARKER.exists(),
            "status_text": "Ready" if self.model_available else "Model Unavailable (Fallback)",
            "error": self._load_error,
            "model_type": self._metadata.get("model_name", "RandomForestClassifier"),
            "supported_classes": classes,
            "num_classes": len(classes),
            "metrics": self._metadata.get("metrics", {}),
            "trained_at": self._metadata.get("trained_at"),
            "scope_note": (
                "Supports static ASL alphabet (A-Z), ASL digits (0-9), and selected static emblem poses. "
                "Dynamic signs requiring motion trajectories are documented separately."
            ),
        }

    def predict_from_landmarks(
        self,
        landmarks: Sequence[Sequence[float]],
        image_width: int = 1,
        image_height: int = 1,
        mode: str = "all",
    ) -> Dict[str, Any]:
        """Classify a single 21-point hand landmark sequence."""
        start = time.perf_counter()
        mode = (mode or "all").lower()

        if mode == "word":
            word_match = classify_static_word_pose(landmarks)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            if not word_match:
                return {
                    "hand_detected": True,
                    "model_available": self.model_available,
                    "predicted_label": None,
                    "display_text": "Uncertain Pose",
                    "confidence": 0.0,
                    "top_predictions": [],
                    "processing_time_ms": elapsed_ms,
                    "mode": mode,
                }
            label, conf = word_match
            display = WORD_DISPLAY_MAP.get(label, label)
            return {
                "hand_detected": True,
                "model_available": self.model_available,
                "predicted_label": label,
                "display_text": display,
                "confidence": round(float(conf), 4),
                "top_predictions": [
                    {"label": label, "display_text": display, "confidence": round(float(conf), 4)}
                ],
                "processing_time_ms": elapsed_ms,
                "mode": mode,
            }

        if not self.model_available or self._bundle is None:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return {
                "hand_detected": True,
                "model_available": False,
                "predicted_label": None,
                "display_text": None,
                "confidence": 0.0,
                "top_predictions": [],
                "processing_time_ms": elapsed_ms,
                "fallback_message": self._load_error or "ML model unavailable.",
                "mode": mode,
            }

        features = np.asarray(
            normalize_landmarks(landmarks, image_width=image_width, image_height=image_height),
            dtype=np.float32,
        ).reshape(1, -1)

        model = self._bundle["model"]
        classes = list(self._bundle.get("classes") or getattr(model, "classes_", []))
        probs = model.predict_proba(features)[0]

        # Optional category filtering so overlapping ASL shapes (e.g., 2 vs V, 0 vs O) stay unambiguous
        allowed_indices = []
        for idx, cls_name in enumerate(classes):
            if mode == "alphabet" and cls_name.isalpha() and len(cls_name) == 1:
                allowed_indices.append(idx)
            elif mode == "number" and cls_name.isdigit():
                allowed_indices.append(idx)
            elif mode not in ("alphabet", "number"):
                allowed_indices.append(idx)

        if not allowed_indices:
            allowed_indices = list(range(len(classes)))

        filtered_probs = np.array([probs[i] for i in allowed_indices], dtype=np.float64)
        total = float(filtered_probs.sum())
        if total > 0:
            filtered_probs = filtered_probs / total

        ranked = sorted(
            zip([classes[i] for i in allowed_indices], filtered_probs),
            key=lambda item: item[1],
            reverse=True,
        )
        best_label, best_conf = ranked[0]
        top_predictions = [
            {
                "label": str(lbl),
                "display_text": WORD_DISPLAY_MAP.get(str(lbl), str(lbl)),
                "confidence": round(float(score), 4),
            }
            for lbl, score in ranked[:3]
        ]

        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return {
            "hand_detected": True,
            "model_available": True,
            "predicted_label": str(best_label),
            "display_text": WORD_DISPLAY_MAP.get(str(best_label), str(best_label)),
            "confidence": round(float(best_conf), 4),
            "top_predictions": top_predictions,
            "processing_time_ms": elapsed_ms,
            "mode": mode,
        }

    def predict_from_bgr_image(
        self,
        bgr_image: np.ndarray,
        mode: str = "all",
    ) -> Dict[str, Any]:
        """Run MediaPipe HandLandmarker on an OpenCV BGR image and classify the detected hand."""
        start = time.perf_counter()
        if bgr_image is None or bgr_image.size == 0:
            return {
                "hand_detected": False,
                "model_available": self.model_available,
                "predicted_label": None,
                "display_text": None,
                "confidence": 0.0,
                "landmarks": [],
                "top_predictions": [],
                "processing_time_ms": 0.0,
                "error": "Empty or unreadable image frame.",
            }

        landmarker = self._get_landmarker()
        if landmarker is None:
            return {
                "hand_detected": False,
                "model_available": self.model_available,
                "predicted_label": None,
                "display_text": None,
                "confidence": 0.0,
                "landmarks": [],
                "top_predictions": [],
                "processing_time_ms": 0.0,
                "error": (
                    f"MediaPipe hand_landmarker.task not found at '{DEFAULT_HAND_LANDMARKER}'. "
                    "Run 'python ml/prepare_dataset.py' to download it."
                ),
            }

        h, w = bgr_image.shape[:2]
        rgb = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        detection = landmarker.detect(mp_image)

        if not detection.hand_landmarks:
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            return {
                "hand_detected": False,
                "model_available": self.model_available,
                "predicted_label": None,
                "display_text": None,
                "confidence": 0.0,
                "landmarks": [],
                "top_predictions": [],
                "processing_time_ms": elapsed_ms,
                "message": "No hand detected in frame. Ensure good lighting and center your hand.",
            }

        hand_lms = detection.hand_landmarks[0]
        raw_pts = [(lm.x, lm.y, lm.z) for lm in hand_lms]
        pred = self.predict_from_landmarks(
            raw_pts,
            image_width=w,
            image_height=h,
            mode=mode,
        )
        pred["landmarks"] = [
            {"x": round(float(lm.x), 5), "y": round(float(lm.y), 5), "z": round(float(lm.z), 5)}
            for lm in hand_lms
        ]
        pred["processing_time_ms"] = round((time.perf_counter() - start) * 1000.0, 2)
        return pred


def decode_base64_image(image_data: str) -> Optional[np.ndarray]:
    """Decode a base64 data URL or raw base64 string into an OpenCV BGR ndarray."""
    if not image_data:
        return None
    if "," in image_data:
        image_data = image_data.split(",", 1)[1]
    raw = base64.b64decode(image_data)
    arr = np.frombuffer(raw, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


_PREDICTOR_CACHE: Dict[str, GesturePredictor] = {}
_CACHE_LOCK = threading.Lock()


def get_predictor(model_path: str, meta_path: str) -> GesturePredictor:
    """Return a cached GesturePredictor instance keyed by model path."""
    key = f"{model_path}|{meta_path}"
    with _CACHE_LOCK:
        predictor = _PREDICTOR_CACHE.get(key)
        if predictor is None:
            predictor = GesturePredictor(model_path=model_path, meta_path=meta_path)
            _PREDICTOR_CACHE[key] = predictor
        return predictor
