#Requires -Version 7
# Build the Windows installer: webapp, PyInstaller backend (checked), Tauri NSIS bundle.
# Result: dist/searchstudio-mcp-<version>-setup.exe
[CmdletBinding()]
param()
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$RepoName = "searchstudio-mcp"
$ResourceDir = "$PSScriptRoot\resources"
$dist = "$Root\dist"
New-Item -ItemType Directory -Force -Path $ResourceDir, $dist | Out-Null

# Installed-app port (WEBAPP_PORTS.md searchstudio-mcp-native), never the dev 11226.
$rsPort = [regex]::Match((Get-Content "$PSScriptRoot\src\backend.rs" -Raw), 'const BACKEND_PORT: u16 = (\d+);').Groups[1].Value
$cuaPort = (Get-Content "$Root\scripts\cua-nsis-config.json" -Raw | ConvertFrom-Json).backend_port
if (-not $rsPort -or $rsPort -ne "$cuaPort") { throw "backend.rs port '$rsPort' and cua-nsis-config.json port '$cuaPort' differ" }
$Version = (Get-Content "$PSScriptRoot\tauri.conf.json" -Raw | ConvertFrom-Json).version
Write-Host "=== $RepoName $Version, backend port $rsPort ===" -ForegroundColor Cyan

Write-Host "-> [1/4] Webapp" -ForegroundColor Yellow
$bun = "$env:USERPROFILE\.bun\bin\bun.exe"
Push-Location "$Root\webapp"
$env:VITE_API_BASE = "http://127.0.0.1:$rsPort"
& $bun install --frozen-lockfile
if ($LASTEXITCODE -ne 0) { throw "bun install failed" }
& $bun run build
if ($LASTEXITCODE -ne 0) { throw "Webapp build failed" }
$env:VITE_API_BASE = $null
Pop-Location
if (-not (Select-String -Path "$Root\webapp\dist\assets\*.js" -Pattern "127.0.0.1:$rsPort" -SimpleMatch -Quiet)) { throw "The built webapp does not contain the backend address" }

Write-Host "-> [2/4] Backend" -ForegroundColor Yellow
$pyi = "$Root\.venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $pyi)) { throw "PyInstaller missing: run 'uv sync --extra dev'" }
Push-Location $Root
& $pyi "$RepoName-backend.spec" --clean --noconfirm
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
Pop-Location
$exe = "$dist\$RepoName-backend.exe"
if ((Get-Item $exe).Length -lt 5MB) { throw "Backend exe is too small: $exe" }

$testPort = 11999
if (Get-NetTCPConnection -State Listen -LocalPort $testPort -ErrorAction Ignore) { throw "Test port $testPort is in use" }
$env:MCP_PORT = "$testPort"; $env:SEARCHSTUDIO_TAURI = "1"; $env:SUPER_SEARCH_DATA_DIR = "$dist\smoke-data"
$proc = Start-Process $exe -NoNewWindow -PassThru -RedirectStandardError "$dist\backend-smoke.log"
$env:MCP_PORT = $null; $env:SEARCHSTUDIO_TAURI = $null; $env:SUPER_SEARCH_DATA_DIR = $null
$health = $null; $skill = $null
$deadline = (Get-Date).AddSeconds(90)
while ((Get-Date) -lt $deadline -and -not $proc.HasExited -and -not $health) {
    Start-Sleep -Seconds 2
    try { $health = Invoke-RestMethod "http://127.0.0.1:$testPort/api/health" -TimeoutSec 3 } catch { }
}
if ($health) { try { $skill = Invoke-RestMethod "http://127.0.0.1:$testPort/skill/super-search" -TimeoutSec 5 } catch { } }
if (-not $proc.HasExited) { & taskkill.exe /F /T /PID $proc.Id 2>$null | Out-Null }
if (-not $health) { throw "The backend exe never answered:`n$(Get-Content "$dist\backend-smoke.log" -Raw)" }
if ($health.version -ne $Version) { throw "The backend exe reports version '$($health.version)', expected $Version" }
if ($health.db -ne "ok") { throw "The backend exe cannot open its database: $($health.db)" }
if (-not $skill.success) { throw "The search skill is missing from the backend exe" }
Write-Host "  HTTP check passed: version $($health.version), $(@($health.providers).Count) providers" -ForegroundColor Green

$probe = Join-Path (Split-Path -Parent $Root) "mcp-central-docs\scripts\mcp-stdio-probe.py"
if (Test-Path $probe) {
    & "$Root\.venv\Scripts\python.exe" $probe $exe
    if ($LASTEXITCODE -ne 0) { throw "The backend exe failed the stdio check" }
} else { Write-Host "  WARNING: $probe not found, stdio not checked" -ForegroundColor DarkYellow }

Write-Host "-> [3/4] Embed backend" -ForegroundColor Yellow
Start-Sleep -Seconds 2
Copy-Item $exe "$ResourceDir\$RepoName-backend.exe" -Force

Write-Host "-> [4/4] Installer" -ForegroundColor Yellow
Push-Location $PSScriptRoot
$env:Path = "$env:USERPROFILE\.cargo\bin;$env:Path"
npx --yes @tauri-apps/cli@2 build --bundles nsis
if ($LASTEXITCODE -ne 0) { throw "Tauri build failed" }
Pop-Location
$built = "$PSScriptRoot\target\release\bundle\nsis\SearchStudio_${Version}_x64-setup.exe"
$shipped = "$dist\$RepoName-$Version-setup.exe"
Copy-Item $built $shipped -Force
Write-Host "=== $shipped ($([math]::Round((Get-Item $shipped).Length / 1MB, 1)) MB) ===" -ForegroundColor Green
