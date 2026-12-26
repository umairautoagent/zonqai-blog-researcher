# Installation & Windows Packaging Guide

## 1. System Requirements

- **Operating System**: Windows 10 (64-bit) or Windows 11 (64-bit)
- **Python (for running from source or building `.exe`)**: Python 3.12+
- **RAM**: 4 GB minimum (8 GB recommended if using local Ollama or Playwright)
- **Disk Space**: ~500 MB (plus optional Playwright Chromium browser if enabled)
- **Network**: Standard outbound HTTPS access for live public/API research (no VPS or cloud server required)

## 2. Running from Source on Windows 10/11

```powershell
git clone <your-repo-url> zonqai-blog-researcher
cd zonqai-blog-researcher

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt

# Optional: only required if you enable Playwright JS rendering in Settings
playwright install chromium

# Launch the desktop app
python main.py
```

## 3. Building the Standalone Windows Executable (`.exe`)

Because PyInstaller builds native executables for the host OS, run the build script on Windows 10/11 (or trigger the included GitHub Actions workflow `.github/workflows/build-windows.yml` on `windows-latest`):

### Option A: PowerShell (Windows 10/11)
```powershell
.\scripts\build_windows.ps1
```

### Option B: Command Prompt (Windows 10/11)
```bat
scripts\build_windows.bat
```

### Output Location
```
dist\ZonqAI_Blog_Researcher\ZonqAI_Blog_Researcher.exe
```

You can zip the entire `dist\ZonqAI_Blog_Researcher\` folder and copy it to any Windows 10/11 PC — no Python installation required on the target machine.

### Option C: Automated Cloud Build via GitHub Actions
Push this repository to GitHub and run the **Build Windows Desktop Executable** workflow (`.github/workflows/build-windows.yml`). Download `ZonqAI_Blog_Researcher_Windows_x64.zip` from the workflow artifacts.

## 4. Data, Configuration & Backups on Windows

By default on Windows, user data is stored locally under:
```
%LOCALAPPDATA%\ZonqAI\BlogResearcher\
├── config.json          (non-secret settings only)
├── zonqai_research.db   (SQLite WAL research history database)
├── exports\             (generated AI_Blog_Research_Report_YYYY_MM_DD.xlsx workbooks)
├── backups\             (timestamped SQLite database backups)
└── logs\                (rotating, secret-redacted application logs)
```

API keys are stored securely in **Windows Credential Manager** under service name `ZonqAI_Blog_Researcher`.
