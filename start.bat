@echo off
title SANAD Inventory Optimization

echo ========================================
echo   SANAD Inventory Optimization System
echo ========================================
echo.

echo Starting Backend Server...
cd /d "%~dp0backend"
start "SANAD Backend" cmd /k "title SANAD Backend && python main.py"

:: Wait for backend to start
timeout /t 2 /nobreak >nul

echo Starting Frontend Server...
cd /d "%~dp0frontend"
start "SANAD Frontend" cmd /k "title SANAD Frontend && npm run dev"

:: Wait for frontend to start
timeout /t 3 /nobreak >nul

echo.
echo ========================================
echo   Servers Started!
echo ========================================
echo.
echo   Frontend: http://localhost:5173
echo   Backend:  http://localhost:8000
echo.

:: Open browser
start http://localhost:5173

exit
