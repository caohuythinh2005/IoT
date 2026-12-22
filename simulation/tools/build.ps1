# Windows counterpart of tools/build.sh: PC simulator (host), tests, scripted demo, Wokwi image.
param([ValidateSet('host','test','demo','wokwi')][string]$Target='host')
$ErrorActionPreference='Stop'
$simRoot=Split-Path -Parent $PSScriptRoot
$repoRoot=Split-Path -Parent $simRoot
$cache=Join-Path $repoRoot '.tools'
$oldPath=$env:PATH
$oldCore=$env:PLATFORMIO_CORE_DIR
Push-Location $simRoot
try {
  $bin=Join-Path $cache 'pio-venv/Scripts'
  if(Test-Path -LiteralPath $bin){$env:PATH="$bin;$env:PATH"}
  if(Test-Path -LiteralPath (Join-Path $cache 'platformio')){$env:PLATFORMIO_CORE_DIR=Join-Path $cache 'platformio'}
  if(Test-Path "C:\msys64\ucrt64\bin"){$env:PATH="$env:PATH;C:\msys64\ucrt64\bin"}
  if($Target -eq 'wokwi') {
    New-Item -ItemType Directory -Force -Path (Join-Path $repoRoot 'firmware/build/config') | Out-Null
    & platformio run --project-dir (Join-Path $repoRoot 'firmware') --project-conf (Join-Path $simRoot 'wokwi/platformio.ini')
    if($LASTEXITCODE -ne 0){throw 'Wokwi firmware build failed'}
    & python -B tools/stage_wokwi.py
  } else {
    & cmake --preset host
    if($LASTEXITCODE -ne 0){throw 'Host CMake configure failed'}
    & cmake --build --preset host
    if($LASTEXITCODE -ne 0){throw 'Host build failed'}
    if($Target -eq 'test'){ & ctest --preset host }
    if($Target -eq 'demo'){ & python -B bridge/demo.py --sim build/host/host/locker_sim.exe }
  }
  if($LASTEXITCODE -ne 0){throw "$Target failed"}
} finally {$env:PATH=$oldPath;$env:PLATFORMIO_CORE_DIR=$oldCore;Pop-Location}
