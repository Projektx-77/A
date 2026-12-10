@echo off
rem Ustanovka "servera dilera" na kompyutere dilera (odin raz).
rem Nuzhen Python 3.11+ (https://www.python.org, galochka "Add to PATH").
echo.
echo === Ustanovka servera dilera ===
python -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo.
set /p CENTRAL=Adres centralnogo servera (naprimer https://example.com): 
set /p DEALER=Login dilera: 
python manage.py node_setup --central %CENTRAL% --username %DEALER%
if errorlevel 1 goto fail
echo.
echo Gotovo! Zapuskayte run_dealer_node.bat
pause
exit /b 0
:fail
echo Oshibka ustanovki. Proverte internet i dannye dilera.
pause
exit /b 1
