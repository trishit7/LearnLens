# LearnLens — UN SDG 12 Education Decision-Support Platform

LearnLens is a full-stack analytics and policy-simulation platform addressing **UN Sustainable Development Goal 12 (Responsible Consumption & Production)** through global education data across **204 countries**.

It combines a **FastAPI** backend (with ERWI scoring, K-Means country clustering, 5-year forecasting, and a What-If Resource & Retention Simulator) with an interactive single-page **frontend** featuring a global choropleth map, country deep-dives, Plotly.js visualizations, and live policy simulations.

---
[![Live Demo](https://img.shields.io/badge/Live%20Demo-learnlens--tk.vercel.app-0D7A5F?style=for-the-badge&logo=vercel&logoColor=white)](https://learnlens-tk.vercel.app/)
[![CI](https://github.com/trishit7/LearnLens/actions/workflows/deploy.yml/badge.svg)](https://github.com/trishit7/LearnLens/actions/workflows/deploy.yml)

**Live Site:** [https://learnlens-tk.vercel.app/](https://learnlens-tk.vercel.app/)
---

## Features

- **Global Overview:** Interactive Natural Earth choropleth map, Educational Resource Waste Index (ERWI 0–100), and priority country rankings with tier filtering and search.
- **Country Deep-Dive (204 Countries):** Historical trends (basic education share, enrolment, out-of-school children, LAYS), 5-year forecasts, and tailored SDG 12 intervention plans.
- **What-If Policy Simulator:** Adjust retention boost (0–50%) and circular/reusable learning materials (0–100%) to project student retention, ERWI reduction, LAYS gains, and material waste savings.
- **Production Hardening:** Pydantic schemas, sliding-window IP rate limiting, security headers (CSP, HSTS, X-Frame-Options, Permissions-Policy), `/healthz` monitoring, and automated GitHub Actions CI.
- **Multi-Cloud Ready:** Pre-configured for **Vercel**, **Render**, **Docker**, and **Hugging Face Spaces**.

---

## Project Structure

```text
LearnLens/
├── .github/workflows/
│   └── deploy.yml                # GitHub Actions CI verification pipeline
├── api/
│   └── index.py                  # Vercel serverless FastAPI entrypoint
├── data/                         # Read-only source CSV datasets (4 files)
│   ├── basic_edu_share.csv
│   ├── gender_edu_gap.csv
│   ├── learning_adjusted_years.csv
│   └── out_of_school_children.csv
├── frontend/                     # Interactive SPA (HTML/CSS/JS + Plotly.js)
│   ├── images/
│   │   ├── hero-students.jpg
│   │   └── Students_Studying_Under_the_Tree.png
│   ├── app.js
│   ├── gallery.js
│   ├── index.html
│   ├── interaction.js
│   ├── mock_data.js
│   └── style.css
├── processed/                    # Precomputed analytics & ML artifacts
│   ├── countries_data.json
│   ├── forecasts.json / .gz
│   ├── history.json / .gz
│   └── snapshot.csv
├── sample_responses/             # Example JSON payloads for API consumers
├── scripts/                      # Utility scripts
│   ├── check_data_size.py
│   ├── generate_mock_data.py
│   └── verify_security.py
├── tests/                        # Verification test suites
│   ├── __init__.py
│   ├── test_endpoints.py
│   └── test_simulator.py
├── .dockerignore
├── .env.example
├── .gitignore
├── .vercelignore
├── config.py                     # Centralized Pydantic settings
├── DEPLOYMENT.md                 # Cloud deployment guide
├── Dockerfile
├── gunicorn_conf.py              # Production Gunicorn/Uvicorn config
├── index.html                    # Root redirect to /frontend/
├── main.py                       # FastAPI application entrypoint
├── pipeline.py                   # Data engineering & ML pipeline
├── Procfile
├── render.yaml
├── requirements.txt
├── rules.md                      # Backend invariants & API contract notes
├── schemas.py                    # Pydantic request/response models
├── simulator.py                  # What-If policy impact simulator
└── vercel.json                   # Vercel routing & serverless config
```

---

## Quickstart (Local)

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/LearnLens.git
cd LearnLens

# 2. (Optional) Create & activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Copy environment template
cp .env.example .env

# 5. Start the server
python main.py
```

Once running, open:
- **Frontend:** [http://127.0.0.1:8000/frontend/](http://127.0.0.1:8000/frontend/)
- **Swagger UI Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Health Check:** [http://127.0.0.1:8000/healthz](http://127.0.0.1:8000/healthz)

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Platform metadata and available routes |
| `GET` | `/healthz` | Uptime, memory usage, and dataset integrity |
| `GET` | `/api/global` | Global summary, all country summaries, and top 10 priority countries |
| `GET` | `/api/countries` | Alphabetically sorted list of monitored countries (`code`, `entity`) |
| `GET` | `/api/country/{code}` | Full profile, history, 5-year forecasts, and SDG 12 action plan |
| `POST` | `/api/simulate` | What-If simulation (`code`, `retention_boost_pct`, `reusable_materials_pct`) |
| `POST` | `/api/contact` | Submit contact & collaboration inquiry |

---

## Running Tests

```bash
python tests/test_endpoints.py
python tests/test_simulator.py
```

---

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for step-by-step instructions to deploy on **Vercel**, **Render**, **Docker**, or **Hugging Face Spaces**.

---

## Authors

- **Krimsi Shah**
- **Trishit Shah**
