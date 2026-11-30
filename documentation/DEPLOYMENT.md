# SignBridge AI — Deployment Guide

## 1. Important HTTPS Requirement for Webcam Access
Modern browsers (`Chrome`, `Edge`, `Firefox`, `Safari`) strictly restrict `navigator.mediaDevices.getUserMedia()` to **secure contexts (HTTPS)** in deployed environments. `http://localhost` and `http://127.0.0.1` are exempt for local development only. Both your Vercel frontend and your Flask backend API must be served over HTTPS in production.

---

## 2. Frontend Deployment on Vercel

1. Push the `SignBridge-AI` repository to GitHub.
2. Go to [Vercel](https://vercel.com) → **Add New Project** → select the repository.
3. Configure project settings:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite`
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
4. Add Environment Variable in Vercel:
   - `VITE_API_BASE_URL` = `https://<your-flask-backend-domain>/api`
5. Add `frontend/vercel.json` (already included) so React Router client-side routes (`/translator`, `/learning`, `/admin`, etc.) rewrite cleanly to `/index.html`.
6. Deploy — Vercel automatically provides HTTPS TLS certificates.

---

## 3. Persistent Flask Backend Deployment (Render / Railway / Ubuntu VPS)

Because SignBridge AI uses **SQLite** (`backend/database/signbridge.db`) and a **40 MB Joblib model** (`backend/ml/gesture_model.pkl`), deploy Flask on a host that supports a **persistent disk** (not serverless ephemeral functions).

### Option A: Render Web Service (with Persistent Disk)
1. Create a **New Web Service** on Render pointing to the repository with:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt && pip install gunicorn`
   - **Start Command**: `gunicorn --workers 2 --threads 4 --timeout 120 -b 0.0.0.0:$PORT run:app`
2. Attach a **Persistent Disk** mounted at `/var/data` and set environment variables:
   - `SECRET_KEY` = `<strong-random-64-char-secret>`
   - `DATABASE_PATH` = `/var/data/signbridge.db`
   - `CORS_ORIGINS` = `https://<your-vercel-app>.vercel.app`
   - `FLASK_DEBUG` = `False`
3. Ensure `ml/gesture_model.pkl` and `ml/hand_landmarker.task` are present (either tracked via Git LFS or generated during build via `python ml/prepare_dataset.py && python ml/train_model.py`).

### Option B: Ubuntu / Linux VPS with Systemd + Nginx (HTTPS via Certbot)
1. Clone repo, create Python venv, install `requirements.txt` + `gunicorn`.
2. Run Gunicorn on `127.0.0.1:5000`.
3. Configure Nginx reverse proxy on port `443` with Let's Encrypt SSL (`certbot --nginx -d api.yourdomain.com`) forwarding `/api/` to `http://127.0.0.1:5000`.
