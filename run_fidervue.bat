@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto :failed
)
".venv\Scripts\python.exe" -c "import fastapi, uvicorn, sklearn, numpy, pydantic, httpx, tzdata" >nul 2>nul
if errorlevel 1 (
  echo Installing FIDERVUE dependencies. First start requires internet access.
  ".venv\Scripts\python.exe" -m pip install -r backend\requirements.txt
  if errorlevel 1 goto :failed
)
echo.
echo FIDERVUE - local simulated financial security
echo Open http://127.0.0.1:8000 in Chrome once the server starts.
echo Press Ctrl+C to stop.
cd backend
"..\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
if errorlevel 1 goto :failed
exit /b 0
:failed
echo FIDERVUE failed to start. Verify Python 3.11 or 3.12 and read README.md.
pause
exit /b 1
