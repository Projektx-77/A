@echo off
rem Server listens on all network addresses (0.0.0.0) so phones in the same
rem Wi-Fi can connect via this PC IP, e.g. http://192.168.1.10:8000
rem If Windows Firewall asks - allow access for private networks.
echo.
echo IP addresses of this PC (enter one of them in the phone app):
ipconfig | findstr /C:"IPv4"
echo.
python manage.py runserver 0.0.0.0:8000
