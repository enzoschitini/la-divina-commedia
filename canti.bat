@echo off
rem Uso: canti   (fa le domande)   oppure   canti purgatorio 11-20 sonnet
python "%~dp0canti.py" %*
if "%~1"=="" pause
