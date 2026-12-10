@echo off
rem Server dilera: panel React i telefony rabotayut bez interneta.
rem Pri poyavlenii interneta dannye sami uhodyat na centralnyj server.
set NODE_ROLE=local
echo.
echo Panel dilera: http://localhost:8000
echo Adres dlya telefonov (Wi-Fi):
ipconfig | findstr /C:"IPv4"
echo   (port 8000, naprimer 192.168.1.10:8000)
echo.
start "" http://localhost:8000
python manage.py runserver 0.0.0.0:8000 --noreload
