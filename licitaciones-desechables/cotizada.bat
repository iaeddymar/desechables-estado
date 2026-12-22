@echo off
REM Anota una cotizacion que ya enviaste, para que el radar te avise si pasa a segundo llamado. Doble clic.
cd /d "%~dp0"
set PYTHONUTF8=1
chcp 65001 >nul
:otra
set COD=
set PRECIO=
echo.
set /p COD=Codigo de la compra que cotizaste (Enter para salir): 
if not defined COD exit /b 0
set /p PRECIO=Precio total que ofertaste, con IVA: 
if not defined PRECIO goto otra
set COD=%COD:"=%
set PRECIO=%PRECIO:"=%
python scripts\sistema.py enviada "%COD%" "%PRECIO%"
goto otra
