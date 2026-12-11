@echo off
setlocal
cd /d "%~dp0.."

if not exist venv\Scripts\activate.bat (
  echo [ERROR] venv not found. Run scripts\setup.bat first.
  exit /b 1
)
if not exist .env (
  echo [ERROR] .env not found. Run scripts\setup.bat first, then set ANTHROPIC_API_KEY in .env.
  exit /b 1
)

call venv\Scripts\activate.bat
echo Starting Jarvis backend on http://localhost:11023  (health: /health)
uvicorn main:app --reload --port 11023
endlocal
