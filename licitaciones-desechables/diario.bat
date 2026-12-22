@echo off
REM Loop B diario: radar + modo sombra + ganadores desde ordenes de compra + auditoria + aviso Telegram.
REM Lo corre el Programador de tareas de Windows. El ticket sale de la variable de usuario MP_TICKET.
cd /d "%~dp0"
set PYTHONUTF8=1
if /i "%~1"=="pasada" goto pasada
REM --- Una vez al dia: la tarea tambien se dispara al iniciar sesion y al salir de suspension.
REM El dia se marca como hecho solo si la busqueda funciono; si falla, reintenta en la proxima conexion.
if exist trabajo\ultima_corrida.txt set /p ULTIMA=<trabajo\ultima_corrida.txt
if "%ULTIMA%"=="%date%" exit /b 0
echo ==== %date% %time% >> trabajo\diario.log
REM Al despertar el PC el internet tarda: hasta 4 intentos, 3 minutos entre cada uno.
set INTENTO=0
:radar
set /a INTENTO+=1
python scripts\radar.py buscar --fuente api --dias 7 >> trabajo\diario.log 2>&1
set RADAR=%errorlevel%
if not "%RADAR%"=="0" if %INTENTO% lss 4 (
  echo Reintento %INTENTO% en 3 minutos >> trabajo\diario.log
  timeout /t 180 /nobreak >nul
  goto radar
)
if "%RADAR%"=="0" echo %date%> trabajo\ultima_corrida.txt
python scripts\sistema.py diario --dias 3 >> trabajo\diario.log 2>&1
python scripts\historico.py seguimiento >> trabajo\diario.log 2>&1
python scripts\avisar.py %RADAR% >> trabajo\diario.log 2>&1
REM Resumen corto del dia (COTIZAR/REVISAR/PASAR, relleno, compras que vuelven) y, una vez por semana, costos meta. Sin Claude.
python scripts\analisis.py resumen >> trabajo\diario.log 2>&1
python scripts\analisis.py costos-meta >> trabajo\diario.log 2>&1
REM Al final, para no atrasar el aviso: datos abiertos nuevos y fichas de las compras abiertas (sin Claude).
python scripts\historico.py actualizar >> trabajo\diario.log 2>&1
exit /b 0

REM Pasadas de 11:00, 14:30 y 17:30 (tarea "Radar desechables pasadas"): busca, simula precio y avisa solo lo NUEVO.
:pasada
REM Registro propio: la corrida diaria puede seguir en marcha y Windows no deja que dos escriban en diario.log.
REM Si la corrida de la manana no ha funcionado hoy, se corre esa (si ya esta en marcha, Windows no la duplica).
if exist trabajo\ultima_corrida.txt set /p ULTIMA=<trabajo\ultima_corrida.txt
if not "%ULTIMA%"=="%date%" (
  schtasks /run /tn "Radar desechables diario" >nul
  exit /b 0
)
echo ==== pasada %date% %time% >> trabajo\pasadas.log
python scripts\radar.py buscar --fuente api --dias 7 >> trabajo\pasadas.log 2>&1
if errorlevel 1 exit /b 1
python scripts\sistema.py shadow --dias 1 --max-paginas 40 >> trabajo\pasadas.log 2>&1
python scripts\avisar.py 0 --solo-nuevas >> trabajo\pasadas.log 2>&1
python scripts\analisis.py resumen >> trabajo\pasadas.log 2>&1
