<#
.SYNOPSIS
  Start, stop and inspect background processes on Windows.
.DESCRIPTION
  broker    local MQTT broker           127.0.0.1:1883
  mailpit   development mail catcher    127.0.0.1:1025 (SMTP), http://127.0.0.1:8025 (inbox)
  backend   FastAPI + MQTT gateway      http://127.0.0.1:8000
  web       Vite dev server             http://localhost:5173

  Usage:
    tools/stack.ps1 [start|stop|restart|status|logs|reset] [service ...]   (default: start)
#>
param(
  [Parameter(Position = 0)]
  [string]$Command = "start",

  [Parameter(Position = 1, ValueFromRemainingArguments = $true)]
  [string[]]$Services,

  [switch]$NoReset,  # kept for old habits: keeping the data is now the default
  [switch]$Reset,
  [switch]$Lan  # open the API to phones and computers on the local network
)

$ErrorActionPreference = "Continue"
if ($Lan) { $env:BACKEND_HOST = "0.0.0.0" }
$taskRoot = Split-Path -Parent $PSScriptRoot
$run = Join-Path $taskRoot ".run"
$ALL = @("broker", "mailpit", "backend", "web")

function Get-ServicePort([string]$name) {
  switch ($name) {
    "broker"   { return 1883 }
    "mailpit"  { return 1025 }
    "backend"  { return 8000 }
    "web" { return 5173 }
    default    { return 0 }
  }
}

function Get-ServiceUrl([string]$name) {
  switch ($name) {
    "broker"   { return "mqtt://127.0.0.1:1883" }
    "mailpit"  { return "http://127.0.0.1:8025" }
    "backend"  { return "http://127.0.0.1:8000" }
    "web" { return "http://localhost:5173" }
    default    { return "" }
  }
}

function Get-AllListenerPids([string]$name) {
  $ports = @((Get-ServicePort $name))
  if ($name -eq "mailpit") { $ports += 8025 }
  $pids = @()
  foreach ($pt in $ports) {
    $conns = Get-NetTCPConnection -LocalPort $pt -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
      $pids += ($conns | Select-Object -ExpandProperty OwningProcess -Unique)
    }
  }
  return ($pids | Select-Object -Unique)
}

function Get-ListenerPid([string]$name) {
  $pids = Get-AllListenerPids $name
  if ($pids.Count -gt 0) { return $pids[0] }
  return $null
}

function Test-IsListening([string]$name) {
  $pids = Get-AllListenerPids $name
  return ($pids.Count -gt 0)
}

function Test-CheckPreconditions([string]$name, [bool]$isExplicit) {
  $py = Join-Path $taskRoot "backend/backend/.venv/Scripts/python.exe"
  $pyStandard = Join-Path $taskRoot "backend/.venv/Scripts/python.exe"
  switch ($name) {
    { $_ -in "broker", "backend" } {
      if ((-not (Test-Path $pyStandard)) -and (-not (Test-Path $py))) {
        Write-Host "  ${name}: backend/.venv missing! Running '.\tools\dev.ps1 setup'..." -ForegroundColor Cyan
        Push-Location $taskRoot
        try {
          & powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$taskRoot\tools\dev.ps1" setup
        } finally {
          Pop-Location
        }
        if ((-not (Test-Path $pyStandard)) -and (-not (Test-Path $py))) {
          Write-Host "  ${name}: backend setup failed; check requirements" -ForegroundColor Red
          return $false
        }
      }
    }
    "mailpit" {
      $hasMailpit = (Get-Command mailpit.exe -ErrorAction SilentlyContinue)
      if (-not $hasMailpit) {
        $cands = @(
          "$env:LOCALAPPDATA\mailpit\mailpit.exe",
          "$env:USERPROFILE\.local\bin\mailpit.exe",
          "$env:ProgramFiles\mailpit\mailpit.exe",
          "$taskRoot\.tools\mailpit\mailpit.exe",
          "$env:LOCALAPPDATA\Microsoft\WindowsApps\mailpit.exe"
        )
        $found = $false
        foreach ($c in $cands) { if (Test-Path $c) { $found = $true; break } }
        if (-not $found) {
          if ($isExplicit) {
            Write-Host "  mailpit: mailpit.exe not installed (optional, see connectivity/mail/mailpit.ps1)" -ForegroundColor Yellow
            return $false
          } else {
            Write-Host "  mailpit: skipped (optional; mailpit.exe not installed)" -ForegroundColor DarkGray
            return $false
          }
        }
      }
    }
    "web" {
      $nm = Join-Path $taskRoot "web/node_modules"
      if (-not (Test-Path $nm)) {
        Write-Host "  web: node_modules missing! Running 'npm install'..." -ForegroundColor Cyan
        Push-Location (Join-Path $taskRoot "web")
        try {
          cmd.exe /c "npm.cmd install < nul"
        } finally {
          Pop-Location
        }
        if (-not (Test-Path $nm)) {
          Write-Host "  web: npm install failed; run 'npm install' in web/" -ForegroundColor Red
          return $false
        }
      }
    }
  }
  return $true
}

function Start-ServiceProcess([string]$name) {
  $logFile = Join-Path $run "$name.log"
  $pidFile = Join-Path $run "$name.pid"

  $cmd = ""
  switch ($name) {
    "broker" {
      $cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$taskRoot\tools\dev.ps1`" broker > `"$logFile`" 2>&1"
    }
    "mailpit" {
      $cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$taskRoot\connectivity\mail\mailpit.ps1`" > `"$logFile`" 2>&1"
    }
    "backend" {
      $cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$taskRoot\tools\dev.ps1`" backend > `"$logFile`" 2>&1"
    }
    "web" {
      $cmd = "cd /d `"$taskRoot\web`" && npm.cmd run dev < nul > `"$logFile`" 2>&1"
    }
  }

  $proc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c", $cmd -WorkingDirectory $taskRoot -PassThru -WindowStyle Hidden
  if ($proc) {
    $proc.Id | Out-File -FilePath $pidFile -Encoding ascii -Force
  }
}

function Start-One([string]$name, [bool]$isExplicit, [string]$stepPrefix = "") {
  $port = Get-ServicePort $name
  if (Test-IsListening $name) {
    $pidNum = Get-ListenerPid $name
    Write-Host "  ${stepPrefix}${name}: already running on port $port (pid $pidNum)"
    return $true
  }

  if (-not (Test-CheckPreconditions $name $isExplicit)) {
    return $false
  }

  Start-ServiceProcess $name

  for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Milliseconds 500
    if (Test-IsListening $name) {
      $pidNum = Get-ListenerPid $name
      $url = Get-ServiceUrl $name
      Write-Host "  ${stepPrefix}${name}: started  $url  (pid $pidNum)"
      return $true
    }
  }

  Write-Host "  ${stepPrefix}${name}: did NOT start within 30 s; last log lines:" -ForegroundColor Red
  $logFile = Join-Path $run "$name.log"
  if (Test-Path $logFile) {
    Get-Content -Path $logFile -Tail 8 | ForEach-Object { Write-Host "      $_" -ForegroundColor DarkGray }
  }
  return $false
}

function Stop-One([string]$name) {
  $pidFile = Join-Path $run "$name.pid"
  $found = $false

  if (Test-Path $pidFile) {
    $savedPid = Get-Content -Path $pidFile -ErrorAction SilentlyContinue
    if ($savedPid -match '^\d+$') {
      $p = [int]$savedPid
      taskkill /PID $p /T /F 2>$null | Out-Null
      $found = $true
    }
    Remove-Item -Path $pidFile -Force -ErrorAction SilentlyContinue
  }

  $listenerPids = Get-AllListenerPids $name
  foreach ($lpid in $listenerPids) {
    if ($lpid -and $lpid -gt 0) {
      taskkill /PID $lpid /T /F 2>$null | Out-Null
      $found = $true
    }
  }

  for ($i = 0; $i -lt 20; $i++) {
    if (-not (Test-IsListening $name)) { break }
    Start-Sleep -Milliseconds 250
  }

  if (Test-IsListening $name) {
    Write-Host "  ${name}: still listening after stop attempt" -ForegroundColor Red
    return $false
  }

  if ($found) {
    Write-Host "  ${name}: stopped"
  } else {
    Write-Host "  ${name}: was not running"
  }
  return $true
}

function Show-Status {
  Write-Host ("{0,-9} {1,-6} {2,-8} {3}" -f "SERVICE", "PORT", "PID", "URL")
  foreach ($s in $ALL) {
    $p = Get-ServicePort $s
    $pidNum = Get-ListenerPid $s
    if ($pidNum) {
      Write-Host ("{0,-9} {1,-6} {2,-8} {3}" -f $s, $p, $pidNum, (Get-ServiceUrl $s))
    } else {
      Write-Host ("{0,-9} {1,-6} {2,-8} {3}" -f $s, $p, "-", "(stopped)")
    }
  }
}

function Invoke-ResetData([string[]]$extraArgs) {
  $pyStandard = Join-Path $taskRoot "backend/.venv/Scripts/python.exe"
  $pyNested = Join-Path $taskRoot "backend/backend/.venv/Scripts/python.exe"
  $py = if (Test-Path $pyStandard) { $pyStandard } elseif (Test-Path $pyNested) { $pyNested } else { $null }

  if (-not $py) {
    Write-Host "backend virtual environment not found! Run 'dev.bat setup' first." -ForegroundColor Red
    return
  }

  $resetScript = Join-Path $taskRoot "tools\reset_data.py"
  if (-not (Test-Path $resetScript)) {
    Write-Host "tools/reset_data.py not found!" -ForegroundColor Red
    return
  }

  $cmdArgs = @($resetScript)
  $isDryRun = $false
  if ($extraArgs -and $extraArgs.Count -gt 0) {
    $cmdArgs += $extraArgs
    if ($extraArgs -contains "--dry-run") { $isDryRun = $true }
  } else {
    $cmdArgs += "--yes"
  }

  $backendWasRunning = Test-IsListening "backend"
  if ($backendWasRunning -and (-not $isDryRun)) {
    Write-Host "Stopping backend before database reset..." -ForegroundColor Cyan
    Stop-One "backend" | Out-Null
  }

  Write-Host "Resetting backend databases (keeping user accounts)..." -ForegroundColor Cyan
  & $py @cmdArgs
  $exitCode = $LASTEXITCODE

  if ($exitCode -eq 0) {
    if (-not $isDryRun) {
      Write-Host "Database reset complete." -ForegroundColor Green
      if ($backendWasRunning) {
        Write-Host "Restarting backend..." -ForegroundColor Cyan
        Start-One "backend" $true | Out-Null
      }
    }
  } else {
    Write-Host "Database reset failed with exit code $exitCode" -ForegroundColor Red
  }
}

if (-not (Test-Path $run)) {
  New-Item -ItemType Directory -Path $run -Force | Out-Null
}

$isExplicit = ($Services -and $Services.Count -gt 0)
$isResetCmd = ($Command.ToLower() -in "reset", "reset-data")

if (-not $isExplicit) {
  $selectedServices = $ALL
} elseif (-not $isResetCmd) {
  $selectedServices = @()
  foreach ($s in $Services) {
    if ($ALL -contains $s) {
      $selectedServices += $s
    } else {
      Write-Host "Unknown service '$s' (choose from: $($ALL -join ', '))" -ForegroundColor Red
      exit 2
    }
  }
}

$rc = 0

switch ($Command.ToLower()) {
  "start" {
    Write-Host "Stopping any running instances first..."
    foreach ($s in $selectedServices) {
      if (Test-IsListening $s -or (Test-Path (Join-Path $run "$s.pid"))) {
        Stop-One $s | Out-Null
      }
    }

    if ($Reset -and (-not $isExplicit)) {
      Write-Host "`n[1/5] Resetting backend databases (keeping user accounts)..." -ForegroundColor Cyan
      Invoke-ResetData @("--yes")
      Write-Host ""
    }

    Write-Host "Starting services:"
    $step = 2
    foreach ($s in $selectedServices) {
      $stepPrefix = if (-not $isExplicit) { "[$step/5] " } else { "" }
      $ok = Start-One $s $isExplicit $stepPrefix
      if (-not $ok -and ($s -ne "mailpit" -or $isExplicit)) {
        $rc = 1
      }
      $step++
    }
    if ($rc -eq 0) {
      Write-Host "Logs: $run\*.log   (tools/stack.ps1 logs)   Start Wokwi from VS Code now."
    }
  }
  "stop" {
    Write-Host "Stopping:"
    foreach ($s in $selectedServices) {
      $ok = Stop-One $s
      if (-not $ok) { $rc = 1 }
    }
  }
  "restart" {
    Write-Host "Stopping:"
    foreach ($s in $selectedServices) {
      $ok = Stop-One $s
      if (-not $ok) { $rc = 1 }
    }
    Write-Host "Starting:"
    foreach ($s in $selectedServices) {
      $ok = Start-One $s $isExplicit
      if (-not $ok -and ($s -ne "mailpit" -or $isExplicit)) {
        $rc = 1
      }
    }
  }
  "status" {
    Show-Status
  }
  "logs" {
    $files = @()
    foreach ($s in $selectedServices) {
      $lf = Join-Path $run "$s.log"
      if (Test-Path $lf) { $files += $lf }
    }
    if ($files.Count -eq 0) {
      Write-Host "No logs yet in $run" -ForegroundColor Red
      exit 1
    }
    Get-Content -Path $files -Tail 30 -Wait
  }
  { $_ -in "reset", "reset-data" } {
    Invoke-ResetData $Services
    if ($LASTEXITCODE -ne 0) { $rc = 1 }
  }
  { $_ -in "-h", "--help", "help" } {
    Get-Help $MyInvocation.MyCommand.Path
  }
  default {
    Write-Host "Usage: tools/stack.ps1 [start|stop|restart|status|logs|reset] [service ...]" -ForegroundColor Red
    exit 2
  }
}

exit $rc
