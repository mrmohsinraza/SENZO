@echo off
chcp 65001 >nul
title SENZO - Desktop App Build
cd /d "%~dp0"
echo ==========================================
echo   SENZO Desktop App - Ek Double-Click Build
echo ==========================================
echo Pehli dafa 10 se 30 minute lag sakte hain.
echo Internet ON rakho. Window band mat karna.
echo.

where winget >nul 2>nul
if errorlevel 1 (
  echo [ERROR] winget nahi mila. Microsoft Store se "App Installer" update karo, phir dobara chalao.
  pause
  exit /b 1
)

echo [1/6] Python check/install...
where py >nul 2>nul
if errorlevel 1 (
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
)

echo [2/6] Rust check/install...
where cargo >nul 2>nul
if errorlevel 1 (
  winget install -e --id Rustlang.Rustup --accept-source-agreements --accept-package-agreements
)
set "PATH=%USERPROFILE%\.cargo\bin;%PATH%"

where rustup >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Rust install ke baad bhi rustup nahi mila.
  echo Computer restart karke ye file dobara double-click karo.
  pause
  exit /b 1
)
rustup default stable

echo [3/6] Microsoft C++ Build Tools check/install...
echo Ye Tauri ke liye lazmi hai, pehli dafa bara download hoga.
winget install -e --id Microsoft.VisualStudio.2022.BuildTools --accept-source-agreements --accept-package-agreements --override "--quiet --wait --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"

echo [4/6] WebView2 check/install...
winget install -e --id Microsoft.EdgeWebView2Runtime --accept-source-agreements --accept-package-agreements

echo [5/6] Tauri CLI check/install...
cargo tauri --version >nul 2>nul
if errorlevel 1 (
  cargo install tauri-cli --version "^2" --locked
  if errorlevel 1 goto :fail
)

echo [6/6] SENZO app build ho rahi hai...
cd /d "%~dp0desktop"
cargo tauri build
if errorlevel 1 goto :fail

echo.
echo ==========================================
echo   BUILD HO GAYA
echo ==========================================
echo Installer yahan hai:
echo %~dp0desktop\src-tauri\target\release\bundle
echo.
start "" "%~dp0desktop\src-tauri\target\release\bundle"
echo Pehle backend ke liye 1-START-SENZO.bat chalao, phir installer se SENZO install karke kholo.
pause
exit /b 0

:fail
echo.
echo [ERROR] Build ruk gaya. Upar wala error screenshot bhej do, fix kar dunga.
pause
exit /b 1
