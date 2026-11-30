# SignBridge AI — Testing & Verification Documentation

## 1. Test Coverage Matrix

| Test Type | Tool / Framework | Scope Verified | File |
|---|---|---|---|
| **Unit Testing** | `pytest` | Wrist-relative landmark normalization, translation/scale invariance, invalid input rejection, ILY static pose geometry, PBKDF2 hashing, HS256 JWT signing/verification | `backend/tests/test_unit_and_ml.py` |
| **Model Evaluation Testing** | `scikit-learn` + `pytest` | Stratified 80/20 evaluation across 25,886 samples & 36 ASL classes (`Accuracy >= 85%`, `Precision`, `Recall`, `F1-Score`), confusion matrix generation | `backend/ml/train_model.py`, `backend/tests/test_unit_and_ml.py` |
| **Gesture Recognition Testing** | `MediaPipe` + `OpenCV` + `pytest` | Real ASL landmark row classification, real RGB hand image inference via `HandLandmarker` + `RandomForestClassifier`, blank frame (`hand_detected=False`), missing-model fallback | `backend/tests/test_unit_and_ml.py` |
| **Database Testing** | `sqlite3` + `pytest` | All 5 tables (`users`, `gestures`, `translations`, `learning_resources`, `recognition_logs`), foreign keys, idempotent seeding of default accounts & 45 gestures | `backend/tests/test_api_and_db.py` |
| **API Testing** | Flask `test_client` + `pytest` | Auth (`/register`, `/login`, `/me`, `/profile`, `/password`), duplicate email `409`, wrong password `401`, `/gestures`, `/learning/resources`, `/translations`, `/predict`, `/admin/*` RBAC (`403` for non-admins) | `backend/tests/test_api_and_db.py` |
| **Camera Access Testing** | Playwright Chromium | Fake webcam MediaStream start/stop lifecycle + simulated `NotAllowedError` permission-denied UI error banner | `backend/tests/e2e_playwright.py` |
| **Frontend/Backend Integration & E2E Testing** | Playwright + Live Flask & Vite | All 9 UI pages (`Landing`, `Register`, `Login`, `Dashboard`, `Live Translator`, `Sign Learning`, `History`, `Profile`, `Admin Dashboard`), saving/viewing translations in SQLite, Recharts rendering, zero console errors | `backend/tests/e2e_playwright.py` |

---

## 2. Running Tests Locally (Windows 11 / VS Code)

### Backend Unit, ML, DB & API Tests
```powershell
cd SignBridge-AI\backend
.\venv\Scripts\python.exe -m pytest -v
```

### End-to-End Browser & Camera Tests
Ensure frontend production bundle is built (`cd SignBridge-AI\frontend && npm run build`), then run:
```powershell
python SignBridge-AI\backend\tests\e2e_playwright.py
```

---

## 3. Observed Test Results

- **Backend `pytest` suite**: **13 / 13 passed** (`tests/test_api_and_db.py` and `tests/test_unit_and_ml.py`).
- **ML Model Evaluation (`RandomForestClassifier`, 220 trees)**:
  - Total Dataset: **25,886** genuine samples (**20,708** train / **5,178** test) across **36** classes (`A`–`Z`, `0`–`9`).
  - **Accuracy**: `92.85%`
  - **Macro Precision**: `93.64%`
  - **Macro Recall**: `92.94%`
  - **Macro F1-Score**: `93.21%`
- **Playwright End-to-End & Camera Suite**: **Passed** across all 9 pages with fake MediaStream webcam verification and permission-denied error verification.
