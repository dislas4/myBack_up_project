@echo off
chcp 65001 > nul
echo =====================================================================
echo  Lancement de l'Interface Web Angular (Assurever x MyBakup)
echo =====================================================================
echo.

set PATH=C:\npm-global;C:\Program Files\nodejs;C:\Windows\System32;C:\Windows;%PATH%

cd /d "%~dp0assurance-ocr-web"

echo Verification des dependances...
if not exist "node_modules" (
    echo Installation initiale des modules npm...
    call npm install
)

echo.
echo Demarrage du serveur de developpement Angular...
echo L'application s'ouvrira automatiquement a l'adresse : http://localhost:4200/
echo.
echo Pour arreter le serveur, appuyez sur Ctrl + C.
echo =====================================================================
echo.

call npx ng serve --open --port 4200

pause

