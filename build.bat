@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在同步 LOGO 並打包 EXE ...
py -3 scripts\build_release.py
if errorlevel 1 goto :fail

echo.
echo 完成：dist\YY-Toolkit.exe
goto :end

:fail
echo 打包失敗。
exit /b 1

:end
pause
