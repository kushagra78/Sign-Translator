# SignBridge AI — Real-Time Sign Language Recognition & Translation System

SignBridge AI is a full-stack AI/ML web application that translates American Sign Language (ASL) hand gestures into readable text and spoken audio in real time using a standard webcam.

> **Honest Scope Statement:** SignBridge AI recognizes static ASL fingerspelling (**A–Z**), static ASL digits (**0–9**), and a small set of static emblem word poses (**Hello, Yes, No, OK, Stop, I Love You**). Dynamic signs that depend on motion trajectories over time (such as full dynamic phrases *Thank You*, *Please*, *Sorry*, or moving *J/Z* arcs) require temporal video sequence modeling (LSTM/Transformer) and are clearly marked as reference guides in the Learning Module rather than claimed as full continuous sign translation.

---

## Tech Stack
- **Frontend:** React.js 18, Vite 6, Tailwind CSS 3, React Router 6, Recharts, Lucide React, Web Speech Synthesis API, MediaDevices Webcam API
- **Backend:** Python 3.12, Flask 3.1, Flask-CORS, HS256 JWT Auth, Werkzeug PBKDF2 Password Hashing
- **AI / ML:** OpenCV, Google MediaPipe `HandLandmarker` (21 landmarks), Scikit-learn `RandomForestClassifier`, NumPy, Pandas, Joblib
- **Database:** SQLite (`users`, `gestures`, `translations`, `learning_resources`, `recognition_logs`)

---

## Project Architecture

```text
SignBridge-AI/
├── frontend/
│   ├── src/
│   │   ├── components/       # Layout, ProtectedRoute, SignVisualBadge
│   │   ├── context/          # AuthContext (JWT & User Session)
│   │   ├── pages/            # 9 Pages (Landing, Register, Login, Dashboard, Translator, Learning, History, Profile, Admin)
│   │   ├── services/         # REST API client (api.js)
│   │   ├── utils/            # 21-landmark skeleton canvas drawer & camera error helpers
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── vercel.json
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── models/           # SQLite schema & seeding (database.py)
│   │   ├── routes/           # auth.py, gestures.py, translations.py, predict.py, admin.py
│   │   ├── services/         # auth_service.py, landmark_service.py
│   │   └── __init__.py       # Flask app factory
│   ├── ml/
│   │   ├── dataset/          # Genuine open-licensed ASL dataset & DATASET_INFO.json
│   │   ├── prepare_dataset.py
│   │   ├── train_model.py
│   │   ├── predict.py
│   │   ├── collect_custom_landmarks.py
│   │   ├── gesture_model.pkl
│   │   └── model_metadata.json
│   ├── database/             # SQLite database file (signbridge.db)
│   ├── tests/                # Pytest unit/ML/DB/API suite + Playwright E2E suite
│   ├── config.py
│   ├── requirements.txt
│   └── run.py
├── documentation/
│   ├── SRS.docx
│   ├── Project_Report.docx
│   ├── Presentation.pptx
│   ├── TESTING.md
│   ├── DEPLOYMENT.md
│   └── UML_Diagrams/         # 6 UML PNG Diagrams
├── .env.example
├── .gitignore
└── README.md
```

---

## Genuine Datasets & ML Pipeline

1. **ASL Alphabet (A–Z, 26 classes):** 23,867 pre-extracted MediaPipe 21-landmark normalized samples from [`AkramOM606/American-Sign-Language-Detection`](https://github.com/AkramOM606/American-Sign-Language-Detection) (**MIT License**).
2. **ASL Digits (0–9, 10 classes):** 2,019 landmark samples extracted via MediaPipe `HandLandmarker` from 2,062 real hand images in [`ardamavi/Sign-Language-Digits-Dataset`](https://github.com/ardamavi/Sign-Language-Digits-Dataset) (**Apache-2.0 License**).
3. **Evaluated Model (`RandomForestClassifier`, 220 estimators, 80/20 stratified split on 25,886 samples):**
   - **Test Accuracy:** `92.85%`
   - **Macro Precision:** `93.64%`
   - **Macro Recall:** `92.94%`
   - **Macro F1-Score:** `93.21%`

---

## Local Setup on Windows 11 (VS Code Terminal / PowerShell)

### 1. Backend Setup (Python Virtual Environment)
```powershell
cd SignBridge-AI\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Download Genuine Datasets & Train ML Model
```powershell
# (Optional if gesture_model.pkl is already present — reproduces dataset & model from scratch)
python ml\prepare_dataset.py
python ml\train_model.py
```

### 3. Initialize Database & Start Flask Backend
```powershell
# Database tables & default demo accounts are initialized automatically on startup
python run.py
```
Backend runs at `http://127.0.0.1:5000`.

### 4. Frontend Setup & Start (New Terminal)
```powershell
cd SignBridge-AI\frontend
npm install
npm run dev
```
Frontend runs at `http://localhost:5173`.

### 5. Default Demo Credentials
- **Student Account:** `student@signbridge.ai` / `Student@123`
- **Admin Account:** `admin@signbridge.ai` / `Admin@123`

---

## Running Tests
```powershell
cd SignBridge-AI\backend
.\venv\Scripts\python.exe -m pytest -v
```
See [`documentation/TESTING.md`](documentation/TESTING.md) and [`documentation/DEPLOYMENT.md`](documentation/DEPLOYMENT.md) for testing details and Vercel/persistent backend deployment instructions.
