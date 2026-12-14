@echo off
chcp 65001 > nul
echo =====================================================================
echo  Extraction OCR & Parsing des Documents d'Assurance vers Excel
echo =====================================================================
echo.

set PYTHON_CMD=C:\Python314\python.exe

if not exist "%PYTHON_CMD%" (
    set PYTHON_CMD=python
)

echo Execution du modele d'extraction...
"%PYTHON_CMD%" "%~dp0ocr_extractor_model.py" --input-dir "%~dp0." --output "%~dp0Extraction_Assurever_MyBakup.xlsx"

echo.
if %ERRORLEVEL% EQU 0 (
    echo =====================================================================
    echo [SUCCES] L'extraction est terminee avec succes !
    echo Le fichier Excel a ete genere :
    echo %~dp0Extraction_Assurever_MyBakup.xlsx
    echo =====================================================================
) else (
    echo [ERREUR] Une erreur est survenue lors de l'extraction.
)
echo.
pause

