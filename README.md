# FinSight AI — Financial Intelligence & Research Dashboard

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi) ![Frontend](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react)

FinSight AI is a **local-first financial research dashboard** for market exploration, forecasting experiments, sentiment analysis, portfolio risk, strategy backtesting, anomaly detection, evidence-grounded document Q&A, and report generation.

> **Responsible use:** Educational/research tool only. It does not execute trades or provide personalized investment advice. Forecasts, analytics and backtests can be wrong and do not guarantee future performance.

## Key capabilities
- Market price history, interactive charts and technical indicators
- Forecast model comparisons and baseline evaluation
- Financial news sentiment analysis, with optional NLP models
- Portfolio allocation, correlation, drawdown and risk analysis
- Historical strategy backtesting with configurable transaction costs
- Price/volume anomaly detection
- Research document Q&A with retrieved evidence
- PDF and CSV report exports
- Local SQLite workspace, optional AI integrations, and offline synthetic demo data

## Tech stack
| Area | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| API | Python, FastAPI, Uvicorn |
| Analytics | pandas, NumPy, SciPy, statsmodels |
| ML | scikit-learn, XGBoost; optional NLP/Transformer stack |
| Storage | SQLite, SQLAlchemy |
| Reporting | ReportLab, python-docx, pypdf |
| Testing | pytest, Ruff |
| Run | Windows launcher, Docker Compose |

## Project structure
```
FinSight/
├── backend/       # FastAPI routes, analytics, research and reports
├── frontend/      # React + TypeScript UI and production bundle
├── samples/       # Synthetic sample data and demo research brief
├── tests/         # Backend and analytics tests
├── docs/          # Architecture and verification notes
├── .env.example   # Optional integration settings (no real secrets)
├── Dockerfile
├── docker-compose.yml
├── requirements*.txt
├── Start-FinSight-AI.cmd
└── run.py
```

## Quick start — Windows
1. Install 64-bit **Python 3.11 or 3.12**.
2. Clone/download this repository and open its folder.
3. Run the launcher in PowerShell:
```powershell
.\\Start-FinSight-AI.cmd
```
It prepares the environment and launches the local dashboard. Keep the terminal open; press Ctrl+C to stop. Node.js is only needed to rebuild/develop the frontend.

## Offline demo
Choose **Offline test** in the dashboard to load fictional ALFA, BETA and FUND datasets. Explore charts, forecasts, sentiment, backtests, portfolio risk, document Q&A using `samples/Briefing.txt`, and exports. These CSVs are synthetic—not real market history.

## Developer setup
```powershell
py -3.12 -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-win-3.12.txt
.\\.venv\\Scripts\\python.exe -m pytest -q
.\\.venv\\Scripts\\python.exe run.py
```
Frontend (Node.js 22 LTS 22.12+ or Node.js 24):
```bash
cd frontend && npm ci && npm test && npm run build && npm run dev
```
Use the Python 3.11 requirements file if applicable. Check docs for additional platform notes.

## Docker
```bash
docker compose up --build
```
Open the local app at `http://127.0.0.1:8000`. This is a loopback-only local address, **not a public HTTPS website**. Stop with `docker compose down`.

## Optional AI
Core features work without external credentials. Optional NLP support: `Start-FinSight-AI.cmd --ai`. See `.env.example` and never commit API keys or secrets.

## Security
Designed for a **local single-user workspace**; it does not include multi-user account isolation. Do not expose it publicly without authentication, authorization, secure storage, rate limiting and deployment hardening. Uploaded research documents and exports may contain sensitive data.

**Workflow:** Ingest → Explore → Model → Evaluate → Explain → Report

Built for learning, experimentation and portfolio presentation—not automated financial decision-making.
