@echo off
chcp 65001 >nul
cd /d "%~dp0"
"C:\Users\Mykola\AppData\Local\Programs\Python\Python312\python.exe" tree_visualizer.py
pause
