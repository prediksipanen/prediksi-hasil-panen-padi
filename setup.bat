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

rem --- Cek panjang path folder (batas 260 karakter Windows) ---
rem File terpanjang di dalam .venv sekitar 166 karakter, jadi folder maksimal 90 karakter
rem kecuali dukungan path panjang Windows (LongPathsEnabled) sudah aktif.
set "LONGOK="
reg query "HKLM\SYSTEM\CurrentControlSet\Control\FileSystem" /v LongPathsEnabled 2>nul | find "0x1" >nul && set "LONGOK=1"
if not defined LONGOK (
    %PY% -c "import os,sys; n=len(os.getcwd()); sys.exit(0 if n<=90 else 3)"
    if errorlevel 3 goto :pathpanjang
)

rem --- 2. Buat virtual environment .venv ---
rem .venv yang sudah ada tapi rusak (misalnya instalasi sebelumnya terputus) dihapus lalu dibuat ulang
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import streamlit, streamlit.proto, sklearn, pandas, numpy, plotly, joblib" >nul 2>&1
    if errorlevel 1 (
        echo [2/3] .venv lama belum lengkap atau rusak, dihapus lalu dibuat ulang ...
        rmdir /s /q ".venv"
    )
)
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
    echo [GAGAL] Install library gagal. Lihat pesan error di atas.
    echo Penyebab umum: koneksi internet terputus, atau path folder terlalu panjang.
    echo Setelah diperbaiki, jalankan setup.bat lagi.
    goto :gagal
)

".venv\Scripts\python.exe" -c "import streamlit, streamlit.proto, sklearn, pandas, numpy, plotly, joblib; print('Cek library OK: streamlit', streamlit.__version__, '| scikit-learn', sklearn.__version__)"
if errorlevel 1 goto :gagal

echo.
echo ============================================================
echo   SETUP SELESAI. Jalankan aplikasi dengan run.bat
echo ============================================================
echo.
if /i not "%~1"=="/nopause" pause
endlocal
exit /b 0

:pathpanjang
echo [GAGAL] Lokasi folder terlalu panjang untuk Windows. Folder sekarang:
echo   %CD%
echo.
echo Pindahkan folder aplikasi ini ke lokasi yang lebih pendek, misalnya:
echo   C:\PrediksiPadi
echo lalu jalankan setup.bat lagi dari lokasi baru.
echo Jika sebelumnya sudah terbentuk folder .venv di lokasi lama, hapus saja.
goto :gagal

:gagal
echo.
if /i not "%~1"=="/nopause" pause
endlocal
exit /b 1
