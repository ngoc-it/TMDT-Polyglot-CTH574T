@echo off
chcp 65001 >nul
title Nexus Store - E-Commerce Distributed Server
echo ======================================================================
echo    KHOI DONG HE THONG THUONG MAI DIEN TU PHAN TAN (POLYGLOT)
echo ======================================================================
echo.
echo [1] Kiem tra moi truong Python ao (.venv)...
if not exist ".\.venv\Scripts\python.exe" (
    echo [LOI] Khong tim thay thu muc ao .venv! Vui long kiem tra lai.
    pause
    exit /b
)

echo [2] Dang khoi chay Web Server va Transactional Outbox Worker...
echo     - Truy cap tren may nay:  http://localhost:5000
echo     - Truy cap tu may khac:   http://IP_LAN_CUA_MAY:5000
echo.
echo Nhan Ctrl + C de dung server.
echo ======================================================================
echo.

.\.venv\Scripts\python.exe backend\app.py
pause
