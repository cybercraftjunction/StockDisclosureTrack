# Setup Guide — Docker, Node, Python 3.12, Live Data

## 1. Install Docker Desktop + Node.js (Windows)

Open **PowerShell as Administrator** and run:

```powershell
cd c:\Users\chromeworld\Desktop\StockTracker
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force
.\scripts\install-prerequisites.ps1
```

Or install manually with winget:

```powershell
winget install Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
winget install OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
winget install Python.Python.3.12 --accept-package-agreements --accept-source-agreements
```

**After Docker installs:**
1. Reboot if prompted
2. Start **Docker Desktop** from the Start menu
3. Wait until the whale icon shows **Running**
4. Open a **new** PowerShell window (refreshes `node` / `npm` in PATH)

Verify:

```powershell
docker --version
node --version
npm --version
py -3.12 --version
```

## 2. Run the full stack

```powershell
cd c:\Users\chromeworld\Desktop\StockTracker
docker compose up --build
```

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:3000 |
| API docs | http://localhost:8000/docs |
| Health | http://localhost:8000/api/v1/health |

On first start, Docker will:
1. Seed demo politicians/insiders
2. Pull **75 recent House PTR trades** from House Stock Watcher (live JSON)

## 3. Live data sources (connected)

| Source | Type | Endpoint / feed |
|--------|------|-----------------|
| **House Stock Watcher** | Politicians (House) | `house-stock-watcher-data.s3` JSON |
| **Senate Stock Watcher** | Politicians (Senate) | `senate-stock-watcher-data.s3` JSON |
| **SEC EDGAR** | Insiders (Form 4) | `data.sec.gov/submissions` |

### Sync more data manually

Inside the running backend container:

```powershell
docker compose exec backend python -m scripts.sync_live --source house --limit 200
docker compose exec backend python -m scripts.sync_live --source senate --limit 100
docker compose exec backend python -m scripts.sync_live --source sec --limit 5
```

Or via API:

```powershell
curl -X POST "http://localhost:8000/api/v1/ingestion/sync?source=house&limit=100"
```

### SEC User-Agent (required)

SEC policy requires a descriptive User-Agent with contact email. Set in `backend/.env`:

```
SEC_USER_AGENT=DisclosureTrack/1.0 (you@yourdomain.com)
```

## 4. Local dev without Docker

Use **Python 3.12** (not 3.14 — many packages lack wheels yet):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m scripts.seed
python -m scripts.sync_live --source house --limit 50
uvicorn app.main:app --reload
```

```powershell
cd frontend
npm install
copy .env.example .env.local
npm run dev
```

## 5. SSL certificate errors on Windows

If Python fails with `CERTIFICATE_VERIFY_FAILED` when fetching live data:

```powershell
py -3.12 -m pip install certifi
py -3.12 -m pip install pip-system-certs
```

Or run sync inside Docker (recommended) where certificates are preconfigured.

## 6. Troubleshooting

| Problem | Fix |
|---------|-----|
| `docker` not recognized | Install Docker Desktop, reboot, start the app |
| `npm` not recognized | Install Node LTS, open new terminal |
| pip build errors on Python 3.14 | Use Python 3.12: `py -3.12 -m venv .venv` |
| Frontend "API Unavailable" | Ensure backend is on port 8000 |
| Empty trade feed after sync | Check logs: `docker compose logs backend` |
