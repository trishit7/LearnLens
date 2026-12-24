# LearnLens Live Deployment Guide

This repository is pre-configured for **free cloud hosting** so judges and users can access the full interactive platform anytime without needing your local laptop to run.

---

## Production Architecture

LearnLens is built for reliability, throughput, and clean security:
- **Production Health & Monitoring (`/healthz`):** Exposes uptime seconds, RSS memory usage in MB, and dataset pipeline integrity (verifying all 204 country records).
- **Rate Limiting & Security Headers:**
  - Sliding-window IP rate limiter (120 req/min).
  - Security headers: `Content-Security-Policy` (CSP), `Strict-Transport-Security` (HSTS), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, and `Permissions-Policy`.
- **Automated CI/CD Pipeline (`.github/workflows/deploy.yml`):** Installs dependencies, runs data pipeline verification, and executes `tests/test_endpoints.py` and `tests/test_simulator.py` on every push.
- **Production Gunicorn + Uvicorn Workers (`gunicorn_conf.py`):** Multi-worker asynchronous concurrency with worker recycling and backlog tuning.
- **Sensitive File Exclusion:** Protected via `.gitignore`, `.dockerignore`, and `.vercelignore` so `processed/contact_messages.json`, `.env` files, and local logs are never committed or bundled.

---

## Option 1: Vercel (Recommended)

Vercel hosts both the FastAPI backend and static frontend from a single repository:

1. **Push your code to GitHub:**
   ```bash
   git init
   git add .
   git commit -m "feat: initial LearnLens release"
   git branch -M main
   git remote add origin https://github.com/<your-username>/LearnLens.git
   git push -u origin main
   ```

2. **Deploy on Vercel:**
   - Go to [vercel.com](https://vercel.com) and log in with your GitHub account.
   - Click **"Add New..."** → **"Project"**.
   - Select your `LearnLens` repository.
   - Leave build settings as default (Vercel detects `vercel.json` and `api/index.py`).
   - Click **"Deploy"**.

---

## Option 2: Render.com (Web Service with Multi-Worker Gunicorn)

1. Log in to [render.com](https://render.com).
2. Click **"New +"** → **"Blueprint"** (or **"Web Service"**).
3. Connect your GitHub repository. Render automatically detects `render.yaml`.
4. Click **"Apply"**.

> **Tip for Render Free Tier:**
> Free Render services sleep after 15 minutes of inactivity. Set a free uptime ping on `/healthz` every 10 minutes using [cron-job.org](https://cron-job.org) or [uptimerobot.com](https://uptimerobot.com) to keep it warm.

---

## Option 3: Hugging Face Spaces (Docker)

1. Go to [huggingface.co/spaces](https://huggingface.co/spaces) and click **"Create new Space"**.
2. Name it `learnlens`, select **Docker** as the SDK, and choose **Blank**.
3. Push this repository to the Hugging Face remote:
   ```bash
   git remote add space https://huggingface.co/spaces/<your-username>/learnlens
   git push space main
   ```
4. Hugging Face builds the included `Dockerfile`.

---

## Option 4: Local Execution

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Launch FastAPI Server (Development)
python main.py

# OR Launch with Production Multi-Worker Gunicorn (Linux/macOS/WSL/Docker)
gunicorn -c gunicorn_conf.py main:app
```

Open your browser to:
- **Interactive Frontend:** [http://127.0.0.1:8000/frontend/](http://127.0.0.1:8000/frontend/)
- **Health Endpoint:** [http://127.0.0.1:8000/healthz](http://127.0.0.1:8000/healthz)
- **Swagger UI:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **OpenAPI Schema:** [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)
