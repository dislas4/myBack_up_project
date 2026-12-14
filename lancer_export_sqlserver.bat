@echo off
chcp 65001 > nul
echo =====================================================================
echo  Export des Documents & Extractions vers SQL Server (SSMS)
echo  Serveur : MOH\MSSQLSERVER01 ^| Base : Assurever_OCR_DB
echo =====================================================================
echo.

set PYTHON_CMD=C:\Python314\python.exe

if not exist "%PYTHON_CMD%" (
    set PYTHON_CMD=python
)

echo Connexion et insertion des donnees dans SQL Server...
"%PYTHON_CMD%" "%~dp0export_to_sqlserver.py"

echo.
pause

