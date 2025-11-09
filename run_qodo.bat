@echo off
chcp 65001 > nul
echo.
echo Qodo AI System - Ultimate Edition
echo ========================================
echo    AI-Powered Development Ecosystem
echo ========================================
echo.
cd /d C:\Windows\System32\my-qodo-project
call venv\Scripts\activate.bat
python src\main_ultimate.py
pause
