@echo off
title Render video playlist
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0render_video.ps1"
echo.
pause
