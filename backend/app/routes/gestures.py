"""
Gesture vocabulary and Sign Language Learning Module API endpoints.
"""

from flask import Blueprint, current_app, jsonify, request
from app.models.database import get_db_connection

gestures_bp = Blueprint("gestures", __name__, url_prefix="/api")


@gestures_bp.route("/gestures", methods=["GET"])
def list_gestures():
    category = (request.args.get("category") or "").strip().lower()
    search = (request.args.get("search") or "").strip().lower()
    active_only = request.args.get("active_only", "true").lower() in ("1", "true", "yes")

    query = "SELECT * FROM gestures WHERE 1=1"
    params = []

    if active_only:
        query += " AND is_active = 1"
    if category in ("alphabet", "number", "word"):
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (LOWER(label) LIKE ? OR LOWER(display_text) LIKE ? OR LOWER(description) LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like])

    query += " ORDER BY CASE category WHEN 'alphabet' THEN 1 WHEN 'number' THEN 2 ELSE 3 END, label ASC"

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    finally:
        conn.close()

    return jsonify({"gestures": rows, "count": len(rows)}), 200


@gestures_bp.route("/gestures/<string:label>", methods=["GET"])
def get_gesture(label: str):
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute(
            "SELECT * FROM gestures WHERE UPPER(label) = UPPER(?)", (label,)
        ).fetchone()
    finally:
        conn.close()

    if not row:
        return jsonify({"error": f"Gesture '{label}' not found."}), 404
    return jsonify({"gesture": dict(row)}), 200


@gestures_bp.route("/learning/resources", methods=["GET"])
def list_learning_resources():
    category = (request.args.get("category") or "").strip().lower()
    search = (request.args.get("search") or "").strip().lower()

    query = """
        SELECT
            lr.id AS resource_id,
            lr.title,
            lr.description AS resource_description,
            lr.media_type,
            lr.media_url,
            lr.tips,
            lr.practice_target_confidence,
            g.id AS gesture_id,
            g.label,
            g.display_text,
            g.category,
            g.sign_type,
            g.language,
            g.description,
            g.hand_instructions,
            g.difficulty,
            g.is_active
        FROM learning_resources lr
        JOIN gestures g ON g.id = lr.gesture_id
        WHERE g.is_active = 1
    """
    params = []

    if category in ("alphabet", "number", "word"):
        query += " AND g.category = ?"
        params.append(category)
    if search:
        query += " AND (LOWER(g.label) LIKE ? OR LOWER(g.display_text) LIKE ? OR LOWER(lr.title) LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like])

    query += " ORDER BY CASE g.category WHEN 'alphabet' THEN 1 WHEN 'number' THEN 2 ELSE 3 END, g.label ASC"

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        rows = [dict(r) for r in conn.execute(query, params).fetchall()]
    finally:
        conn.close()

    return jsonify({"resources": rows, "count": len(rows)}), 200
