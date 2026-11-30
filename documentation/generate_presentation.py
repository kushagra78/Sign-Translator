"""
Generates a 14-slide professional PowerPoint presentation (documentation/Presentation.pptx)
using python-pptx in a clean blue-and-white visual theme.
"""

import json
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

DOCS_DIR = Path(__file__).resolve().parent
ROOT_DIR = DOCS_DIR.parent
OUT_PATH = DOCS_DIR / "Presentation.pptx"
META_PATH = ROOT_DIR / "backend" / "ml" / "model_metadata.json"
UML_DIR = DOCS_DIR / "UML_Diagrams"
SCREEN_DIR = DOCS_DIR / "screenshots"

BLUE_DARK = RGBColor(0x1E, 0x3A, 0x8A)
BLUE_MAIN = RGBColor(0x25, 0x63, 0xEB)
BLUE_SOFT = RGBColor(0xEF, 0xF6, 0xFF)
SLATE_DARK = RGBColor(0x0F, 0x17, 0x2A)
SLATE_MED = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def add_header(slide, title: str, subtitle: str = "", slide_num: int = 1):
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE_MAIN
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.65), Inches(0.32), Inches(11.5), Inches(0.95))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = BLUE_DARK

    if subtitle:
        p2 = tf.add_paragraph()
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.size = Pt(13)
        r2.font.color.rgb = SLATE_MED

    ftr = slide.shapes.add_textbox(Inches(0.65), Inches(7.08), Inches(12.0), Inches(0.3))
    fp = ftr.text_frame.paragraphs[0]
    fp.alignment = PP_ALIGN.RIGHT
    fr = fp.add_run()
    fr.text = f"SignBridge AI  |  Slide {slide_num}"
    fr.font.size = Pt(10)
    fr.font.color.rgb = SLATE_MED


def add_bullets(slide, left, top, width, height, items, font_size=15):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = BLUE_SOFT
    card.line.color.rgb = RGBColor(0xBF, 0xDB, 0xFE)

    tb = slide.shapes.add_textbox(Inches(left + 0.25), Inches(top + 0.2), Inches(width - 0.5), Inches(height - 0.4))
    tf = tb.text_frame
    tf.word_wrap = True
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        r = p.add_run()
        r.text = f"•  {item}"
        r.font.size = Pt(font_size)
        r.font.color.rgb = SLATE_DARK


def add_image_safe(slide, img_path: Path, left, top, width=None, height=None):
    if not img_path.exists():
        return
    kwargs = {}
    if width is not None:
        kwargs["width"] = Inches(width)
    if height is not None:
        kwargs["height"] = Inches(height)
    slide.shapes.add_picture(str(img_path), Inches(left), Inches(top), **kwargs)


def build_presentation():
    meta = json.loads(META_PATH.read_text(encoding="utf-8")) if META_PATH.exists() else {}
    metrics = meta.get("metrics", {})

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Title Slide
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = BLUE_DARK
    bg.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(11.3), Inches(3.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    r1 = p1.add_run()
    r1.text = "SignBridge AI"
    r1.font.size = Pt(48)
    r1.font.bold = True
    r1.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(12)
    r2 = p2.add_run()
    r2.text = "Real-Time Sign Language Recognition and Translation System"
    r2.font.size = Pt(24)
    r2.font.color.rgb = RGBColor(0x93, 0xC5, 0xFD)

    p3 = tf.add_paragraph()
    p3.space_before = Pt(24)
    r3 = p3.add_run()
    r3.text = "React.js • Tailwind CSS • Python Flask • OpenCV • MediaPipe • Scikit-learn • SQLite • Recharts"
    r3.font.size = Pt(14)
    r3.font.color.rgb = RGBColor(0xE2, 0xE8, 0xF0)

    # Slide 2: Problem Statement & Motivation
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Problem Statement & Motivation", "Bridging communication barriers for deaf and hard-of-hearing communities", 2)
    add_bullets(s2, 0.7, 1.5, 11.9, 5.1, [
        "Over 430M people globally have disabling hearing loss, yet non-signers rarely know sign language.",
        "Human interpreters are not always available in classrooms, clinics, or customer counters.",
        "Sensor-glove solutions are expensive and impractical for daily communication.",
        "Raw-pixel CNN prototypes struggle with lighting, cluttered backgrounds, and lack end-to-end app workflows.",
        "Goal: Deliver a practical, browser-accessible webcam translator with text, speech, learning, and history."
    ], 17)

    # Slide 3: Proposed Solution & Scope
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Proposed Solution & Honest Vocabulary Scope", "Clear distinction between static handshapes and dynamic temporal signs", 3)
    add_bullets(s3, 0.7, 1.5, 5.8, 5.1, [
        "Real-time webcam capture via browser MediaDevices API.",
        "21 hand landmark keypoints extracted using MediaPipe HandLandmarker.",
        "Wrist-centered, max-abs normalized 42D feature vectors.",
        "Random Forest classification serialized via Joblib.",
        "Browser Web Speech synthesis for instant spoken output."
    ], 15)
    add_bullets(s3, 6.8, 1.5, 5.8, 5.1, [
        "Supported Static Vocabulary:",
        "ASL Alphabet A–Z (26 static classes).",
        "ASL Numbers 0–9 (10 static classes).",
        "Static word emblem poses (Hello, Yes, No, OK, Stop, ILY).",
        "Dynamic signs (motion J/Z, Thank You, Please, Sorry) are documented as dynamic reference guides requiring temporal sequence models."
    ], 15)

    # Slide 4: Technology Stack
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Technology Stack", "Modern full-stack web & computer vision architecture", 4)
    add_bullets(s4, 0.7, 1.5, 3.8, 5.1, [
        "Frontend:",
        "React.js 18 + Vite 6",
        "Tailwind CSS 3 (Blue/White)",
        "Recharts Analytics",
        "Web Speech API & MediaDevices"
    ], 15)
    add_bullets(s4, 4.75, 1.5, 3.8, 5.1, [
        "Backend & Database:",
        "Python 3.12 + Flask 3.1",
        "REST API + HS256 JWT Auth",
        "Werkzeug PBKDF2 Hashing",
        "SQLite (5 Relational Tables)"
    ], 15)
    add_bullets(s4, 8.8, 1.5, 3.8, 5.1, [
        "AI / Machine Learning:",
        "OpenCV 5.1 + NumPy + Pandas",
        "MediaPipe HandLandmarker",
        "Scikit-learn Random Forest",
        "Joblib Model Serialization"
    ], 15)

    # Slide 5: System Architecture (Component Diagram)
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "System Architecture", "Modular four-layer architecture", 5)
    add_image_safe(s5, UML_DIR / "05_Component_Diagram.png", 1.3, 1.35, width=10.7)

    # Slide 6: Real-Time Recognition Pipeline (Sequence Diagram)
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "Real-Time Recognition Workflow", "Sequence from webcam capture to SQLite persistence", 6)
    add_image_safe(s6, UML_DIR / "04_Sequence_Diagram.png", 1.3, 1.35, width=10.7)

    # Slide 7: Datasets & Preprocessing
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "Genuine Open-Licensed Datasets & Normalization", "Reproducible dataset pipeline in backend/ml/prepare_dataset.py", 7)
    add_bullets(s7, 0.7, 1.5, 11.9, 5.1, [
        "ASL Alphabet (A–Z, 26 classes): 23,867 MediaPipe landmark vectors from AkramOM606/American-Sign-Language-Detection (MIT License).",
        "ASL Digits (0–9, 10 classes): 2,019 landmark vectors extracted directly via MediaPipe HandLandmarker from 2,062 real hand images in ardamavi/Sign-Language-Digits-Dataset (Apache-2.0 License).",
        "Total Verified Training/Test Dataset: 25,886 samples across 36 static ASL classes.",
        "Normalization: Subtract wrist coordinates (landmark 0) for translation invariance; divide by maximum absolute coordinate for scale invariance."
    ], 16)

    # Slide 8: ML Model Evaluation Results
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "Machine Learning Model Evaluation", "RandomForestClassifier (220 trees, 80/20 stratified split)", 8)
    add_bullets(s8, 0.7, 1.6, 4.9, 4.8, [
        f"Test Accuracy: {metrics.get('accuracy', 0.9285)*100:.2f}%",
        f"Macro Precision: {metrics.get('precision_macro', 0.9364)*100:.2f}%",
        f"Macro Recall: {metrics.get('recall_macro', 0.9294)*100:.2f}%",
        f"Macro F1-Score: {metrics.get('f1_macro', 0.9321)*100:.2f}%",
        f"Training / Test Samples: {meta.get('train_samples', 20708):,} / {meta.get('test_samples', 5178):,}",
        "Category mode filter prevents 2/V and 0/O confusion."
    ], 15)
    add_image_safe(s8, SCREEN_DIR / "confusion_matrix.png", 6.0, 1.35, height=5.55)

    # Slide 9: Database Design (Class Diagram)
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "SQLite Relational Database Design", "Five normalized tables with foreign keys and timestamps", 9)
    add_image_safe(s9, UML_DIR / "02_Class_Diagram.png", 1.3, 1.35, width=10.7)

    # Slide 10: Live Translator Interface
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Live Sign-to-Text & Speech Translator", "Two-panel interface with landmark skeleton overlay & TTS", 10)
    add_image_safe(s10, SCREEN_DIR / "05_live_translator.png", 1.1, 1.35, width=11.1)

    # Slide 11: Learning Module & Translation History
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "Sign Learning Module & Translation History", "Interactive webcam practice feedback & persistent SQLite records", 11)
    add_image_safe(s11, SCREEN_DIR / "06_sign_learning.png", 0.65, 1.5, width=5.9)
    add_image_safe(s11, SCREEN_DIR / "07_history.png", 6.8, 1.5, width=5.9)

    # Slide 12: Admin Dashboard & Recharts Analytics
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Admin Dashboard & Performance Analytics", "Role-based vocabulary management, learning resources & logs", 12)
    add_image_safe(s12, SCREEN_DIR / "09_admin_dashboard.png", 1.1, 1.35, width=11.1)

    # Slide 13: Comprehensive Testing Summary
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "Testing & Quality Verification", "Automated pytest + Playwright E2E + Webcam permission checks", 13)
    add_bullets(s13, 0.7, 1.5, 11.9, 5.1, [
        "Unit Tests: Landmark invariance, static word geometry, password hashing & JWT validation (Passed).",
        "ML & Gesture Tests: Real dataset & digit image inference through MediaPipe, blank-frame & missing-model fallback (Passed).",
        "Database & API Tests: SQLite foreign keys, Auth CRUD, Gestures, Translations History, Admin RBAC (13/13 Passed).",
        "Camera & E2E Tests: Playwright Chromium verified all 9 routes, fake media stream, and permission-denied error UI (Passed)."
    ], 16)

    # Slide 14: Deployment, Limitations & Future Scope
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "Deployment, Future Scope & Conclusion", "Vercel HTTPS frontend + Persistent Flask backend", 14)
    add_bullets(s14, 0.7, 1.5, 5.8, 5.1, [
        "Deployment Architecture:",
        "Frontend hosted on Vercel with automatic HTTPS (required for browser webcam access).",
        "Backend deployed on Render/Railway/VPS with Gunicorn and persistent disk for SQLite.",
        "Reproducible local Windows 11 / VS Code setup documented in README.md."
    ], 15)
    add_bullets(s14, 6.8, 1.5, 5.8, 5.1, [
        "Future Enhancements:",
        "Temporal sequence modeling (Bi-LSTM / Transformer) for continuous dynamic ASL phrases.",
        "Multi-sign-language support (ISL, BSL).",
        "Client-side ONNX/WASM execution for offline zero-latency translation.",
        "Conclusion: Practical, verified real-time accessibility tool."
    ], 15)

    prs.save(OUT_PATH)
    print(f"Generated {OUT_PATH}")


if __name__ == "__main__":
    build_presentation()
