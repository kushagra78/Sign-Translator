"""
Real-time gesture prediction and ML model status endpoints.
"""

import cv2
import numpy as np
from flask import Blueprint, current_app, jsonify, request

from app.models.database import get_db_connection
from app.services.auth_service import get_optional_user
from ml.predict import decode_base64_image, get_predictor

predict_bp = Blueprint("predict", __name__, url_prefix="/api")


def _record_recognition_log(
    db_path: str,
    user_id: int | None,
    result: dict,
    mode: str,
) -> None:
    """Persist recognition telemetry to SQLite recognition_logs."""
    label = result.get("predicted_label") or "NONE"
    confidence = float(result.get("confidence") or 0.0)
    hand_detected = 1 if result.get("hand_detected") else 0
    proc_ms = float(result.get("processing_time_ms") or 0.0)

    conn = get_db_connection(db_path)
    try:
        gesture_row = conn.execute(
            "SELECT id FROM gestures WHERE UPPER(label) = UPPER(?)", (label,)
        ).fetchone()
        gesture_id = gesture_row["id"] if gesture_row else None
        conn.execute(
            """
            INSERT INTO recognition_logs (user_id, gesture_id, predicted_label, confidence, hand_detected, processing_time_ms, mode)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, gesture_id, label, confidence, hand_detected, proc_ms, mode),
        )
        conn.commit()
    finally:
        conn.close()


@predict_bp.route("/predict/status", methods=["GET"])
def prediction_status():
    predictor = get_predictor(
        current_app.config["MODEL_PATH"],
        current_app.config["MODEL_META_PATH"],
    )
    return jsonify(predictor.status()), 200


@predict_bp.route("/predict", methods=["POST"])
def predict_gesture():
    predictor = get_predictor(
        current_app.config["MODEL_PATH"],
        current_app.config["MODEL_META_PATH"],
    )
    user = get_optional_user()
    user_id = user["id"] if user else None

    mode = "all"
    log_result = True
    log_context = "translator"
    bgr_image = None
    direct_landmarks = None

    if "image" in request.files:
        file_storage = request.files["image"]
        raw = file_storage.read()
        arr = np.frombuffer(raw, dtype=np.uint8)
        bgr_image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        mode = request.form.get("mode", "all")
        log_result = request.form.get("log", "true").lower() in ("1", "true", "yes")
        log_context = request.form.get("context", "translator")
    else:
        data = request.get_json(silent=True) or {}
        mode = data.get("mode", "all")
        log_result = bool(data.get("log", True))
        log_context = data.get("context", "translator")
        if "landmarks" in data and isinstance(data["landmarks"], list):
            direct_landmarks = data["landmarks"]
            img_w = int(data.get("image_width", 1))
            img_h = int(data.get("image_height", 1))
        elif data.get("image"):
            try:
                bgr_image = decode_base64_image(data["image"])
            except Exception:
                return jsonify({"error": "Invalid base64 image payload."}), 400
        else:
            return jsonify({"error": "Provide an image file, base64 image, or 21 hand landmarks."}), 400

    if direct_landmarks is not None:
        try:
            result = predictor.predict_from_landmarks(
                direct_landmarks,
                image_width=img_w,
                image_height=img_h,
                mode=mode,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
    else:
        if bgr_image is None:
            return jsonify({"error": "Could not decode image frame."}), 400
        result = predictor.predict_from_bgr_image(bgr_image, mode=mode)

    threshold = current_app.config.get("MIN_CONFIDENCE_THRESHOLD", 0.45)
    result["meets_threshold"] = bool(
        result.get("hand_detected") and float(result.get("confidence") or 0.0) >= threshold
    )
    result["threshold"] = threshold

    if log_result and result.get("hand_detected"):
        _record_recognition_log(
            current_app.config["DATABASE_PATH"],
            user_id,
            result,
            log_context,
        )

    return jsonify(result), 200
