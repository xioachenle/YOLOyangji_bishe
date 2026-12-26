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
title 散养鸡生长状态健康检测系统
echo 备份并重建全部演示数据。
echo 请先关闭正在运行的系统。
cd /d "04-源码" || exit /b 1
"..\05-运行环境\runtime\python.exe" -B reset_demo.py
pause