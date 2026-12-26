# Build ZonqAI Blog Researcher Windows 10/11 Executable (.exe)
$ErrorActionPreference = "Stop"

Write-Host "=== Building ZonqAI Blog Researcher (Windows 10/11) ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Host "Running automated tests..." -ForegroundColor Yellow
pytest -q

Write-Host "Running PyInstaller..." -ForegroundColor Yellow
pyinstaller --clean --noconfirm zonqai_blog_researcher.spec

Write-Host "Done! Executable ready at: dist\ZonqAI_Blog_Researcher\ZonqAI_Blog_Researcher.exe" -ForegroundColor Green
