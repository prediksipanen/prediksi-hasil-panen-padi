@echo off
setlocal
title Prediksi Hasil Panen Padi Sumatera
cd /d "%~dp0"

rem Kalau belum pernah setup, atau library di .venv belum lengkap/rusak,
rem jalankan setup.bat dulu secara otomatis
set "PERLU_SETUP="
if not exist ".venv\Scripts\python.exe" set "PERLU_SETUP=1"
if not defined PERLU_SETUP (
    ".venv\Scripts\python.exe" -c "import streamlit, streamlit.proto, sklearn, pandas, numpy, plotly, joblib" >nul 2>&1
    if errorlevel 1 (
        echo Library di .venv belum lengkap atau rusak.
        set "PERLU_SETUP=1"
    )
)
if defined PERLU_SETUP (
    echo Menjalankan setup.bat dulu ...
    echo.
    call "%~dp0setup.bat" /nopause
    if errorlevel 1 (
        echo [GAGAL] Setup belum berhasil. Perbaiki error di atas lalu coba lagi.
        pause
        exit /b 1
    )
)

set "PORT=8501"
if not "%~1"=="" set "PORT=%~1"

echo ============================================================
echo   Menjalankan aplikasi Prediksi Hasil Panen Padi Sumatera
echo   Buka di browser : http://localhost:%PORT%
echo   Untuk berhenti  : tekan Ctrl+C di jendela ini
echo ============================================================
echo.

rem Buka browser otomatis beberapa detik setelah server menyala
if /i not "%NO_BROWSER%"=="1" start "" /min cmd /c "timeout /t 6 /nobreak >nul & start "" http://localhost:%PORT%"

".venv\Scripts\python.exe" -m streamlit run streamlit_app.py --server.port %PORT% --server.headless true
if errorlevel 1 (
    echo.
    echo [GAGAL] Aplikasi berhenti karena error. Kalau port %PORT% sedang dipakai,
    echo jalankan dengan port lain, contoh:  run.bat 8502
    pause
)
endlocal
