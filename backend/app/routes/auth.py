"""
Authentication and user profile management API endpoints.
"""

import re
from flask import Blueprint, current_app, g, jsonify, request

from app.models.database import get_db_connection
from app.services.auth_service import (
    create_access_token,
    hash_password,
    token_required,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _serialize_user(user_row: dict) -> dict:
    return {
        "id": user_row["id"],
        "full_name": user_row["full_name"],
        "email": user_row["email"],
        "role": user_row["role"],
        "bio": user_row.get("bio", ""),
        "preferred_language": user_row.get("preferred_language", "ASL"),
        "avatar_color": user_row.get("avatar_color", "#2563EB"),
        "created_at": user_row.get("created_at"),
        "updated_at": user_row.get("updated_at"),
    }


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    preferred_language = (data.get("preferred_language") or "ASL").strip() or "ASL"

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not EMAIL_REGEX.match(email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            return jsonify({"error": "An account with this email already exists."}), 409

        pw_hash = hash_password(password)
        cur = conn.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, preferred_language)
            VALUES (?, ?, ?, 'user', ?)
            """,
            (full_name, email, pw_hash, preferred_language),
        )
        conn.commit()
        user_id = cur.lastrowid
        user = dict(
            conn.execute(
                "SELECT id, full_name, email, role, bio, preferred_language, avatar_color, created_at, updated_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        )
    finally:
        conn.close()

    token = create_access_token(
        user["id"],
        user["email"],
        user["role"],
        current_app.config["SECRET_KEY"],
        current_app.config["JWT_EXPIRY_HOURS"],
    )
    return jsonify({"message": "Registration successful.", "token": token, "user": _serialize_user(user)}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    finally:
        conn.close()

    if not row or not verify_password(row["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    user = dict(row)
    token = create_access_token(
        user["id"],
        user["email"],
        user["role"],
        current_app.config["SECRET_KEY"],
        current_app.config["JWT_EXPIRY_HOURS"],
    )
    return jsonify({"message": "Login successful.", "token": token, "user": _serialize_user(user)}), 200


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    # Stateless JWT logout; client clears token cleanly and logs event.
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.route("/me", methods=["GET"])
@token_required
def get_profile():
    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        stats = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM translations WHERE user_id = ?) AS total_translations,
                (SELECT COALESCE(SUM(sign_count), 0) FROM translations WHERE user_id = ?) AS total_signs_translated,
                (SELECT COUNT(*) FROM recognition_logs WHERE user_id = ? AND hand_detected = 1) AS total_recognitions
            """,
            (g.current_user["id"], g.current_user["id"], g.current_user["id"]),
        ).fetchone()
    finally:
        conn.close()

    return jsonify(
        {
            "user": _serialize_user(g.current_user),
            "stats": dict(stats) if stats else {},
        }
    ), 200


@auth_bp.route("/profile", methods=["PUT"])
@token_required
def update_profile():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or g.current_user["full_name"]).strip()
    bio = (data.get("bio") if data.get("bio") is not None else g.current_user.get("bio", "")).strip()
    preferred_language = (
        data.get("preferred_language") or g.current_user.get("preferred_language", "ASL")
    ).strip()
    avatar_color = (
        data.get("avatar_color") or g.current_user.get("avatar_color", "#2563EB")
    ).strip()

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        conn.execute(
            """
            UPDATE users
            SET full_name = ?, bio = ?, preferred_language = ?, avatar_color = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (full_name, bio, preferred_language, avatar_color, g.current_user["id"]),
        )
        conn.commit()
        updated = dict(
            conn.execute(
                "SELECT id, full_name, email, role, bio, preferred_language, avatar_color, created_at, updated_at FROM users WHERE id = ?",
                (g.current_user["id"],),
            ).fetchone()
        )
    finally:
        conn.close()

    return jsonify({"message": "Profile updated.", "user": _serialize_user(updated)}), 200


@auth_bp.route("/password", methods=["PUT"])
@token_required
def change_password():
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if len(new_password) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400

    conn = get_db_connection(current_app.config["DATABASE_PATH"])
    try:
        row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (g.current_user["id"],)).fetchone()
        if not row or not verify_password(row["password_hash"], current_password):
            return jsonify({"error": "Current password is incorrect."}), 401

        conn.execute(
            "UPDATE users SET password_hash = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (hash_password(new_password), g.current_user["id"]),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"message": "Password updated successfully."}), 200
