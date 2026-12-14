@echo off
chcp 65001 > nul
title ASSUREVER x MYBAKUP - Lancement Complet du Projet
color 0B

echo ===============================================================================
echo          ASSUREVER x MYBAKUP - LANCEMENT COMPLET DU PROJET
echo ===============================================================================
echo.

set PYTHON_CMD=C:\Python314\python.exe
if not exist "%PYTHON_CMD%" set PYTHON_CMD=python
set PATH=C:\npm-global;C:\Program Files\nodejs;C:\Windows\System32;C:\Windows;%PATH%

:: Liberation automatique du port 4200 s'il etait reste ouvert
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| findstr :4200 ^| findstr LISTENING') do (
    taskkill /f /pid %%a >nul 2>&1
)

:: -------------------------------------------------------------------------
:: ETAPE 1 : EXTRACTION OCR (DOCX, PDF, IMAGES) ET GENERATION EXCEL
:: -------------------------------------------------------------------------
echo [1/3] Execution du modele OCR sur l'ensemble des documents...
echo       Fichiers pris en charge : .docx, .pdf, .png, .jpg
"%PYTHON_CMD%" "%~dp0ocr_extractor_model.py" --input-dir "%~dp0." --output "%~dp0Extraction_Assurever_MyBakup.xlsx"
if %ERRORLEVEL% NEQ 0 (
    echo [ATTENTION] Avertissement lors de la generation du classeur Excel.
) else (
    echo [SUCCES] Classeur Excel genere : %~dp0Extraction_Assurever_MyBakup.xlsx
)
echo.

:: -------------------------------------------------------------------------
:: ETAPE 2 : EXPORT ET SYNCHRONISATION SQL SERVER (SSMS)
:: -------------------------------------------------------------------------
echo [2/3] Synchronisation avec SQL Server (MOH\MSSQLSERVER01)...
echo       Base de donnees : Assurever_OCR_DB
"%PYTHON_CMD%" "%~dp0export_to_sqlserver.py"
if %ERRORLEVEL% NEQ 0 (
    echo [ATTENTION] Verifiez que l'instance SQL Server MOH\MSSQLSERVER01 est bien demarree.
) else (
    echo [SUCCES] Base de donnees SQL Server mise a jour avec succes !
)
echo.

:: -------------------------------------------------------------------------
:: ETAPE 3 : DEMARRAGE DU SERVEUR WEB ET DE L'INTERFACE ANGULAR
:: -------------------------------------------------------------------------
echo [3/3] Demarrage du serveur Web et de l'interface Angular...
echo       Accessible sur : http://127.0.0.1:4200/
echo.

set DIST_DIR=%~dp0assurance-ocr-web\dist\assurance-ocr-web\browser

if exist "%DIST_DIR%" (
    echo [INFO] Demarrage du serveur unifie avec API OCR dynamique...
    start http://127.0.0.1:4200/
    cd /d "%~dp0"
    "%PYTHON_CMD%" server.py 4200
) else (
    echo [INFO] Construction du projet Angular puis lancement...
    cd /d "%~dp0assurance-ocr-web"
    call npx ng build
    cd /d "%~dp0"
    start http://127.0.0.1:4200/
    "%PYTHON_CMD%" server.py 4200
)

echo.
pause
