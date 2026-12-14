@echo off
chcp 65001 > nul
title ASSUREVER x MYBAKUP - Serveur Web et API OCR
color 0A

echo ===============================================================================
echo          ASSUREVER x MYBAKUP - SERVEUR UNIFIE (WEB + OCR + SQL SERVER)
echo ===============================================================================
echo.

echo [1/3] Nettoyage et liberation du port 4200 si deja utilise...
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr :4200 ^| findstr LISTENING') do (
    echo       Fermeture de l'ancien processus PID %%a sur le port 4200...
    taskkill /f /pid %%a >nul 2>&1
)

echo [2/3] Verification de Python...
set PYTHON_CMD=C:\Python314\python.exe
if not exist "%PYTHON_CMD%" set PYTHON_CMD=python

echo [3/3] Demarrage du serveur sur http://127.0.0.1:4200/ ...
echo       - Interface Web Angular : http://127.0.0.1:4200/
echo       - API Upload + OCR      : http://127.0.0.1:4200/api/upload
echo       - Synchronisation SQL   : MOH\MSSQLSERVER01 (Assurever_OCR_DB)
echo.
echo Ouverture automatique de votre navigateur dans 2 secondes...
start http://127.0.0.1:4200/
cd /d "%~dp0"
"%PYTHON_CMD%" server.py 4200

pause
