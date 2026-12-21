@echo off
chcp 65001 > nul
title Метод сканирования
python "%~dp0scanning_method_app.py"
pause
