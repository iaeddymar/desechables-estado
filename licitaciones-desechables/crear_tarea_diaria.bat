@echo off
REM Crea la tarea diaria (8:00 + al iniciar sesion + al salir de suspension). Doble clic para ejecutar.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_tarea.ps1"
if errorlevel 1 (
  echo.
  echo No se pudo crear la tarea. Copia este mensaje y enviaselo a Claude.
) else (
  echo.
  echo Listo: "Radar desechables diario" corre a las 8:00 (o al encender el PC) y "Radar desechables pasadas" a las 11:00, 14:30 y 17:30.
  schtasks /query /tn "Radar desechables diario"
)
echo.
pause
