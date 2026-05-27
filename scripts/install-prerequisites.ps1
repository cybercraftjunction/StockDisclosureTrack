# DisclosureTrack — install Docker Desktop + Node.js LTS on Windows (winget)
# Run in PowerShell (Admin recommended for Docker):
#   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force
#   .\scripts\install-prerequisites.ps1

$ErrorActionPreference = "Stop"

Write-Host "=== DisclosureTrack prerequisite installer ===" -ForegroundColor Cyan

function Test-Command($name) {
    return [bool](Get-Command $name -ErrorAction SilentlyContinue)
}

# Accept winget store agreements non-interactively
$wingetArgs = @(
    "--accept-source-agreements",
    "--accept-package-agreements",
    "--disable-interactivity"
)

if (-not (Test-Command winget)) {
    Write-Host "winget not found. Install App Installer from Microsoft Store, then re-run." -ForegroundColor Red
    exit 1
}

if (-not (Test-Command docker)) {
    Write-Host "Installing Docker Desktop (may require reboot)..." -ForegroundColor Yellow
    winget install Docker.DockerDesktop --source winget @wingetArgs
} else {
    Write-Host "Docker already installed: $(docker --version)" -ForegroundColor Green
}

if (-not (Test-Command node)) {
    Write-Host "Installing Node.js LTS..." -ForegroundColor Yellow
    winget install OpenJS.NodeJS.LTS --source winget @wingetArgs
} else {
    Write-Host "Node already installed: $(node --version)" -ForegroundColor Green
}

# Python 3.12 for backend wheels (3.14 often lacks prebuilt packages)
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Python 3.12..." -ForegroundColor Yellow
    winget install Python.Python.3.12 --source winget @wingetArgs
}

Write-Host ""
Write-Host "=== Next steps ===" -ForegroundColor Cyan
Write-Host "1. If Docker was just installed: reboot, start Docker Desktop, wait until it says Running."
Write-Host "2. Open a NEW PowerShell window (refreshes PATH for node/npm)."
Write-Host "3. From project root:"
Write-Host "   docker compose up --build"
Write-Host ""
Write-Host "Optional — sync live House disclosures:"
Write-Host "   cd backend"
Write-Host "   py -3.12 -m venv .venv"
Write-Host "   .\.venv\Scripts\pip install -r requirements.txt"
Write-Host "   .\.venv\Scripts\python -m scripts.sync_live --source house --limit 50"
Write-Host ""
