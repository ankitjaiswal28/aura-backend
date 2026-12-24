@echo off
setlocal
cd /d "%~dp0.."
echo === AURA backend setup ===

REM 1. Find Python (prefer 3.13, then 3.12)
set PY=
py -3.13 --version >nul 2>&1 && set PY=py -3.13
if not defined PY (
  py -3.12 --version >nul 2>&1 && set PY=py -3.12
)
if not defined PY (
  python --version >nul 2>&1 && set PY=python
)
if not defined PY (
  echo [ERROR] Python not found. Install Python 3.13 and tick "Add to PATH".
  exit /b 1
)
echo Using: %PY%

REM 2. Create virtual environment
if not exist venv (
  echo Creating virtual environment...
  %PY% -m venv venv || (echo [ERROR] venv creation failed & exit /b 1)
) else (
  echo venv already exists - skipping.
)

REM 3. Install dependencies
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || (echo [ERROR] pip install failed & exit /b 1)

REM 4. Create .env from template if missing
if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example - open it and set ANTHROPIC_API_KEY.
) else (
  echo .env already exists - leaving it untouched.
)

REM 5. Download the Whisper speech-to-text model (WHISPER_MODEL in .env)
echo Downloading the Whisper model - the first run can take several minutes...
python scripts\transcribe.py --download || (echo [ERROR] Whisper model download failed & exit /b 1)

REM 6. Download the Piper text-to-speech voice (PIPER_VOICE in .env)
echo Downloading the Piper voice...
python scripts\speak.py --download || (echo [ERROR] Piper voice download failed & exit /b 1)

echo.
echo === Setup complete. Next: scripts\run.bat ===
endlocal
