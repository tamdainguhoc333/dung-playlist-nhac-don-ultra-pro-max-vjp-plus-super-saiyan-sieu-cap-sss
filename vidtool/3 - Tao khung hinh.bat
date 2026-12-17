@echo off
title Tao khung hinh tu project.json
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links;%LOCALAPPDATA%\Programs\Python\Launcher;%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts"
set "DV=%~dp0..\_dau_vao"
if not exist "%DV%\project.json" (
  echo Chua co file _dau_vao\project.json. Hay luu khoi code JSON ma AI tra ve vao file do.
  pause
  exit /b 1
)
py -3 "%~dp0dung_video.py" build "%DV%\project.json" --open
if errorlevel 1 (
  echo.
  echo Loi khi tao khung hinh. Chup man hinh gui AI de sua project.json.
  pause
  exit /b 1
)
echo.
echo XONG. Thu muc du an vua mo ra: xem thumbnail.jpg, roi bam dup "Render video.bat" trong do.
pause
