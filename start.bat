@echo off
title Local AI Server
echo ========================================
echo    Local AI Interface
echo ========================================
echo.
echo Starting Web Server...
echo Open your browser to: http://localhost:8000
echo.
echo Press Ctrl+C to stop the server.
echo ========================================
echo.

cd /d "%~dp0"
python server.py

pause
