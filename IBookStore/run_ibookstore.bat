@echo off
chcp 65001 >nul
title IBookStore Polyglot - MySQL Group Replication + MongoDB Replica Set

cd /d "%~dp0\BookStore"

echo ======================================================================
echo    KHOI DONG IBOOKSTORE POLYGLOT (ASP.NET CORE 8 + MYSQL + MONGODB)
echo ======================================================================
echo  - Truy cap may nay:   http://localhost:5000
echo  - Truy cap ZeroTier:  http://10.179.137.150:5000
echo  - API Health:         http://localhost:5000/api/health
echo  - API Dashboard:      http://localhost:5000/api/admin/dashboard
echo  - Tai khoan Admin:    admin / 123
echo  - Tai khoan User:     nguyenvana / 123
echo ======================================================================
echo.

"C:\Program Files\dotnet\dotnet.exe" run --no-launch-profile
pause
