@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动 商科奶娃 ...
python app.py
pause
