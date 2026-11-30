"""
Administrator endpoints: application analytics, vocabulary CRUD,
learning resource management, and recognition performance monitoring.
"""

import json
from pathlib import Path
from flask import Blueprint, current_app, jsonify, request

from app.models.database import get_db_connection
from app.services.auth_service import admin_required
from ml.predict import get_predictor

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


@admin_bp.route("/stats", methods=["GET"])
@admin_required
def admin_stats():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        overview = dict(
            conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM users) AS total_users,
                    (SELECT COUNT(*) FROM gestures WHERE is_active = 1) AS active_gestures,
                    (SELECT COUNT(*) FROM gestures) AS total_gestures,
                    (SELECT COUNT(*) FROM learning_resources) AS total_resources,
                    (SELECT COUNT(*) FROM translations) AS total_translations,
                    (SELECT COUNT(*) FROM recognition_logs) AS total_recognition_logs,
                    (SELECT COUNT(*) FROM recognition_logs WHERE hand_detected = 1) AS successful_detections,
                    (SELECT COALESCE(AVG(confidence), 0.0) FROM recognition_logs WHERE hand_detected = 1) AS avg_confidence,
                    (SELECT COALESCE(AVG(processing_time_ms), 0.0) FROM recognition_logs WHERE hand_detected = 1) AS avg_latency_ms
                """
            ).fetchone()
        )

        top_signs = [
            dict(r)
            for r in conn.execute(
                """
                SELECT predicted_label AS label, COUNT(*) AS count, ROUND(AVG(confidence) * 100, 1) AS avg_confidence_pct
                FROM recognition_logs
                WHERE hand_detected = 1 AND predicted_label != 'NONE'
                GROUP BY predicted_label
                ORDER BY count DESC
                LIMIT 10
                """
            ).fetchall()
        ]

        category_distribution = [
            dict(r)
            for r in conn.execute(
                """
                SELECT category, COUNT(*) AS count, SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_count
                FROM gestures
                GROUP BY category
                """
            ).fetchall()
        ]

        daily_activity = [
            dict(r)
            for r in conn.execute(
                """
                SELECT DATE(created_at) AS date,
                       COUNT(*) AS recognitions,
                       ROUND(AVG(confidence) * 100, 1) AS avg_confidence_pct
                FROM recognition_logs
                WHERE hand_detected = 1
                GROUP BY DATE(created_at)
                ORDER BY date DESC
                LIMIT 14
                """
            ).fetchall()
        ]
        daily_activity.reverse()

        recent_users = [
            dict(r)
            for r in conn.execute(
                "SELECT id, full_name, email, role, preferred_language, created_at FROM users ORDER BY created_at DESC LIMIT 10"
            ).fetchall()
        ]
    finally:
        conn.close()

    predictor = get_predictor(
        current_app.config["MODEL_PATH"],
        current_app.config["MODEL_META_PATH"],
    )
    dataset_info_path = Path(current_app.config["DATASET_DIR"]) / "DATASET_INFO.json"
    dataset_info = {}
    if dataset_info_path.exists():
        try:
            dataset_info = json.loads(dataset_info_path.read_text(encoding="utf-8"))
        except Exception:
            dataset_info = {}

    return jsonify(
        {
            "overview": overview,
            "top_signs": top_signs,
            "category_distribution": category_distribution,
            "daily_activity": daily_activity,
            "recent_users": recent_users,
            "model_status": predictor.status(),
            "dataset_info": dataset_info,
        }
    ), 200


@admin_bp.route("/gestures", methods=["GET"])
@admin_required
def admin_list_gestures():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM gestures ORDER BY CASE category WHEN 'alphabet' THEN 1 WHEN 'number' THEN 2 ELSE 3 END, label ASC"
            ).fetchall()
        ]
    finally:
        conn.close()
    return jsonify({"gestures": rows}), 200


@admin_bp.route("/gestures", methods=["POST"])
@admin_required
def admin_create_gesture():
    data = request.get_json(silent=True) or {}
    label = (data.get("label") or "").strip().upper().replace(" ", "_")
    display_text = (data.get("display_text") or label).strip()
    category = (data.get("category") or "word").strip().lower()
    sign_type = (data.get("sign_type") or "static").strip()
    description = (data.get("description") or "").strip()
    hand_instructions = (data.get("hand_instructions") or "").strip()
    difficulty = (data.get("difficulty") or "beginner").strip().lower()

    if not label or not description or not hand_instructions:
        return jsonify({"error": "Label, description, and hand instructions are required."}), 400
    if category not in ("alphabet", "number", "word"):
        return jsonify({"error": "Category must be alphabet, number, or word."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        if conn.execute("SELECT id FROM gestures WHERE UPPER(label) = ?", (label,)).fetchone():
            return jsonify({"error": f"Gesture '{label}' already exists."}), 409
        cur = conn.execute(
            """
            INSERT INTO gestures (label, display_text, category, sign_type, language, description, hand_instructions, difficulty, is_active)
            VALUES (?, ?, ?, ?, 'ASL', ?, ?, ?, 1)
            """,
            (label, display_text, category, sign_type, description, hand_instructions, difficulty),
        )
        gesture_id = cur.lastrowid
        conn.execute(
            """
            INSERT INTO learning_resources (gesture_id, title, description, media_type, media_url, tips, practice_target_confidence)
            VALUES (?, ?, ?, 'landmark_guide', ?, ?, 0.60)
            """,
            (gesture_id, f"How to Sign '{display_text}'", description, f"/api/learning/diagram/{label}", hand_instructions),
        )
        conn.commit()
        created = dict(conn.execute("SELECT * FROM gestures WHERE id = ?", (gesture_id,)).fetchone())
    finally:
        conn.close()

    return jsonify({"message": "Gesture created.", "gesture": created}), 201


@admin_bp.route("/gestures/<int:gesture_id>", methods=["PUT"])
@admin_required
def admin_update_gesture(gesture_id: int):
    data = request.get_json(silent=True) or {}
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute("SELECT * FROM gestures WHERE id = ?", (gesture_id,)).fetchone()
        if not row:
            return jsonify({"error": "Gesture not found."}), 404
        existing = dict(row)
        conn.execute(
            """
            UPDATE gestures
            SET display_text = ?, category = ?, sign_type = ?, description = ?, hand_instructions = ?, difficulty = ?, is_active = ?
            WHERE id = ?
            """,
            (
                (data.get("display_text") or existing["display_text"]).strip(),
                (data.get("category") or existing["category"]).strip().lower(),
                (data.get("sign_type") or existing["sign_type"]).strip(),
                (data.get("description") or existing["description"]).strip(),
                (data.get("hand_instructions") or existing["hand_instructions"]).strip(),
                (data.get("difficulty") or existing["difficulty"]).strip().lower(),
                1 if data.get("is_active", existing["is_active"]) else 0,
                gesture_id,
            ),
        )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM gestures WHERE id = ?", (gesture_id,)).fetchone())
    finally:
        conn.close()

    return jsonify({"message": "Gesture updated.", "gesture": updated}), 200


@admin_bp.route("/gestures/<int:gesture_id>", methods=["DELETE"])
@admin_required
def admin_delete_gesture(gesture_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        cur = conn.execute("DELETE FROM gestures WHERE id = ?", (gesture_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Gesture not found."}), 404
    finally:
        conn.close()
    return jsonify({"message": "Gesture deleted."}), 200


@admin_bp.route("/resources", methods=["GET"])
@admin_required
def admin_list_resources():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT lr.*, g.label AS gesture_label, g.display_text AS gesture_display_text, g.category
                FROM learning_resources lr
                JOIN gestures g ON g.id = lr.gesture_id
                ORDER BY lr.id DESC
                """
            ).fetchall()
        ]
    finally:
        conn.close()
    return jsonify({"resources": rows}), 200


@admin_bp.route("/resources", methods=["POST"])
@admin_required
def admin_create_resource():
    data = request.get_json(silent=True) or {}
    gesture_id = data.get("gesture_id")
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    media_type = (data.get("media_type") or "landmark_guide").strip()
    media_url = (data.get("media_url") or "").strip()
    tips = (data.get("tips") or "").strip()
    target_conf = float(data.get("practice_target_confidence") or 0.65)

    if not gesture_id or not title or not description:
        return jsonify({"error": "gesture_id, title, and description are required."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        if not conn.execute("SELECT id FROM gestures WHERE id = ?", (gesture_id,)).fetchone():
            return jsonify({"error": "Referenced gesture does not exist."}), 404
        cur = conn.execute(
            """
            INSERT INTO learning_resources (gesture_id, title, description, media_type, media_url, tips, practice_target_confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (gesture_id, title, description, media_type, media_url, tips, target_conf),
        )
        conn.commit()
        created = dict(
            conn.execute("SELECT * FROM learning_resources WHERE id = ?", (cur.lastrowid,)).fetchone()
        )
    finally:
        conn.close()

    return jsonify({"message": "Learning resource created.", "resource": created}), 201


@admin_bp.route("/resources/<int:resource_id>", methods=["PUT"])
@admin_required
def admin_update_resource(resource_id: int):
    data = request.get_json(silent=True) or {}
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute("SELECT * FROM learning_resources WHERE id = ?", (resource_id,)).fetchone()
        if not row:
            return jsonify({"error": "Learning resource not found."}), 404
        existing = dict(row)
        conn.execute(
            """
            UPDATE learning_resources
            SET title = ?, description = ?, media_type = ?, media_url = ?, tips = ?, practice_target_confidence = ?
            WHERE id = ?
            """,
            (
                (data.get("title") or existing["title"]).strip(),
                (data.get("description") or existing["description"]).strip(),
                (data.get("media_type") or existing["media_type"]).strip(),
                (data.get("media_url") if data.get("media_url") is not None else existing["media_url"]).strip(),
                (data.get("tips") if data.get("tips") is not None else existing["tips"]).strip(),
                float(data.get("practice_target_confidence") or existing["practice_target_confidence"]),
                resource_id,
            ),
        )
        conn.commit()
        updated = dict(conn.execute("SELECT * FROM learning_resources WHERE id = ?", (resource_id,)).fetchone())
    finally:
        conn.close()
    return jsonify({"message": "Learning resource updated.", "resource": updated}), 200


@admin_bp.route("/resources/<int:resource_id>", methods=["DELETE"])
@admin_required
def admin_delete_resource(resource_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        cur = conn.execute("DELETE FROM learning_resources WHERE id = ?", (resource_id,))
        conn.commit()
        if cur.rowcount == 0:
            return jsonify({"error": "Learning resource not found."}), 404
    finally:
        conn.close()
    return jsonify({"message": "Learning resource deleted."}), 200


@admin_bp.route("/logs", methods=["GET"])
@admin_required
def admin_recognition_logs():
    limit = min(max(int(request.args.get("limit", 50)), 1), 200)
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT rl.*, u.email AS user_email, u.full_name AS user_name
                FROM recognition_logs rl
                LEFT JOIN users u ON u.id = rl.user_id
                ORDER BY rl.created_at DESC, rl.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        ]
    finally:
        conn.close()
    return jsonify({"logs": rows}), 200
