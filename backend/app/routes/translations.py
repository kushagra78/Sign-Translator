"""
Translation history and user dashboard summary endpoints.
"""

import json
from flask import Blueprint, current_app, g, jsonify, request

from app.models.database import get_db_connection
from app.services.auth_service import token_required
from ml.predict import get_predictor

translations_bp = Blueprint("translations", __name__, url_prefix="/api")


@translations_bp.route("/translations", methods=["GET"])
@token_required
def list_translations():
    search = (request.args.get("search") or "").strip().lower()
    limit = min(max(int(request.args.get("limit", 50)), 1), 200)

    query = "SELECT * FROM translations WHERE user_id = ?"
    params: list = [g.current_user["id"]]

    if search:
        query += " AND (LOWER(translated_text) LIKE ? OR LOWER(recognized_sequence) LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like])

    query += " ORDER BY created_at DESC, id DESC LIMIT ?"
    params.append(limit)

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    finally:
        conn.close()

    return jsonify({"translations": rows, "count": len(rows)}), 200


@translations_bp.route("/translations", methods=["POST"])
@token_required
def create_translation():
    data = request.get_json(silent=True) or {}
    translated_text = (data.get("translated_text") or "").strip()
    recognized_sequence = data.get("recognized_sequence")
    average_confidence = float(data.get("average_confidence") or 0.0)
    source_mode = (data.get("source_mode") or "live_webcam").strip()

    if not translated_text:
        return jsonify({"error": "Translated text cannot be empty."}), 400

    if isinstance(recognized_sequence, list):
        sign_count = int(data.get("sign_count") or len(recognized_sequence) or 1)
        seq_str = json.dumps(recognized_sequence)
    else:
        seq_str = str(recognized_sequence or translated_text)
        tokens = [t for t in seq_str.replace(",", " ").split() if t]
        sign_count = int(data.get("sign_count") or max(len(tokens), 1))

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        cur = conn.execute(
            """
            INSERT INTO translations (user_id, recognized_sequence, translated_text, average_confidence, sign_count, source_mode)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                g.current_user["id"],
                seq_str,
                translated_text,
                round(average_confidence, 4),
                sign_count,
                source_mode,
            ),
        )
        conn.commit()
        row = dict(
            conn.execute("SELECT * FROM translations WHERE id = ?", (cur.lastrowid,)).fetchone()
        )
    finally:
        conn.close()

    return jsonify({"message": "Translation saved to history.", "translation": row}), 201


@translations_bp.route("/translations/<int:translation_id>", methods=["DELETE"])
@token_required
def delete_translation(translation_id: int):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute("SELECT * FROM translations WHERE id = ?", (translation_id,)).fetchone()
        if not row:
            return jsonify({"error": "Translation entry not found."}), 404
        if row["user_id"] != g.current_user["id"] and g.current_user.get("role") != "admin":
            return jsonify({"error": "Unauthorized to delete this translation."}), 403
        conn.execute("DELETE FROM translations WHERE id = ?", (translation_id,))
        conn.commit()
    finally:
        conn.close()

    return jsonify({"message": "Translation deleted."}), 200


@translations_bp.route("/translations", methods=["DELETE"])
@token_required
def clear_translations():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        cur = conn.execute("DELETE FROM translations WHERE user_id = ?", (g.current_user["id"],))
        conn.commit()
        deleted = cur.rowcount
    finally:
        conn.close()

    return jsonify({"message": f"Cleared {deleted} translation(s).", "deleted": deleted}), 200


@translations_bp.route("/dashboard/summary", methods=["GET"])
@token_required
def dashboard_summary():
    user_id = g.current_user["id"]
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        totals = dict(
            conn.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM translations WHERE user_id = ?) AS total_translations,
                    (SELECT COALESCE(SUM(sign_count), 0) FROM translations WHERE user_id = ?) AS total_translated_signs,
                    (SELECT COUNT(*) FROM recognition_logs WHERE user_id = ? AND hand_detected = 1) AS total_recognized_signs,
                    (SELECT COALESCE(AVG(confidence), 0.0) FROM recognition_logs WHERE user_id = ? AND hand_detected = 1) AS average_confidence,
                    (SELECT COUNT(*) FROM gestures WHERE is_active = 1) AS active_vocabulary_count
                """,
                (user_id, user_id, user_id, user_id),
            ).fetchone()
        )
        recent_translations = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM translations WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 5",
                (user_id,),
            ).fetchall()
        ]
        category_counts = [
            dict(r)
            for r in conn.execute(
                "SELECT category, COUNT(*) AS count FROM gestures WHERE is_active = 1 GROUP BY category"
            ).fetchall()
        ]
    finally:
        conn.close()

    predictor = get_predictor(
        current_app.config["MODEL_PATH"],
        current_app.config["MODEL_META_PATH"],
    )
    status = predictor.status()

    return jsonify(
        {
            "totals": totals,
            "recent_translations": recent_translations,
            "vocabulary_breakdown": category_counts,
            "recognition_status": status,
        }
    ), 200
