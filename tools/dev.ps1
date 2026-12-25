param([ValidateSet('setup','host','firmware','wokwi','test','backend','broker','sim','demo')][string]$Target='host')
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $PSScriptRoot
$taskPython=Join-Path $taskRoot 'backend/.venv/Scripts/python.exe'
Push-Location $taskRoot
try {
  switch($Target) {
    'setup' {
      $taskBootstrap=Join-Path $taskRoot '.tools/pio-venv/Scripts/python.exe'
      if(-not (Test-Path $taskBootstrap)){$taskBootstrap='python'}
      if(-not (Test-Path $taskPython)){
        & $taskBootstrap -m venv --without-pip backend/.venv
        if($LASTEXITCODE -ne 0){throw 'Virtual environment creation failed'}
      }
      & $taskBootstrap -m pip --python $taskPython install -r backend/requirements-dev.txt -r firmware/tools/requirements.txt
    }
    'host' { & ./simulation/tools/build.ps1 host }
    'firmware' { & ./firmware/tools/build.ps1 firmware }
    'wokwi' { & ./simulation/tools/build.ps1 wokwi }
    'demo' { & ./simulation/tools/build.ps1 demo }
    'test' {
      & ./firmware/tools/build.ps1 test
      if($LASTEXITCODE -ne 0){throw 'Firmware tests failed'}
      & ./simulation/tools/build.ps1 test
      if($LASTEXITCODE -ne 0){throw 'Simulation tests failed'}
      Push-Location backend
      try { & $taskPython -B -m unittest discover -s tests -v } finally { Pop-Location }
    }
    'backend' {
      Push-Location backend
      try {
        $taskHost = if($env:BACKEND_HOST){$env:BACKEND_HOST}else{'127.0.0.1'}
        if($taskHost -ne '127.0.0.1'){
          & $taskPython -m app.manage check-network
          if($LASTEXITCODE -ne 0){throw 'The API is not safe to open to the network'}
        }
        & $taskPython -m uvicorn app.main:app --host $taskHost --port 8000
      } finally { Pop-Location }
    }
    'broker' { & $taskPython connectivity/broker/local_broker.py }
    'sim' {
      & $taskPython simulation/bridge/bridge.py --sim simulation/build/host/host/locker_sim.exe
    }
  }
  if($LASTEXITCODE -ne 0){throw "$Target failed"}
} finally { Pop-Location }
