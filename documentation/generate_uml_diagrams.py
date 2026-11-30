"""
Generates all 6 required UML Diagrams (PNG) for SignBridge AI in documentation/UML_Diagrams/.
"""

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parent / ".mpl_cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch

OUT_DIR = Path(__file__).resolve().parent / "UML_Diagrams"
OUT_DIR.mkdir(parents=True, exist_ok=True)

BLUE_DARK = "#1E3A8A"
BLUE_MAIN = "#2563EB"
BLUE_LIGHT = "#EFF6FF"
BORDER = "#93C5FD"
SLATE_DARK = "#0F172A"
SLATE_MED = "#475569"
BG = "#FFFFFF"


def new_canvas(title: str, subtitle: str, w: float = 13, h: float = 8.5):
    fig, ax = plt.subplots(figsize=(w, h), facecolor=BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")
    ax.text(50, 96.5, title, ha="center", va="top", fontsize=16, fontweight="bold", color=BLUE_DARK)
    ax.text(50, 93.0, subtitle, ha="center", va="top", fontsize=10, color=SLATE_MED)
    return fig, ax


def draw_box(ax, x, y, w, h, title, lines=None, header_bg=BLUE_MAIN, fill=BLUE_LIGHT, border=BLUE_MAIN, radius=1.2):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.3,rounding_size={radius}",
        facecolor=fill, edgecolor=border, linewidth=1.6,
    )
    ax.add_patch(box)
    if lines:
        hh = min(4.2, h * 0.28)
        hdr = FancyBboxPatch(
            (x, y + h - hh), w, hh,
            boxstyle=f"round,pad=0.3,rounding_size={radius}",
            facecolor=header_bg, edgecolor=border, linewidth=1.2,
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hh / 2, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color="white")
        body_y = y + h - hh - 1.6
        step = (h - hh - 2.0) / max(len(lines), 1)
        for i, line in enumerate(lines):
            ax.text(x + 1.2, body_y - i * step, line, ha="left", va="top", fontsize=8, color=SLATE_DARK)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=SLATE_DARK)


def draw_arrow(ax, x1, y1, x2, y2, label="", dashed=False, color=SLATE_MED):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>", mutation_scale=13,
        linewidth=1.4, linestyle="--" if dashed else "-", color=color,
    )
    ax.add_patch(arr)
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my + 1.2, label, ha="center", va="bottom", fontsize=7.8, color=BLUE_DARK,
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.85))


def draw_actor(ax, cx, cy, label):
    head = Circle((cx, cy + 4.0), 1.6, facecolor=BLUE_LIGHT, edgecolor=BLUE_DARK, linewidth=1.6)
    ax.add_patch(head)
    ax.plot([cx, cx], [cy + 2.4, cy - 1.2], color=BLUE_DARK, lw=1.6)
    ax.plot([cx - 2.2, cx + 2.2], [cy + 1.2, cy + 1.2], color=BLUE_DARK, lw=1.6)
    ax.plot([cx, cx - 1.8], [cy - 1.2, cy - 4.2], color=BLUE_DARK, lw=1.6)
    ax.plot([cx, cx + 1.8], [cy - 1.2, cy - 4.2], color=BLUE_DARK, lw=1.6)
    ax.text(cx, cy - 6.0, label, ha="center", va="top", fontsize=9, fontweight="bold", color=SLATE_DARK)


def make_use_case():
    fig, ax = new_canvas("UML Use Case Diagram — SignBridge AI", "System Boundary, Actors, and Core Functional Use Cases")
    boundary = FancyBboxPatch((22, 8), 56, 80, boxstyle="round,pad=0.5,rounding_size=2", facecolor="#F8FAFC", edgecolor=BLUE_MAIN, linewidth=2)
    ax.add_patch(boundary)
    ax.text(50, 86, "SignBridge AI Web Application", ha="center", va="top", fontsize=11, fontweight="bold", color=BLUE_MAIN)

    draw_actor(ax, 10, 66, "Student /\nDeaf User")
    draw_actor(ax, 10, 28, "Administrator")
    draw_actor(ax, 90, 48, "MediaPipe &\nWeb Speech")

    use_cases = [
        (50, 77, "Register / Login / Profile"),
        (50, 66, "Capture Webcam & Recognize Sign"),
        (50, 55, "Compose & Copy Translated Text"),
        (50, 44, "Convert Text to Speech (TTS)"),
        (50, 33, "Practice in Sign Learning Module"),
        (50, 22, "View & Delete Translation History"),
        (50, 12, "Manage Vocabulary, Resources & Logs"),
    ]
    for cx, cy, txt in use_cases:
        oval = FancyBboxPatch((cx - 18, cy - 3.3), 36, 6.6, boxstyle="round,pad=0.2,rounding_size=3.2", facecolor="white", edgecolor=BLUE_MAIN, linewidth=1.4)
        ax.add_patch(oval)
        ax.text(cx, cy, txt, ha="center", va="center", fontsize=8.8, fontweight="semibold", color=SLATE_DARK)

    for cy in [77, 66, 55, 44, 33, 22]:
        ax.plot([13, 32], [66, cy], color=SLATE_MED, lw=1.1)
    ax.plot([13, 32], [28, 77], color=SLATE_MED, lw=1.0, ls="--")
    ax.plot([13, 32], [28, 12], color=BLUE_DARK, lw=1.3)
    ax.plot([87, 68], [48, 66], color=SLATE_MED, lw=1.1)
    ax.plot([87, 68], [48, 44], color=SLATE_MED, lw=1.1)

    fig.savefig(OUT_DIR / "01_Use_Case_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_class():
    fig, ax = new_canvas("UML Class Diagram — SignBridge AI", "Database Entities, Backend Services, and ML Inference Classes")
    draw_box(ax, 4, 58, 27, 28, "User", [
        "+ id: int (PK)",
        "+ full_name: str",
        "+ email: str (Unique)",
        "+ password_hash: str",
        "+ role: 'user' | 'admin'",
        "+ preferred_language: str",
        "+ verify_password()",
    ])
    draw_box(ax, 36.5, 58, 27, 28, "Translation", [
        "+ id: int (PK)",
        "+ user_id: int (FK -> User)",
        "+ recognized_sequence: JSON",
        "+ translated_text: str",
        "+ average_confidence: float",
        "+ sign_count: int",
        "+ created_at: datetime",
    ])
    draw_box(ax, 69, 58, 27, 28, "Gesture", [
        "+ id: int (PK)",
        "+ label: str (Unique)",
        "+ display_text: str",
        "+ category: alphabet|number|word",
        "+ sign_type: static|dynamic_note",
        "+ hand_instructions: str",
        "+ is_active: bool",
    ])
    draw_box(ax, 69, 14, 27, 28, "LearningResource", [
        "+ id: int (PK)",
        "+ gesture_id: int (FK -> Gesture)",
        "+ title: str",
        "+ description: str",
        "+ tips: str",
        "+ practice_target_conf: float",
    ])
    draw_box(ax, 36.5, 14, 27, 28, "RecognitionLog", [
        "+ id: int (PK)",
        "+ user_id: int (FK, nullable)",
        "+ gesture_id: int (FK, nullable)",
        "+ predicted_label: str",
        "+ confidence: float",
        "+ processing_time_ms: float",
    ])
    draw_box(ax, 4, 14, 27, 28, "GesturePredictor", [
        "- model: RandomForestClassifier",
        "- landmarker: HandLandmarker",
        "+ model_available: bool",
        "+ predict_from_bgr_image()",
        "+ predict_from_landmarks()",
        "+ status(): dict",
    ], header_bg=BLUE_DARK)

    draw_arrow(ax, 31, 72, 36.5, 72, "1  ->  0..*")
    draw_arrow(ax, 82.5, 58, 82.5, 42, "1  ->  0..*")
    draw_arrow(ax, 69, 64, 63.5, 36, "1 -> 0..*")
    draw_arrow(ax, 17.5, 58, 36.5, 34, "1 -> 0..*")
    draw_arrow(ax, 31, 28, 36.5, 28, "logs")

    fig.savefig(OUT_DIR / "02_Class_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_activity():
    fig, ax = new_canvas("UML Activity Diagram — Real-Time Recognition", "End-to-End Frame Processing, Classification, and Output Workflow")
    nodes = [
        (50, 84, 24, 6, "Start Live Translator & Camera"),
        (50, 72, 28, 6, "Capture Webcam Frame (240ms)"),
        (50, 60, 32, 6, "MediaPipe HandLandmarker Detects Hand"),
        (50, 47, 28, 6, "21 Landmarks Found?"),
        (20, 47, 22, 6, "Show 'No Hand Detected'"),
        (50, 34, 34, 6, "Normalize Coordinates (Wrist-Relative)"),
        (50, 22, 34, 6, "Random Forest Predicts Sign + Confidence"),
        (50, 10, 40, 6, "Display Text / Auto-Append / Speak / Save SQLite"),
    ]
    for i, (cx, cy, w, h, label) in enumerate(nodes):
        fill = "#FEF3C7" if i == 3 else ("#FEE2E2" if i == 4 else BLUE_LIGHT)
        border = "#D97706" if i == 3 else ("#DC2626" if i == 4 else BLUE_MAIN)
        draw_box(ax, cx - w / 2, cy - h / 2, w, h, label, fill=fill, border=border)

    draw_arrow(ax, 50, 81, 50, 75)
    draw_arrow(ax, 50, 69, 50, 63)
    draw_arrow(ax, 50, 57, 50, 50)
    draw_arrow(ax, 36, 47, 31, 47, "No")
    draw_arrow(ax, 20, 50, 36, 72, "Next frame", dashed=True)
    draw_arrow(ax, 50, 44, 50, 37, "Yes")
    draw_arrow(ax, 50, 31, 50, 25)
    draw_arrow(ax, 50, 19, 50, 13)

    fig.savefig(OUT_DIR / "03_Activity_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_sequence():
    fig, ax = new_canvas("UML Sequence Diagram — Live Sign Translation", "Interaction Across Browser, Flask API, MediaPipe, ML Model, and SQLite")
    lifelines = [
        (10, "User"),
        (28, "React UI"),
        (48, "Flask API"),
        (68, "MediaPipe + RF"),
        (88, "SQLite DB"),
    ]
    for lx, title in lifelines:
        draw_box(ax, lx - 7.5, 82, 15, 6, title, fill=BLUE_LIGHT, border=BLUE_DARK if lx == 48 else BLUE_MAIN)
        ax.plot([lx, lx], [82, 12], color=SLATE_MED, ls="--", lw=1.2)

    msgs = [
        (10, 28, 74, "1. Click Start Camera"),
        (28, 48, 66, "2. POST /api/predict (frame)"),
        (48, 68, 58, "3. Extract 21 Landmarks & Normalize"),
        (68, 48, 50, "4. Predicted Sign + Confidence + Landmarks"),
        (48, 88, 42, "5. INSERT recognition_logs"),
        (48, 28, 34, "6. JSON Response (landmarks, label, score)"),
        (28, 10, 26, "7. Render Skeleton + Text / Web Speech"),
        (28, 48, 18, "8. POST /api/translations (Save History)"),
        (48, 88, 13, "9. INSERT translations"),
    ]
    for x1, x2, y, label in msgs:
        draw_arrow(ax, x1, y, x2, y, label, dashed=(x1 > x2), color=BLUE_DARK if x1 < x2 else SLATE_MED)

    fig.savefig(OUT_DIR / "04_Sequence_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_component():
    fig, ax = new_canvas("UML Component Diagram — SignBridge AI", "Modular Separation of Presentation, API, ML Pipeline, and Persistence")
    draw_box(ax, 4, 52, 26, 33, "<<component>>\nReact Frontend SPA", [
        "• Pages (9 Routes)",
        "• MediaDevices Webcam",
        "• Landmark Canvas Overlay",
        "• Web Speech Synthesis",
        "• Recharts Analytics",
    ])
    draw_box(ax, 37, 52, 26, 33, "<<component>>\nFlask REST Backend", [
        "• Auth Blueprint (JWT)",
        "• Predict Blueprint",
        "• Gestures & Learning BP",
        "• Translations History BP",
        "• Admin RBAC Blueprint",
    ])
    draw_box(ax, 70, 52, 26, 33, "<<component>>\nML Recognition Engine", [
        "• OpenCV Frame Decoder",
        "• MediaPipe HandLandmarker",
        "• Landmark Normalizer (42D)",
        "• Random Forest (.pkl)",
        "• Static Word Pose Matcher",
    ], header_bg=BLUE_DARK)
    draw_box(ax, 37, 12, 26, 26, "<<database>>\nSQLite Storage", [
        "• users",
        "• gestures",
        "• translations",
        "• learning_resources",
        "• recognition_logs",
    ])

    draw_arrow(ax, 30, 68, 37, 68, "REST / JSON")
    draw_arrow(ax, 63, 68, 70, 68, "Python Call")
    draw_arrow(ax, 50, 52, 50, 38, "SQLite3")

    fig.savefig(OUT_DIR / "05_Component_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def make_deployment():
    fig, ax = new_canvas("UML Deployment Diagram — Production Architecture", "HTTPS Browser Client, Vercel Frontend Hosting, and Persistent Flask Server")
    draw_box(ax, 4, 34, 24, 38, "<<device>>\nUser Browser (Win/Mac)", [
        "• React 18 SPA Bundle",
        "• HTTPS Camera Access",
        "• Web Speech TTS Engine",
        "• LocalStorage JWT",
    ])
    draw_box(ax, 37, 54, 26, 26, "<<cloud node>>\nVercel Edge CDN", [
        "• Static Vite Build (dist/)",
        "• Automatic TLS / HTTPS",
        "• SPA Rewrite Routing",
    ])
    draw_box(ax, 70, 26, 26, 54, "<<persistent host>>\nRender / Railway / VPS", [
        "• Gunicorn + Flask App",
        "• MediaPipe HandLandmarker",
        "• gesture_model.pkl (40MB)",
        "• Persistent Disk Volume:",
        "  signbridge.db (SQLite)",
    ], header_bg=BLUE_DARK)

    draw_arrow(ax, 28, 64, 37, 64, "HTTPS")
    draw_arrow(ax, 28, 44, 70, 44, "HTTPS REST /api/*")
    draw_arrow(ax, 63, 62, 70, 62, "CORS Origin", dashed=True)

    fig.savefig(OUT_DIR / "06_Deployment_Diagram.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_use_case()
    make_class()
    make_activity()
    make_sequence()
    make_component()
    make_deployment()
    print(f"Generated 6 UML diagrams in {OUT_DIR}")
