@echo off
chcp 65001 >nul
title 知时节 - 大学生活动日历平台

echo.
echo ========================================
echo   知时节 SeasonSense 大学生活动日历平台
echo ========================================
echo.

REM 切换到脚本所在目录（即项目根目录）
cd /d "%~dp0"

REM 检查 Python 是否可用
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.10+
    echo 下载地址：https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查虚拟环境是否存在
if not exist "deps\venv\Scripts\python.exe" (
    echo [信息] 正在创建 Python 虚拟环境...
    python -m venv deps\venv
    if %errorlevel% neq 0 (
        echo [错误] 虚拟环境创建失败
        pause
        exit /b 1
    )
    echo [信息] 虚拟环境创建完成
)

REM 激活虚拟环境
call deps\venv\Scripts\activate.bat

REM 检查并安装依赖
echo [信息] 正在检查依赖...
pip install -r requirements.txt -q
if %errorlevel% neq 0 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)

REM 确保必要的目录存在
if not exist "logs" mkdir logs
if not exist "uploads" mkdir uploads
if not exist "database" mkdir database

REM 启动服务器
echo.
echo [信息] 正在启动服务器...
echo.
python -m backend.main

if %errorlevel% neq 0 (
    echo.
    echo [错误] 服务器启动失败
    pause
    exit /b 1
)

pause