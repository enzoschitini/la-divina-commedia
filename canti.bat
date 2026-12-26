@echo off
rem Uso: canti   (fa le domande)   oppure   canti purgatorio 11-20 sonnet
chcp 65001 >nul
python "%~dp0canti.py" %*
if "%~1"=="" pause
