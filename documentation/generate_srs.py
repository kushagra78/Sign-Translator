"""
Generates SignBridge AI Software Requirements Specification (documentation/SRS.docx).
"""

from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

OUT_PATH = Path(__file__).resolve().parent / "SRS.docx"


def add_heading_styled(doc: Document, text: str, level: int = 1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A) if level == 1 else RGBColor(0x25, 0x63, 0xEB)
    return h


def add_table(doc: Document, headers: list[str], rows: list[list[str]]):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            table.rows[r_idx].cells[c_idx].text = val
    doc.add_paragraph("")


def build_srs():
    doc = Document()

    # Cover Page
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("\n\nSoftware Requirements Specification (SRS)\n")
    run.bold = True
    run.font.size = Pt(24)
    run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    srun = sub.add_run("SignBridge AI: Real-Time Sign Language Recognition and Translation System\n\n")
    srun.bold = True
    srun.font.size = Pt(15)
    srun.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta.add_run(
        "Version: 1.0\n"
        "Prepared For: Software Engineering Mini Project\n"
        "Technology Stack: React.js, Tailwind CSS, Python Flask, OpenCV, MediaPipe, Scikit-learn, SQLite\n"
    )
    doc.add_page_break()

    # 1. Introduction
    add_heading_styled(doc, "1. Introduction", 1)
    doc.add_paragraph(
        "SignBridge AI is a full-stack, AI/ML-powered web application designed to translate "
        "American Sign Language (ASL) hand gestures into readable text and audible speech in real time "
        "using a standard webcam. By extracting 21 hand landmarks through Google MediaPipe and classifying "
        "normalized hand posture features with a trained Scikit-learn Random Forest model, the system "
        "enables smoother communication between deaf or hard-of-hearing individuals and non-signing listeners."
    )

    # 2. Project Purpose
    add_heading_styled(doc, "2. Project Purpose", 1)
    doc.add_paragraph(
        "Deaf and hard-of-hearing communities frequently encounter communication friction in classrooms, "
        "clinics, retail counters, and public services where fluent sign-language interpreters are unavailable. "
        "SignBridge AI addresses this gap by offering a zero-hardware, browser-accessible translator that runs "
        "on standard laptop or desktop webcams, pairs real-time recognition with text-to-speech synthesis, and "
        "provides an interactive learning module for beginners."
    )

    # 3. Scope
    add_heading_styled(doc, "3. Scope & Vocabulary Boundaries", 1)
    doc.add_paragraph(
        "SignBridge AI explicitly distinguishes static handshape classification from continuous dynamic sign "
        "language translation:\n"
        "• Supported Static Recognition Scope: American Sign Language (ASL) alphabet signs (A–Z, 26 classes), "
        "ASL numbers (0–9, 10 classes), and common static emblem poses (Hello, Yes, No, OK, Stop, I Love You).\n"
        "• Dynamic Sign Boundary: Signs that inherently depend on temporal motion trajectories across video frames "
        "(such as dynamic J/Z arcs and multi-word conversational phrases like Thank You, Please, Sorry) are documented "
        "as dynamic reference guides in the learning module and are not falsely claimed as full temporal video translation."
    )

    # 4. Functional Requirements
    add_heading_styled(doc, "4. Functional Requirements", 1)
    add_table(
        doc,
        ["ID", "Module", "Requirement Description", "Priority"],
        [
            ["FR-1", "Authentication", "Users can register, log in securely with hashed passwords and HS256 JWT tokens, update profiles, and log out.", "High"],
            ["FR-2", "Live Recognition", "Browser accesses webcam via MediaDevices API, captures frames, extracts 21 MediaPipe landmarks, and predicts signs via trained Random Forest.", "High"],
            ["FR-3", "Error Handling", "System displays clear error banners when camera access is denied, no hand is detected, or the ML model file is unavailable.", "High"],
            ["FR-4", "Sign-to-Text", "Users can compose sentences with Add Word, Space, Undo, Clear Text, Copy Text, and optional Auto-Capture hold mode.", "High"],
            ["FR-5", "Text-to-Speech", "Browser Web Speech API converts translated text into speech with Speak Text, Stop Speaking, and speech rate controls.", "High"],
            ["FR-6", "Sign Learning", "Users can browse ASL alphabet, numbers, and words, study posture guides, and practice live with webcam confidence feedback.", "Medium"],
            ["FR-7", "History", "Users can save translations with timestamps and confidence scores into SQLite, search history, and delete individual or all entries.", "High"],
            ["FR-8", "Admin Dashboard", "Administrators can view analytics charts (Recharts), manage vocabulary CRUD, manage learning resources, and inspect recognition logs.", "Medium"],
        ],
    )

    # 5. Non-Functional Requirements
    add_heading_styled(doc, "5. Non-Functional Requirements", 1)
    add_table(
        doc,
        ["Category", "Specification"],
        [
            ["Performance", "Single-frame MediaPipe landmark extraction + Random Forest classification completes in under 150 ms on standard CPU hardware."],
            ["Security", "Passwords hashed with salted PBKDF2/scrypt (Werkzeug); protected endpoints enforce Bearer JWT validation and role-based access control."],
            ["Usability", "Responsive blue-and-white Tailwind CSS interface usable on desktop and mobile viewports with keyboard-accessible controls."],
            ["Reliability", "Graceful fallback status returned if gesture_model.pkl is missing; SQLite foreign keys enabled on every connection."],
            ["Privacy & Deployment", "Webcam frames are processed transiently in memory without storing raw video; deployed browser camera access enforces HTTPS."],
        ],
    )

    # 6. Hardware & Software Requirements
    add_heading_styled(doc, "6. Hardware and Software Requirements", 1)
    add_table(
        doc,
        ["Component", "Minimum Requirement"],
        [
            ["Client Hardware", "Laptop/Desktop with 4 GB RAM, modern browser (Chrome/Edge/Firefox), and 720p webcam"],
            ["Server Hardware", "2 vCPU, 2 GB RAM, 500 MB free disk space for Python runtime, MediaPipe task bundle, and SQLite DB"],
            ["Operating System", "Windows 11 (local VS Code execution), macOS, or Linux"],
            ["Frontend Stack", "Node.js 18+, React 18, Vite 6, Tailwind CSS 3, Recharts 2, Lucide React"],
            ["Backend & ML Stack", "Python 3.12, Flask 3.1, Flask-CORS, OpenCV, MediaPipe >= 0.10.14, Scikit-learn, NumPy, Pandas, Joblib, SQLite3"],
        ],
    )

    # 7. System Constraints
    add_heading_styled(doc, "7. System Constraints", 1)
    doc.add_paragraph(
        "• Browser security policies block navigator.mediaDevices.getUserMedia() on non-HTTPS remote origins (localhost is exempt for development).\n"
        "• Recognition accuracy depends on ambient lighting, hand visibility, and single-hand centering inside the webcam frame.\n"
        "• Static frame classification cannot disambiguate signs that differ solely by wrist motion (e.g., static I vs dynamic J trajectory)."
    )

    # 8. Use Cases
    add_heading_styled(doc, "8. Detailed Use Cases", 1)
    add_table(
        doc,
        ["Use Case ID", "Use Case Name", "Primary Actor", "Main Flow Summary"],
        [
            ["UC-01", "User Registration & Login", "Student / User", "User submits name, email, and password; system hashes password, stores record in SQLite users table, and issues JWT."],
            ["UC-02", "Real-Time Gesture Translation", "Student / User", "User starts camera; browser streams frames to /api/predict; MediaPipe extracts 21 landmarks; RF classifies sign and displays label + confidence."],
            ["UC-03", "Sentence Composition & TTS", "Student / User", "User appends signs, edits/copies text, clicks Speak Text (Web Speech Synthesis), and saves sentence to SQLite translations table."],
            ["UC-04", "Interactive Sign Practice", "Student / User", "User picks sign in Learning Module, starts practice camera, and receives target confidence pass/adjust feedback."],
            ["UC-05", "Admin Vocabulary & Monitoring", "Administrator", "Admin logs in, inspects Recharts KPIs and ML metrics, adds/toggles/deletes gestures, and reviews recognition_logs."],
        ],
    )

    doc.save(OUT_PATH)
    print(f"Generated {OUT_PATH}")


if __name__ == "__main__":
    build_srs()
