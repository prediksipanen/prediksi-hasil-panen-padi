@echo off
setlocal
title Setup - Prediksi Hasil Panen Padi Sumatera
cd /d "%~dp0"

echo ============================================================
echo   SETUP APLIKASI PREDIKSI HASIL PANEN PADI SUMATERA
echo ============================================================
echo.

rem --- 1. Cari Python (utama 3.12, cadangan versi 3 lain) ---
set "PY="
py -3.12 --version >nul 2>&1 && set "PY=py -3.12"
if not defined PY ( py -3 --version >nul 2>&1 && set "PY=py -3" )
if not defined PY ( python --version >nul 2>&1 && set "PY=python" )
if not defined PY (
    echo [GAGAL] Python tidak ditemukan.
    echo Install Python 3.12 dari https://www.python.org/downloads/
    echo dan centang "Add python.exe to PATH" saat instalasi.
    goto :gagal
)

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
    echo [GAGAL] Versi Python terlalu lama. Dibutuhkan Python 3.11 atau lebih baru, disarankan 3.12.
    %PY% --version
    goto :gagal
)
echo [1/3] Python ditemukan:
%PY% --version
echo.

rem --- 2. Buat virtual environment .venv ---
if exist ".venv\Scripts\python.exe" (
    echo [2/3] Virtual environment .venv sudah ada, dipakai ulang.
) else (
    echo [2/3] Membuat virtual environment .venv ...
    %PY% -m venv .venv
    if errorlevel 1 (
        echo [GAGAL] Tidak bisa membuat virtual environment.
        goto :gagal
    )
)
echo.

rem --- 3. Install library sesuai requirements.txt ---
echo [3/3] Menginstall library, butuh koneksi internet, sekitar 2-5 menit ...
".venv\Scripts\python.exe" -m pip install --upgrade pip --disable-pip-version-check -q
".venv\Scripts\python.exe" -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 (
    echo [GAGAL] Install library gagal. Cek koneksi internet lalu jalankan setup.bat lagi.
    goto :gagal
)

".venv\Scripts\python.exe" -c "import streamlit, sklearn, pandas, plotly, joblib; print('Cek library OK: streamlit', streamlit.__version__, '| scikit-learn', sklearn.__version__)"
if errorlevel 1 goto :gagal

echo.
echo ============================================================
echo   SETUP SELESAI. Jalankan aplikasi dengan run.bat
echo ============================================================
echo.
if /i not "%~1"=="/nopause" pause
endlocal
exit /b 0

:gagal
echo.
if /i not "%~1"=="/nopause" pause
endlocal
exit /b 1
