"""
SQLite database connection management, schema initialization, and default seeding.
"""

import sqlite3
from pathlib import Path
from werkzeug.security import generate_password_hash


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
    bio TEXT NOT NULL DEFAULT '',
    preferred_language TEXT NOT NULL DEFAULT 'ASL',
    avatar_color TEXT NOT NULL DEFAULT '#2563EB',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS gestures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT UNIQUE NOT NULL,
    display_text TEXT NOT NULL,
    category TEXT NOT NULL CHECK(category IN ('alphabet', 'number', 'word')),
    sign_type TEXT NOT NULL DEFAULT 'static' CHECK(sign_type IN ('static', 'dynamic_note')),
    language TEXT NOT NULL DEFAULT 'ASL',
    description TEXT NOT NULL,
    hand_instructions TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT 'beginner' CHECK(difficulty IN ('beginner', 'intermediate', 'advanced')),
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS translations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    recognized_sequence TEXT NOT NULL,
    translated_text TEXT NOT NULL,
    average_confidence REAL NOT NULL DEFAULT 0.0,
    sign_count INTEGER NOT NULL DEFAULT 1,
    source_mode TEXT NOT NULL DEFAULT 'live_webcam',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    gesture_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    media_type TEXT NOT NULL DEFAULT 'landmark_guide',
    media_url TEXT NOT NULL DEFAULT '',
    tips TEXT NOT NULL DEFAULT '',
    practice_target_confidence REAL NOT NULL DEFAULT 0.65,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (gesture_id) REFERENCES gestures(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS recognition_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    gesture_id INTEGER,
    predicted_label TEXT NOT NULL,
    confidence REAL NOT NULL DEFAULT 0.0,
    hand_detected INTEGER NOT NULL DEFAULT 1,
    processing_time_ms REAL NOT NULL DEFAULT 0.0,
    mode TEXT NOT NULL DEFAULT 'translator',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (gesture_id) REFERENCES gestures(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_translations_user_created ON translations(user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_logs_created ON recognition_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_logs_label ON recognition_logs(predicted_label);
"""


DEFAULT_GESTURES = [
    # ASL Alphabet (A-Z) - Static Handshape Representations (note: J & Z are canonically motion signs in ASL; static endpoint/frame poses are noted clearly)
    ("A", "A", "alphabet", "static", "ASL alphabet letter A: closed fist with thumb resting alongside the index finger.", "Make a gentle fist with all four fingers curled into the palm and thumb upright against the side of the index finger.", "beginner"),
    ("B", "B", "alphabet", "static", "ASL alphabet letter B: flat open palm with four fingers extended together and thumb tucked across palm.", "Hold all four fingers straight up side by side and fold your thumb across the front of your palm.", "beginner"),
    ("C", "C", "alphabet", "static", "ASL alphabet letter C: curved hand forming a C shape.", "Curve your four fingers and thumb together as if holding a cup to form a clear C shape.", "beginner"),
    ("D", "D", "alphabet", "static", "ASL alphabet letter D: index finger pointing straight up, thumb touching middle/ring/pinky tips.", "Point your index finger upward while touching the tips of your thumb and middle finger together in a circle.", "beginner"),
    ("E", "E", "alphabet", "static", "ASL alphabet letter E: fingers bent inward toward thumb tucked below.", "Curl all four fingertips down so they rest near the top of your tucked thumb.", "beginner"),
    ("F", "F", "alphabet", "static", "ASL alphabet letter F: thumb and index finger form a circle, other three fingers extended.", "Touch the tip of your thumb and index finger to make an OK circle while extending middle, ring, and pinky fingers upward.", "beginner"),
    ("G", "G", "alphabet", "static", "ASL alphabet letter G: index finger and thumb extended horizontally parallel.", "Point your index finger sideways with your thumb parallel beneath it, keeping other fingers curled.", "intermediate"),
    ("H", "H", "alphabet", "static", "ASL alphabet letter H: index and middle fingers extended sideways together.", "Extend your index and middle fingers horizontally side by side while curling ring, pinky, and thumb.", "intermediate"),
    ("I", "I", "alphabet", "static", "ASL alphabet letter I: pinky finger extended straight up, other fingers in fist.", "Make a fist with your thumb across the curled fingers and raise only your pinky finger straight up.", "beginner"),
    ("J", "J", "alphabet", "static", "ASL alphabet letter J (static keyframe pose): pinky extended; note that full ASL J uses a downward J-arc motion.", "Raise your pinky finger like I and tilt slightly inward; full dynamic J traces a J curve in the air.", "intermediate"),
    ("K", "K", "alphabet", "static", "ASL alphabet letter K: index and middle fingers up in a V with thumb tucked between them.", "Raise index and middle fingers in a V shape and place your thumb tip against the base/middle of the middle finger.", "intermediate"),
    ("L", "L", "alphabet", "static", "ASL alphabet letter L: index finger straight up and thumb extended out at 90 degrees.", "Extend your thumb horizontally and index finger vertically to form a clear L shape, curling the remaining three fingers.", "beginner"),
    ("M", "M", "alphabet", "static", "ASL alphabet letter M: thumb tucked under three fingers (index, middle, ring).", "Drape your index, middle, and ring fingers forward over your tucked thumb, with pinky curled beside.", "intermediate"),
    ("N", "N", "alphabet", "static", "ASL alphabet letter N: thumb tucked under two fingers (index and middle).", "Drape your index and middle fingers over your tucked thumb while keeping ring and pinky curled.", "intermediate"),
    ("O", "O", "alphabet", "static", "ASL alphabet letter O: all fingertips curved to meet the thumb tip in an oval.", "Bring all four curved fingertips together to touch the tip of your thumb, forming an O shape.", "beginner"),
    ("P", "P", "alphabet", "static", "ASL alphabet letter P: K-handshape tilted downward.", "Form the K handshape (index forward, middle angled down, thumb between) and angle the wrist downward.", "intermediate"),
    ("Q", "Q", "alphabet", "static", "ASL alphabet letter Q: G-handshape pointing downward.", "Point your index finger and thumb downward together with remaining fingers curled into the palm.", "intermediate"),
    ("R", "R", "alphabet", "static", "ASL alphabet letter R: index and middle fingers crossed upright.", "Cross your middle finger over the back/front of your upright index finger while curling the other fingers.", "intermediate"),
    ("S", "S", "alphabet", "static", "ASL alphabet letter S: closed fist with thumb crossed firmly across the front of curled fingers.", "Make a tight fist and wrap your thumb horizontally across the front of your curled index and middle fingers.", "beginner"),
    ("T", "T", "alphabet", "static", "ASL alphabet letter T: fist with thumb tip peeking between index and middle fingers.", "Curl all fingers into a fist and tuck your thumb upward between your index and middle fingers.", "intermediate"),
    ("U", "U", "alphabet", "static", "ASL alphabet letter U: index and middle fingers extended straight up and pressed together.", "Hold your index and middle fingers upright together without a gap, thumb holding down ring and pinky.", "beginner"),
    ("V", "V", "alphabet", "static", "ASL alphabet letter V: index and middle fingers extended upward and spread in a V.", "Hold your index and middle fingers up in a wide V/peace shape while thumb holds down ring and pinky.", "beginner"),
    ("W", "W", "alphabet", "static", "ASL alphabet letter W: index, middle, and ring fingers extended and spread.", "Raise three fingers (index, middle, ring) spread apart while your thumb holds down your pinky.", "beginner"),
    ("X", "X", "alphabet", "static", "ASL alphabet letter X: index finger bent into a hook shape.", "Make a fist and raise your index finger bent sharply at the middle knuckle like a hook.", "intermediate"),
    ("Y", "Y", "alphabet", "static", "ASL alphabet letter Y: thumb and pinky extended outward (hang-loose shape).", "Extend your thumb and pinky finger outward while curling index, middle, and ring fingers into your palm.", "beginner"),
    ("Z", "Z", "alphabet", "static", "ASL alphabet letter Z (static keyframe pose): index finger extended forward; note that full ASL Z traces a zigzag.", "Point your index finger forward/upward; full dynamic Z draws a Z path in space.", "intermediate"),

    # ASL Numbers (0-9)
    ("0", "0", "number", "static", "ASL number 0: all fingertips meet the thumb in a rounded O shape.", "Curve all fingers together to touch the thumb tip forming a clean zero.", "beginner"),
    ("1", "1", "number", "static", "ASL number 1: index finger raised upright, palm facing forward/inward.", "Extend only your index finger straight up with all other fingers curled into the palm.", "beginner"),
    ("2", "2", "number", "static", "ASL number 2: index and middle fingers extended upward in a V.", "Extend index and middle fingers upward apart, keeping ring, pinky, and thumb folded.", "beginner"),
    ("3", "3", "number", "static", "ASL number 3: thumb, index, and middle fingers extended (distinct from W).", "Extend your thumb, index, and middle fingers outward while curling ring and pinky fingers.", "beginner"),
    ("4", "4", "number", "static", "ASL number 4: four fingers extended straight up and slightly spread, thumb tucked.", "Hold index, middle, ring, and pinky fingers straight up while folding your thumb across your palm.", "beginner"),
    ("5", "5", "number", "static", "ASL number 5: all five fingers open and spread wide.", "Open your entire hand with all four fingers and thumb extended wide apart.", "beginner"),
    ("6", "6", "number", "static", "ASL number 6: pinky tip touches thumb tip while index, middle, and ring fingers extend up.", "Touch the tip of your pinky to your thumb tip while keeping the other three fingers extended upward.", "intermediate"),
    ("7", "7", "number", "static", "ASL number 7: ring finger tip touches thumb tip while index, middle, and pinky extend up.", "Touch your ring fingertip to your thumb tip while extending index, middle, and pinky fingers.", "intermediate"),
    ("8", "8", "number", "static", "ASL number 8: middle finger tip touches thumb tip while index, ring, and pinky extend up.", "Touch your middle fingertip to your thumb tip while keeping index, ring, and pinky fingers extended.", "intermediate"),
    ("9", "9", "number", "static", "ASL number 9: index fingertip touches thumb tip while middle, ring, and pinky extend up (similar to F).", "Touch your index fingertip to your thumb tip and raise your middle, ring, and pinky fingers.", "intermediate"),

    # Practical Common Words / Phrases (clearly distinguishing static poses vs dynamic motion signs)
    ("HELLO", "Hello", "word", "static", "Common greeting static pose: flat open B-hand raised outward.", "Hold an open flat palm with four fingers together and thumb tucked slightly inward.", "beginner"),
    ("YES", "Yes", "word", "static", "Affirmative static pose: closed S-fist held steadily (full ASL adds wrist nod).", "Form a closed fist with thumb across the front of the fingers.", "beginner"),
    ("NO", "No", "word", "static", "Negative static pose: index and middle fingertips pinched onto thumb.", "Extend index and middle fingers together to touch the thumb tip while ring and pinky curl.", "beginner"),
    ("LOVE_YOU", "I Love You", "word", "static", "ASL 'I Love You' (ILY) static sign: thumb, index, and pinky extended simultaneously.", "Extend your thumb, index finger, and pinky finger while folding middle and ring fingers down.", "beginner"),
    ("OK", "OK", "word", "static", "Confirmation static sign: thumb and index tip form a circle with three fingers raised.", "Touch thumb and index fingertips to make a loop and keep the other three fingers upright.", "beginner"),
    ("STOP", "Stop", "word", "static", "Stop gesture static pose: open spread palm facing directly toward the viewer.", "Spread all five fingers open vertically with palm facing directly forward.", "beginner"),
    ("THANK_YOU", "Thank You", "word", "dynamic_note", "Dynamic ASL phrase (reference guide): flat palm moves outward from chin. Full dynamic recognition requires temporal video sequence modeling.", "Start with flat fingertips near your chin and move your hand smoothly forward and down.", "beginner"),
    ("PLEASE", "Please", "word", "dynamic_note", "Dynamic ASL phrase (reference guide): flat palm circles over chest. Full dynamic recognition requires temporal video sequence modeling.", "Place an open flat palm over your chest and move it in a gentle clockwise circle.", "beginner"),
    ("SORRY", "Sorry", "word", "dynamic_note", "Dynamic ASL phrase (reference guide): A-fist circles over chest. Full dynamic recognition requires temporal video sequence modeling.", "Form a closed A-fist and trace a small circle over the center of your chest.", "beginner"),
]


def get_db_connection(db_path: str) -> sqlite3.Connection:
    """Create a SQLite connection with Row factory and foreign key enforcement."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str) -> None:
    """Initialize SQLite schema and seed default users, gestures, and learning resources."""
    conn = get_db_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)

        # Seed default admin and student user if users table is empty or missing these accounts
        default_users = [
            (
                "SignBridge Admin",
                "admin@signbridge.ai",
                generate_password_hash("Admin@123"),
                "admin",
                "System administrator managing ASL vocabulary, learning modules, and recognition metrics.",
                "ASL",
                "#1D4ED8",
            ),
            (
                "Alex Student",
                "student@signbridge.ai",
                generate_password_hash("Student@123"),
                "user",
                "Student practicing American Sign Language fingerspelling and everyday phrases.",
                "ASL",
                "#2563EB",
            ),
        ]
        for full_name, email, pw_hash, role, bio, lang, color in default_users:
            existing = conn.execute(
                "SELECT id FROM users WHERE email = ?", (email,)
            ).fetchone()
            if not existing:
                conn.execute(
                    """
                    INSERT INTO users (full_name, email, password_hash, role, bio, preferred_language, avatar_color)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (full_name, email, pw_hash, role, bio, lang, color),
                )

        # Seed gestures idempotently
        for label, display_text, category, sign_type, description, instructions, difficulty in DEFAULT_GESTURES:
            language = "ASL"
            existing_g = conn.execute(
                "SELECT id FROM gestures WHERE label = ?", (label,)
            ).fetchone()
            if not existing_g:
                cur = conn.execute(
                    """
                    INSERT INTO gestures (label, display_text, category, sign_type, language, description, hand_instructions, difficulty, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (label, display_text, category, sign_type, language, description, instructions, difficulty),
                )
                gesture_id = cur.lastrowid
            else:
                gesture_id = existing_g["id"]

            # Seed corresponding learning resource if none exists for this gesture
            existing_lr = conn.execute(
                "SELECT id FROM learning_resources WHERE gesture_id = ?", (gesture_id,)
            ).fetchone()
            if not existing_lr:
                conn.execute(
                    """
                    INSERT INTO learning_resources (gesture_id, title, description, media_type, media_url, tips, practice_target_confidence)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        gesture_id,
                        f"How to Sign '{display_text}' ({category.title()})",
                        description,
                        "landmark_guide",
                        f"/api/learning/diagram/{label}",
                        instructions,
                        0.60,
                    ),
                )

        conn.commit()
    finally:
        conn.close()
