@echo off
chcp 65001 >nul
title SENZO - Start
cd /d "%~dp0"
echo ==========================================
echo   SENZO - Your computer, by voice
echo ==========================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Python nahi mila.
    echo Python install karo: https://www.python.org/downloads/
    echo Install karte waqt "Add python.exe to PATH" lazmi tick karna.
    pause
    exit /b 1
  )
  set "PY=python"
)

if not exist ".venv\Scripts\python.exe" (
  echo [1/3] Pehli dafa setup ho raha hai, venv ban raha hai...
  %PY% -m venv .venv
  if errorlevel 1 goto :fail
)

echo [2/3] Zaroori cheezen install/check ho rahi hain...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install -r requirements-control.txt
if errorlevel 1 echo [WARN] Mouse/keyboard control wala hissa install nahi hua, SENZO DRY-RUN mein chalega.

echo [3/3] SENZO start ho raha hai...
echo Browser khud khul jayega: http://127.0.0.1:8765
echo Band karne ke liye is window mein Ctrl+C dabao.
echo.
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8765"
".venv\Scripts\python.exe" run.py
pause
exit /b 0

:fail
echo.
echo [ERROR] Setup ruk gaya. Upar wala error parho, internet check karo, phir dobara double-click karo.
pause
exit /b 1
