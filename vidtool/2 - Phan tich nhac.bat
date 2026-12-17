@echo off
title Phan tich nhac trong _dau_vao
set "PATH=%PATH%;%LOCALAPPDATA%\Microsoft\WinGet\Links;%LOCALAPPDATA%\Programs\Python\Launcher;%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts"
set "DV=%~dp0..\_dau_vao"
py -3 "%~dp0dung_video.py" analyze "%DV%" -o "%DV%\phan_tich.json" --ai-text "%DV%\GUI_CHO_AI.txt"
if errorlevel 1 (
  echo.
  echo Loi khi phan tich. Da chay "1 - Cai dat (chay 1 lan).bat" chua?
  pause
  exit /b 1
)
start "" notepad "%DV%\GUI_CHO_AI.txt"
echo.
echo XONG. Da mo GUI_CHO_AI.txt: dan noi dung file nay vao AI, ngay sau PROMPT_cho_AI.txt.
pause
