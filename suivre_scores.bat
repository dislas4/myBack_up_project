@echo off
chcp 65001 > nul
title Suivi des Scores de Confiance OCR
color 0A

set PYTHON_CMD=C:\Python314\python.exe
if not exist "%PYTHON_CMD%" set PYTHON_CMD=python

echo =====================================================================
echo  AFFICHAGE DU TABLEAU DES SCORES DE CONFIANCE OCR
echo =====================================================================
echo.
"%PYTHON_CMD%" "%~dp0suivre_scores.py"
echo.
echo =====================================================================
echo Options disponibles :
echo  - Pour surveiller en direct : python suivre_scores.py --watch
echo  - Pour tester un fichier    : python suivre_scores.py --file "test.pdf"
echo =====================================================================
echo.
pause

