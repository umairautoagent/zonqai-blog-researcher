@echo off
REM Build ZonqAI Blog Researcher Windows 10/11 Executable (.exe)
setlocal

echo ========================================================
echo Building ZonqAI Blog Researcher for Windows 10/11
echo ========================================================

python --version || (echo Python 3.12+ is required. & exit /b 1)

if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo Running test suite before packaging...
pytest -q || (echo Tests failed. Aborting build. & exit /b 1)

echo Packaging Windows desktop application with PyInstaller...
pyinstaller --clean --noconfirm zonqai_blog_researcher.spec

echo.
echo Build complete!
echo Executable location: dist\ZonqAI_Blog_Researcher\ZonqAI_Blog_Researcher.exe
endlocal
