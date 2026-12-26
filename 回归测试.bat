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
set "REAL_TEST=1"
title 隔离回归测试
echo 正在运行隔离回归测试，请稍候。测试使用临时数据。
if not exist "05-运行环境\runtime\python.exe" goto missing
if not exist "04-源码\launch.py" goto missing
cd /d "04-源码" || goto missing
"..\05-运行环境\runtime\python.exe" -B -m unittest discover -s tests -v
set "RC=%errorlevel%"
if /i not "%~1"=="--quiet" pause
exit /b %RC%
:missing
echo 未找到运行环境或源码，请完整解压整个便携包后重试。
if /i not "%~1"=="--quiet" pause
exit /b 1