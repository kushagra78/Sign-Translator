"""
Integration tests for SQLite database schema/seeding, REST API authentication,
gestures, learning resources, translation history, prediction logging, and admin RBAC.
"""

import base64
import zipfile
from pathlib import Path

import cv2
import numpy as np

from app.models.database import get_db_connection

BACKEND_DIR = Path(__file__).resolve().parent.parent
DIGITS_ZIP = BACKEND_DIR / "ml" / "dataset" / "sign_language_digits.zip"


def test_sqlite_schema_and_seeding(app):
    conn = get_db_connection(app.config["DATABASE_PATH"])
    try:
        tables = {
            r["name"]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {
            "users",
            "gestures",
            "translations",
            "learning_resources",
            "recognition_logs",
        }.issubset(tables)

        gesture_count = conn.execute("SELECT COUNT(*) AS c FROM gestures").fetchone()["c"]
        resource_count = conn.execute("SELECT COUNT(*) AS c FROM learning_resources").fetchone()["c"]
        assert gesture_count >= 40
        assert resource_count >= 40
    finally:
        conn.close()


def test_auth_register_login_profile_and_password(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Test",
            "email": "priya@example.com",
            "password": "Password123",
            "preferred_language": "ASL",
        },
    )
    assert reg.status_code == 201
    token = reg.get_json()["token"]
    assert reg.get_json()["user"]["role"] == "user"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Dup",
            "email": "priya@example.com",
            "password": "Password123",
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["user"]["email"] == "priya@example.com"

    upd = client.put(
        "/api/auth/profile",
        headers=headers,
        json={"full_name": "Priya Updated", "bio": "Practicing ASL", "avatar_color": "#1D4ED8"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["user"]["full_name"] == "Priya Updated"

    pw = client.put(
        "/api/auth/password",
        headers=headers,
        json={"current_password": "Password123", "new_password": "NewPassword456"},
    )
    assert pw.status_code == 200

    relogin = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "NewPassword456"},
    )
    assert relogin.status_code == 200


def test_gestures_and_learning_resources_api(client):
    res = client.get("/api/gestures?category=alphabet")
    assert res.status_code == 200
    assert res.get_json()["count"] == 26

    res_num = client.get("/api/gestures?category=number")
    assert res_num.status_code == 200
    assert res_num.get_json()["count"] == 10

    lr = client.get("/api/learning/resources")
    assert lr.status_code == 200
    assert lr.get_json()["count"] >= 40


def test_translations_crud_and_dashboard_summary(client, student_token):
    headers = {"Authorization": f"Bearer {student_token}"}

    created = client.post(
        "/api/translations",
        headers=headers,
        json={
            "translated_text": "HELLO WORLD",
            "recognized_sequence": ["H", "E", "L", "L", "O", "W", "O", "R", "L", "D"],
            "average_confidence": 0.91,
            "sign_count": 10,
        },
    )
    assert created.status_code == 201
    tid = created.get_json()["translation"]["id"]

    listing = client.get("/api/translations?search=HELLO", headers=headers)
    assert listing.status_code == 200
    assert listing.get_json()["count"] == 1

    summary = client.get("/api/dashboard/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.get_json()["totals"]["total_translations"] == 1

    deleted = client.delete(f"/api/translations/{tid}", headers=headers)
    assert deleted.status_code == 200

    after = client.get("/api/translations", headers=headers)
    assert after.get_json()["count"] == 0


def test_predict_endpoint_with_real_image_and_logging(client, student_token):
    headers = {"Authorization": f"Bearer {student_token}"}

    status = client.get("/api/predict/status")
    assert status.status_code == 200
    assert status.get_json()["model_available"] is True

    # Blank frame test
    blank = np.zeros((200, 200, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", blank)
    b64_blank = "data:image/jpeg;base64," + base64.b64encode(buf.tobytes()).decode("ascii")
    res_blank = client.post("/api/predict", headers=headers, json={"image": b64_blank})
    assert res_blank.status_code == 200
    assert res_blank.get_json()["hand_detected"] is False

    # Real ASL digit image test
    if DIGITS_ZIP.exists():
        with zipfile.ZipFile(DIGITS_ZIP, "r") as zf:
            img_name = next(
                m for m in zf.namelist()
                if "/Dataset/4/" in m and m.lower().endswith(".jpg")
            )
            arr = np.frombuffer(zf.read(img_name), dtype=np.uint8)
            bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            upscaled = cv2.resize(bgr, (320, 320), interpolation=cv2.INTER_CUBIC)
            padded = cv2.copyMakeBorder(upscaled, 60, 60, 60, 60, cv2.BORDER_REPLICATE)
            _, enc = cv2.imencode(".jpg", padded)
            b64 = "data:image/jpeg;base64," + base64.b64encode(enc.tobytes()).decode("ascii")

            res = client.post(
                "/api/predict",
                headers=headers,
                json={"image": b64, "mode": "number", "log": True},
            )
            assert res.status_code == 200
            body = res.get_json()
            assert body["hand_detected"] is True
            assert body["predicted_label"] == "4"
            assert len(body["landmarks"]) == 21


def test_admin_rbac_and_crud(client, student_token, admin_token):
    # Student forbidden from admin routes
    forbidden = client.get(
        "/api/admin/stats",
        headers={"Authorization": f"Bearer {student_token}"},
    )
    assert forbidden.status_code == 403

    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    stats = client.get("/api/admin/stats", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.get_json()["overview"]["total_users"] >= 2

    created = client.post(
        "/api/admin/gestures",
        headers=admin_headers,
        json={
            "label": "WATER",
            "display_text": "Water",
            "category": "word",
            "description": "W handshape tapped at chin",
            "hand_instructions": "Form a W and tap index edge lightly near chin.",
        },
    )
    assert created.status_code == 201
    gid = created.get_json()["gesture"]["id"]

    upd = client.put(
        f"/api/admin/gestures/{gid}",
        headers=admin_headers,
        json={"is_active": 0},
    )
    assert upd.status_code == 200
    assert upd.get_json()["gesture"]["is_active"] == 0

    deleted = client.delete(f"/api/admin/gestures/{gid}", headers=admin_headers)
    assert deleted.status_code == 200
