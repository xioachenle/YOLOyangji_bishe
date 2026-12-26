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
title 散养鸡健康监测系统 - 小程序联调服务（局域网）
echo 正在启动小程序联调服务（监听局域网，供手机真机预览使用）。
echo 微信开发者工具模拟器联调请改用“启动系统.bat”，无需本方式。
echo 请保持此窗口打开，关闭窗口即可停止服务。
if not exist "05-运行环境\runtime\python.exe" goto missing
if not exist "04-源码\launch.py" goto missing
cd /d "04-源码" || goto missing
"..\05-运行环境\runtime\python.exe" -B launch.py --lan --no-open
set "RC=%errorlevel%"
pause
exit /b %RC%
:missing
echo 未找到运行环境或源码，请完整解压整个便携包后重试。
pause
exit /b 1
