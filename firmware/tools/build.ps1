param([ValidateSet('test','firmware','pipeline','flash','monitor')][string]$Target='test')
$ErrorActionPreference='Stop'
$taskRoot=Split-Path -Parent $PSScriptRoot
$taskCache=Join-Path (Split-Path -Parent $taskRoot) '.tools'
if(Test-Path -LiteralPath (Join-Path $taskRoot '.tools')){$taskCache=Join-Path $taskRoot '.tools'}
$taskOldPath=$env:PATH
$taskOldCore=$env:PLATFORMIO_CORE_DIR
Push-Location $taskRoot
try {
  $taskBin=Join-Path $taskCache 'pio-venv/Scripts'
  if(Test-Path -LiteralPath $taskBin){$env:PATH="$taskBin;$env:PATH"}
  if(Test-Path -LiteralPath (Join-Path $taskCache 'platformio')){$env:PLATFORMIO_CORE_DIR=Join-Path $taskCache 'platformio'}
  $pyScripts = (python -c "import sysconfig; print(sysconfig.get_path('scripts'))" 2>$null)
  if($pyScripts -and (Test-Path -LiteralPath $pyScripts)){$env:PATH="$pyScripts;$env:PATH"}
  if(Test-Path "C:\msys64\ucrt64\bin"){$env:PATH="$env:PATH;C:\msys64\ucrt64\bin"}
  if($Target -eq 'pipeline') {
    & python -B tools/pipeline.py
  } elseif($Target -eq 'firmware') {
    & python -B tools/pipeline.py --firmware-only --incremental
  } elseif($Target -eq 'flash') {
    $portArgs=@(); if($env:PORT){$portArgs=@('--upload-port',$env:PORT)}
    & platformio run --project-dir . --project-conf config/esp32/platformio.ini -t upload @portArgs
  } elseif($Target -eq 'monitor') {
    $portArgs=@(); if($env:PORT){$portArgs=@('--port',$env:PORT)}
    & platformio device monitor -b 115200 @portArgs
  } else {
    & cmake --preset host
    if($LASTEXITCODE -ne 0){throw 'Host CMake configure failed'}
    & cmake --build --preset host
    if($LASTEXITCODE -ne 0){throw 'Host build failed'}
    & ctest --preset host
  }
  if($LASTEXITCODE -ne 0){throw "$Target failed; see build/validation logs"}
} finally {$env:PATH=$taskOldPath;$env:PLATFORMIO_CORE_DIR=$taskOldCore;Pop-Location}
