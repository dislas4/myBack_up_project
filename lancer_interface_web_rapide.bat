@echo off
chcp 65001 > nul
echo =====================================================================
echo  Lancement Ultra-Rapide de l'Interface Web Angular (Version Compilee)
echo =====================================================================
echo.

set DIST_DIR=%~dp0assurance-ocr-web\dist\assurance-ocr-web\browser

if not exist "%DIST_DIR%" (
    echo Compilation en cours...
    cd /d "%~dp0assurance-ocr-web"
    call npx ng build
)

echo Demarrage du serveur web local sur le port 4200...
echo.
echo Ouverture automatique de votre navigateur : http://localhost:4200/
echo.
start http://localhost:4200/

cd /d "%DIST_DIR%"
python -m http.server 4200

pause

