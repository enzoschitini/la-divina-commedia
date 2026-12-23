@echo off
setlocal
title La Divina Commedia - server locale
set "PORTA=8000"
set "URL=http://localhost:%PORTA%/"

rem Porta gia' occupata (un server e' gia' acceso): apro solo il browser.
netstat -ano -p TCP | findstr /r /c:":%PORTA%  *0\.0\.0\.0:0 " >nul
if not errorlevel 1 goto occupata

where python >nul 2>nul
if errorlevel 1 goto nopython

echo.
echo   Sito acceso su %URL%
echo   Lascia aperta questa finestra mentre usi il sito.
echo   Per chiuderlo: chiudi questa finestra (oppure premi Ctrl+C).
echo.

rem Il browser si apre dopo un paio di secondi, quando il server e' pronto.
start "" /b cmd /c "ping -n 3 127.0.0.1 >nul & start %URL%"
python -m http.server %PORTA% --bind 127.0.0.1 --directory "%~dp0sito web"

echo.
echo   Il server si e' fermato. Se sopra c'e' un errore, leggilo prima di chiudere.
pause
exit /b

:occupata
echo.
echo   La porta %PORTA% e' gia' in uso: probabilmente il sito e' gia' acceso in un'altra finestra.
echo   Apro il browser su %URL%
echo   Se la pagina non e' quella giusta, chiudi l'altro programma e rilancia questo file.
echo.
start "" %URL%
pause
exit /b

:nopython
echo.
echo   ERRORE: Python non trovato. Installalo da https://www.python.org/ e riprova.
echo.
pause
exit /b 1
