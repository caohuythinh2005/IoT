# Local development mail catcher for the backend on Windows (never sends real mail).
#
#   connectivity/mail/mailpit.ps1        SMTP on 127.0.0.1:1025, web inbox on http://127.0.0.1:8025
#
# The backend always does STARTTLS + login, so Mailpit is started with a self-signed certificate
# (created once in backend/data/mailpit/, which is git-ignored) and accepts any login.
# Point the backend at it in backend/.env:
#   DEMO_EMAIL=false  SMTP_HOST=127.0.0.1  SMTP_PORT=1025  SMTP_USER=locker@example.com  SMTP_PASSWORD=mailpit
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)

$bin = (Get-Command mailpit.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
if (-not $bin) {
  $candidates = @(
    "$env:LOCALAPPDATA\mailpit\mailpit.exe",
    "$env:USERPROFILE\.local\bin\mailpit.exe",
    "$env:ProgramFiles\mailpit\mailpit.exe",
    "$taskRoot\.tools\mailpit\mailpit.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $bin = $c; break }
  }
}

if (-not $bin) {
  Write-Error "mailpit.exe not found. Please install it from https://github.com/axllent/mailpit/releases and add to PATH."
  exit 1
}

$dir = Join-Path $taskRoot "backend/data/mailpit"
if (-not (Test-Path $dir)) {
  New-Item -ItemType Directory -Path $dir -Force | Out-Null
}

$certFile = Join-Path $dir "cert.pem"
$keyFile = Join-Path $dir "key.pem"
$dbFile = Join-Path $dir "mailpit.db"

if ((-not (Test-Path $certFile)) -or (-not (Test-Path $keyFile))) {
  $openssl = (Get-Command openssl.exe -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source -First 1)
  if ($openssl) {
    cmd.exe /c "`"$openssl`" req -x509 -newkey rsa:2048 -nodes -days 3650 -subj `"/CN=localhost`" -keyout `"$keyFile`" -out `"$certFile`" >nul 2>&1"
  } else {
    Write-Warning "openssl not found; starting mailpit without TLS certificates."
    & $bin --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 --smtp-auth-accept-any --disable-version-check --database $dbFile
    exit $LASTEXITCODE
  }
}

& $bin --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 `
  --smtp-tls-cert $certFile --smtp-tls-key $keyFile `
  --smtp-auth-accept-any --disable-version-check --database $dbFile
