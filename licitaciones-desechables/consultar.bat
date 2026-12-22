@echo off
REM Consulta la base historica sin usar Claude: doble clic y escribe un producto o el codigo de una compra.
cd /d "%~dp0"
set PYTHONUTF8=1
chcp 65001 >nul
:otra
set TEXTO=
set COSTO=
set PRESU=
echo.
set /p TEXTO=Producto o codigo de compra (Enter para salir): 
if not defined TEXTO exit /b 0
set TEXTO=%TEXTO:"=%
set /p PRESU=Presupuesto con IVA, sin puntos (Enter si no sabes): 
set /p COSTO=Tu costo neto total con flete, sin puntos (Enter si no sabes): 
set OPC=
if defined PRESU set OPC=--presupuesto %PRESU%
if defined COSTO set OPC=%OPC% --costo %COSTO%
python scripts\historico.py consulta "%TEXTO%" %OPC%
goto otra
