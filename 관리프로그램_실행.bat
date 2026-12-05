@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 정건희 개인 아카이브 관리 프로그램 실행 중...
py manager\server.py
pause
