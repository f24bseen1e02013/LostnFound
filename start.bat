@echo off
REM Starts the Lost & Found backend and frontend. Double-click this file from the LostnFound folder.
REM Needs Python and Node 18+ installed.
cd /d "%~dp0"

echo === Setting up backend ===
cd backend
pip install -r requirements.txt
cd ..

echo === Setting up frontend ===
cd frontend
if not exist .env copy .env.example .env
call npm install
cd ..

echo === Starting servers in two new windows ===
start "Lost and Found - backend" cmd /k "cd /d %~dp0backend && uvicorn app.main:app --reload"
start "Lost and Found - frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

timeout /t 8 >nul
start http://localhost:5173
echo.
echo App: http://localhost:5173   API docs: http://127.0.0.1:8000/docs
echo Close the two server windows to stop.
pause
