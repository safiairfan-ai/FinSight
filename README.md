# FinSight AI | Financial Intelligence Platform

A local research dashboard for investigating price moves, comparing models and tracing financial findings back to the underlying data. Built with Python, FastAPI, SQLite, React and TypeScript. The core experience runs on a CPU without any API keys. The source and a ready-to-serve dashboard build are both included.

## Windows quick start

1. Install **64-bit Python 3.12 or 3.11** with the Python launcher. You can keep other versions. Check the available interpreters with `py -0p`.
2. Right-click the ZIP and select **Extract All**. Open the extracted **FinSight-AI** folder in VS Code. It contains `Start-FinSight-AI.cmd`, `backend` and `frontend`.
3. Double-click **Start-FinSight-AI.cmd** or use this command in the VS Code PowerShell terminal.

```powershell
.\Start-FinSight-AI.cmd
```

The first run uses the internet to install dependencies under your local app data directory, away from OneDrive. Keep the terminal open. Your browser should open automatically. If it does not, use the exact address printed in the terminal. The launcher tries port 8000, then 8050, then a free local port. Press Ctrl+C to stop.

You only need Node.js to edit or rebuild the dashboard. The included frontend build runs from FastAPI.

## A five-minute walkthrough

1. Click **Offline test**. The app loads fictional ALFA, BETA and FUND price series. The yellow label distinguishes test results from market data. Explore candlesticks and moving averages in Markets.
2. In News sentiment select **Lexicon** and analyze headlines. In Forecasting click **Evaluate models**. Check whether the lowest error belongs to a trained model or the last-close baseline.
3. Run Backtesting with the defaults. Increase the fee, rerun it and compare runs in History. In Anomalies, inspect the price and volume spike on the 190th row.
4. Open **Portfolio risk** and use ALFA at 60%, BETA at 40% and FUND as the benchmark. Save the analysis. Review its worst 20-session window and correlation table.
5. In Documents, upload `samples/Briefing.txt`. Click **Ask document** and ask “What was annual revenue?” The excerpt should mention USD 48 million. Try a topic outside the document to check the no-evidence response.
6. In Reports, select your saved portfolio and briefing, then generate and download the PDF and CSV. The report uses the latest saved analysis of each type linked to that exact market snapshot.
7. For real market data return to Overview, choose a ticker such as MSFT, AAPL, RELIANCE.NS, ^NSEI or BTC-USD, then click **Load prices**. Provider availability varies. Load a second ticker to compare local-currency returns in Research assistant. In Portfolio risk, choose series with matching currency, annualization and overlapping dates.

The bundled CSV files are synthetic fixtures. Use **Offline test** to retain their test label. CSV import treats uploaded files as user-supplied data and cannot verify their provenance. Do not present synthetic results as actual performance.

## Optional AI features

The default install includes TF-IDF retrieval, financial keyword sentiment, TextRank report highlights, ARIMA, Random Forest, XGBoost and Isolation Forest. To add FinBERT and MiniLM with FAISS on Windows, stop the server and run the following from the project folder.

```powershell
.\Start-FinSight-AI.cmd --ai
```

Allow several GB of free disk space for the optional runtime, downloaded model weights and caches. Select **FinBERT** on the sentiment screen or **MiniLM + FAISS** in Research assistant. Each model loads on demand and needs internet on first use. The normal launcher reuses the installation. Leave these features disabled if RAM is limited.

For optional language model selection, copy the example configuration once.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

- OpenAI users can set `OPENAI_API_KEY` and a compatible `OPENAI_MODEL` in the root .env file. Restart the app and explicitly choose OpenAI. The selected method sends your question and retrieved passages, or computed report findings, to the API. Charges may apply. Keep keys out of the frontend, Git and screenshots.
- For Ollama on the host, run `ollama pull llama3.2:3b` after installing Ollama. Start the local service if necessary, then choose Ollama. The default URL is the local service on port 11434. The container does not connect to the host's loopback service.
- Both optional providers select evidence by ID. The application quotes the stored passages. It does not execute model instructions or display invented numerical claims from a model. Keep **Local extracts** and **Local TextRank** selected for entirely local document processing.

## Development and testing

The following manual setup creates a separate environment. Use this path if you prefer managing dependencies yourself. It requires no PowerShell activation script.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-win-3.12.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py
```

Use the matching 3.11 file if running Python 3.11. For Linux or macOS with Python 3.12, run these commands from the same folder.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python run.py
```

To edit the UI, use a recent Node.js 22 LTS installation (22.12 or newer) or Node.js 24. Run these commands in a second terminal.

```powershell
cd frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
npm.cmd run dev
```

Vite proxies /api to port 8000. For development, use that port for the backend or edit the proxy target in vite.config.ts. Run the build command again after UI edits to update the bundled dashboard. On Linux and macOS use npm in place of npm.cmd.

Use `.\Start-FinSight-AI.cmd --test` to test the launcher environment. For a browser check in the manual development environment, run the following.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts/browser_check.py
```

Append `--live` to include Yahoo Finance. The browser check uses temporary data. See [test coverage](docs/VERIFICATION.md), [architecture and methods](docs/ARCHITECTURE.md), [API reference](docs/API.md) and [resume wording](docs/RESUME.md).

## Private deployment and GitHub

With Docker Compose installed, run `docker compose up --build` in this folder and visit http://127.0.0.1:8000. Use `docker compose down` to stop. The named volume retains the SQLite database. The image installs the core features. For a remote private demonstration use SSH port forwarding to the host loopback interface. The app has one local workspace and no account isolation. Do not expose this build directly to the public internet.

For a portfolio repository, create an empty repository on GitHub. From the project root initialize Git and inspect the files before committing.

```powershell
git init -b main
git add .
git status --short
git commit -m "Build FinSight AI financial intelligence dashboard"
$repo = Read-Host "Paste the HTTPS URL of your empty GitHub repository"
git remote add origin $repo
git push -u origin main
```

The included workflow runs Python checks on Windows and Linux and builds and tests the web app. Keep private reports, credentials and user data out of the repository. Review provider and model licenses before redistribution. Model weights and fetched financial data are excluded from this ZIP.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Wrong Python version | Install 64-bit Python 3.12 with the Windows launcher. Run py -0p and restart VS Code. |
| Missing package after interrupted setup | Close the app and run .\\Start-FinSight-AI.cmd --repair from PowerShell. |
| Permission denied or long paths | Extract the ZIP to a short user-writable path outside OneDrive. Keep the default runtime location under LocalAppData. |
| Missing Windows runtime DLL | Install the Microsoft Visual C++ 2015–2022 x64 Redistributable and reopen the launcher. |
| No prices or headlines | Check the ticker and network. Wait if throttled. Try a wider range or the explicit offline test. CSV supports historical analytics. Live news still requires provider coverage. |
| An indicator is blank | Load more sessions. SMA needs 20 bars and forecasting needs at least 60 plus the selected test length. |
| PDF has no text | Use a searchable document. Scans need OCR before upload. English text works best. The PDF exporter substitutes unsupported characters. Use CSV for Unicode text. |
| Missing portfolio in report | Select the same saved price series ID used to build the portfolio. Reloading a ticker creates a new snapshot. |
| Repeated results after refresh | Recent prices and headlines can come from a short in-memory cache. Check the retrieval timestamp. |

Default data lives under `~/.finsight-ai/workspace.db`. Stored documents, questions and reports can contain sensitive content. Use trusted files on a private computer. Delete saved questions and reports separately from their source documents. The app stores text in an ordinary local SQLite database without application-level encryption.

Educational research only. Historical calculations, news classifications and forecasts can be wrong. This application does not place trades or provide personalized investment advice.
