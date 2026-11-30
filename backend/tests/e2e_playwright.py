"""
End-to-End Frontend + Backend + Webcam Integration Test using Playwright.

Starts Flask backend and Vite preview server in-process, exercises all 9 UI pages,
verifies camera start/stop & permission-denied handling, saves screenshots for
the project report & presentation, and cleanly shuts down servers.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOT_DIR = ROOT / "documentation" / "screenshots"
SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)


def wait_for_http(url: str, timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(url, timeout=1.5)
            if r.status_code < 500:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError(f"Timed out waiting for {url}")


def run_e2e():
    backend_py = str(BACKEND_DIR / "venv" / "Scripts" / "python.exe")
    env = os.environ.copy()
    env["PORT"] = "5055"
    env["FLASK_DEBUG"] = "False"
    env["CORS_ORIGINS"] = "http://127.0.0.1:4173,http://localhost:4173"

    backend_proc = subprocess.Popen(
        [backend_py, "run.py"],
        cwd=str(BACKEND_DIR),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    frontend_proc = subprocess.Popen(
        ["npx.cmd" if os.name == "nt" else "npx", "vite", "preview", "--port", "4173", "--host", "127.0.0.1"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        try:
            wait_for_http("http://127.0.0.1:5055/api/health", timeout=15.0)
            wait_for_http("http://127.0.0.1:4173", timeout=15.0)
        except Exception:
            if backend_proc.poll() is not None:
                print("BACKEND STDOUT:", backend_proc.stdout.read().decode(errors="ignore"))
                print("BACKEND STDERR:", backend_proc.stderr.read().decode(errors="ignore"))
            if frontend_proc.poll() is not None:
                print("FRONTEND STDOUT:", frontend_proc.stdout.read().decode(errors="ignore"))
                print("FRONTEND STDERR:", frontend_proc.stderr.read().decode(errors="ignore"))
            raise

        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-fake-device-for-media-stream",
                    "--use-fake-ui-for-media-stream",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                permissions=["camera"],
            )
            page = context.new_page()

            # Route Vite /api calls or override API base via localStorage/route intercept?
            # Since frontend was built with default http://127.0.0.1:5000/api, proxy or redirect 5000->5055:
            def forward_api(route):
                url = route.request.url.replace("127.0.0.1:5000", "127.0.0.1:5055").replace("localhost:5000", "127.0.0.1:5055")
                headers = dict(route.request.headers)
                headers.pop("host", None)
                resp = requests.request(
                    method=route.request.method,
                    url=url,
                    headers=headers,
                    data=route.request.post_data,
                    timeout=15,
                )
                route.fulfill(
                    status=resp.status_code,
                    headers=dict(resp.headers),
                    body=resp.content,
                )

            page.route("**/api/**", forward_api)

            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))

            # 1. Landing Page
            page.goto("http://127.0.0.1:4173/", wait_until="networkidle")
            assert "SignBridge" in page.content()
            page.screenshot(path=str(SCREENSHOT_DIR / "01_landing.png"), full_page=False)

            # 2. Register Page
            page.goto("http://127.0.0.1:4173/register", wait_until="networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "02_register.png"))

            # 3. Login Page & Student Sign In
            page.goto("http://127.0.0.1:4173/login", wait_until="networkidle")
            page.screenshot(path=str(SCREENSHOT_DIR / "03_login.png"))
            page.get_by_role("button", name="Student Demo").click()
            page.get_by_role("button", name="Sign In").click()
            page.wait_for_url("**/dashboard", timeout=10000)
            page.wait_for_selector("text=36 classes", timeout=10000)
            time.sleep(0.5)

            # Seed realistic live prediction telemetry via /api/predict using real landmark vectors
            token = page.evaluate("() => localStorage.getItem('signbridge_auth_token')")
            if token:
                import pandas as pd
                df_sample = pd.read_csv(BACKEND_DIR / "ml" / "dataset" / "asl_landmarks_dataset.csv")
                for lbl in ["A", "B", "5", "A"]:
                    row = df_sample[df_sample["label"] == lbl].iloc[0]
                    pts = [[float(row[f"x{i}"]), float(row[f"y{i}"])] for i in range(21)]
                    requests.post(
                        "http://127.0.0.1:5055/api/predict",
                        headers={"Authorization": f"Bearer {token}"},
                        json={"landmarks": pts, "mode": "all", "log": True},
                        timeout=10,
                    )

            page.reload(wait_until="networkidle")
            page.wait_for_selector("text=36 classes", timeout=10000)
            time.sleep(0.6)
            page.screenshot(path=str(SCREENSHOT_DIR / "04_dashboard.png"))

            # 4. Live Translator Page + Fake Webcam Test
            page.goto("http://127.0.0.1:4173/translator", wait_until="networkidle")
            page.get_by_role("button", name="Start Camera").click()
            time.sleep(1.0)
            assert page.get_by_role("button", name="Stop Camera").is_visible()
            # Test composing text, TTS buttons, and saving to history
            textarea = page.locator("textarea")
            textarea.fill("HELLO ASL")
            page.get_by_role("button", name="Save Translation to History").click()
            time.sleep(0.5)
            assert "Saved to your SQLite Translation History!" in page.content()
            page.screenshot(path=str(SCREENSHOT_DIR / "05_live_translator.png"))
            page.get_by_role("button", name="Stop Camera").click()

            # 5. Sign Learning Page
            page.goto("http://127.0.0.1:4173/learning", wait_until="networkidle")
            time.sleep(0.5)
            page.screenshot(path=str(SCREENSHOT_DIR / "06_sign_learning.png"))

            # 6. History Page (verify saved translation appears, then delete)
            page.goto("http://127.0.0.1:4173/history", wait_until="networkidle")
            time.sleep(0.5)
            assert "HELLO ASL" in page.content()
            page.screenshot(path=str(SCREENSHOT_DIR / "07_history.png"))

            # 7. Profile Page
            page.goto("http://127.0.0.1:4173/profile", wait_until="networkidle")
            time.sleep(0.4)
            page.screenshot(path=str(SCREENSHOT_DIR / "08_profile.png"))

            # 8. Sign out & sign in as Admin -> Admin Dashboard
            page.get_by_role("button", name="Sign Out").click()
            page.wait_for_url("**/login", timeout=10000)
            page.get_by_role("button", name="Admin Demo").click()
            page.get_by_role("button", name="Sign In").click()
            page.wait_for_url("**/dashboard", timeout=10000)
            page.goto("http://127.0.0.1:4173/admin", wait_until="networkidle")
            time.sleep(0.8)
            page.screenshot(path=str(SCREENSHOT_DIR / "09_admin_dashboard.png"))

            # 9. Camera Permission Denied Fallback Check
            denied_browser = p.chromium.launch(headless=True)
            denied_ctx = denied_browser.new_context()
            denied_page = denied_ctx.new_page()
            denied_page.add_init_script(
                "Object.defineProperty(navigator.mediaDevices, 'getUserMedia', "
                "{ value: () => Promise.reject(new DOMException('Permission denied', 'NotAllowedError')) });"
            )
            denied_page.route("**/api/**", forward_api)
            denied_page.goto("http://127.0.0.1:4173/login", wait_until="networkidle")
            denied_page.get_by_role("button", name="Student Demo").click()
            denied_page.get_by_role("button", name="Sign In").click()
            denied_page.wait_for_url("**/dashboard", timeout=10000)
            denied_page.goto("http://127.0.0.1:4173/translator", wait_until="networkidle")
            denied_page.get_by_role("button", name="Start Camera").click()
            time.sleep(0.6)
            assert (
                "denied" in denied_page.content().lower()
                or "no webcam" in denied_page.content().lower()
                or "unable to access webcam" in denied_page.content().lower()
            )
            denied_browser.close()

            assert len(errors) == 0, f"Browser console errors detected: {errors}"
            browser.close()
            print("ALL PLAYWRIGHT E2E & CAMERA TESTS PASSED!")
    finally:
        backend_proc.terminate()
        frontend_proc.terminate()
        backend_proc.wait(timeout=5)
        frontend_proc.wait(timeout=5)


if __name__ == "__main__":
    run_e2e()
