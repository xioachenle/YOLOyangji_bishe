@echo off
chcp 936 >nul
setlocal
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=gbk:replace"
set "FARM_DATA="
set "PORT=5000"
title 散养鸡生长状态健康监测系统
echo 正在启动本地服务，请保持此窗口打开。
echo 首次识别会加载模型。关闭窗口即可停止服务。
if not exist "05-运行环境\runtime\python.exe" goto missing
if not exist "04-源码\launch.py" goto missing
cd /d "04-源码" || goto missing
set "FLAG="
if /i "%~1"=="--no-open" set "FLAG=--no-open"
"..\05-运行环境\runtime\python.exe" -B launch.py %FLAG%
set "RC=%errorlevel%"
if not "%RC%"=="0" if not defined FLAG pause
exit /b %RC%
:missing
echo 未找到运行环境或源码，请完整解压整个便携包后重试。
if /i not "%~1"=="--no-open" pause
exit /b 1