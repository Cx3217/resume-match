@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================
echo   AI 招聘 - 简历解析与岗位匹配助手
echo ============================================================
python start.py %*
if errorlevel 1 (
    echo.
    echo 启动失败。首次运行请执行： start.bat --install
    pause
)
