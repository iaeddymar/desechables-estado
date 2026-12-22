# Crea/actualiza la tarea "Radar desechables diario": 8:00, al iniciar sesion y al salir de suspension,
# y si se omitio la hora corre apenas pueda. diario.bat evita correr dos veces el mismo dia.
$bat = Join-Path $PSScriptRoot 'diario.bat'
$user = "$env:USERDOMAIN\$env:USERNAME"
$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-12-16T08:00:00</StartBoundary>
      <ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay>
    </CalendarTrigger>
    <LogonTrigger><UserId>$user</UserId><Delay>PT2M</Delay></LogonTrigger>
    <EventTrigger>
      <Subscription>&lt;QueryList&gt;&lt;Query Id="0" Path="System"&gt;&lt;Select Path="System"&gt;*[System[Provider[@Name='Microsoft-Windows-Power-Troubleshooter'] and EventID=1]]&lt;/Select&gt;&lt;/Query&gt;&lt;/QueryList&gt;</Subscription>
      <Delay>PT2M</Delay>
    </EventTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author"><UserId>$user</UserId><LogonType>InteractiveToken</LogonType></Principal>
  </Principals>
  <Settings>
    <StartWhenAvailable>true</StartWhenAvailable>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>"$bat"</Command><WorkingDirectory>$PSScriptRoot</WorkingDirectory></Exec>
  </Actions>
</Task>
"@
Register-ScheduledTask -TaskName 'Radar desechables diario' -Xml $xml -Force | Out-Null

# Pasadas de 11:00, 14:30 y 17:30, todos los dias: avisan solo lo nuevo. Si el PC estaba suspendido, corre al despertar.
$a = New-ScheduledTaskAction -Execute $bat -Argument 'pasada' -WorkingDirectory $PSScriptRoot
$t = '11:00', '14:30', '17:30' | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RunOnlyIfNetworkAvailable -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName 'Radar desechables pasadas' -Action $a -Trigger $t -Settings $s -Force | Out-Null
# La reemplaza: antes habia una sola segunda pasada, a las 12:30.
Unregister-ScheduledTask -TaskName 'Radar desechables mediodia' -Confirm:$false -ErrorAction SilentlyContinue
