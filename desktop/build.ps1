# Build the single-file Windows executable.
# Requires: Rust (MSVC toolchain), Visual Studio Build Tools (C++ workload),
# and the portable Node.js in ..\.tools\node (or any Node on PATH).
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent

$nodeDir = Get-ChildItem (Join-Path $root ".tools\node") -Directory -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($nodeDir) {
    $env:Path = "$($nodeDir.FullName);$(Join-Path $env:USERPROFILE '.cargo\bin');$env:Path"
} else {
    $env:Path = "$(Join-Path $env:USERPROFILE '.cargo\bin');$env:Path"
}

Push-Location $PSScriptRoot
try {
    if (-not (Test-Path "node_modules")) {
        & npm install --no-audit --no-fund
    }
    & npm run build
    if ($LASTEXITCODE -ne 0) { throw "tauri build failed" }

    Copy-Item "src-tauri\target\release\tbo-archive.exe" "TBO Archive.exe" -Force
    $exe = Get-Item "TBO Archive.exe"
    "Built {0} ({1:N0} MB)" -f $exe.FullName, ($exe.Length / 1MB)

    # NSIS installer (bundle.targets = nsis in tauri.conf.json)
    $setup = Get-ChildItem "src-tauri\target\release\bundle\nsis\*-setup.exe" |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $setup) { throw "installer not found in src-tauri\target\release\bundle\nsis" }
    Copy-Item $setup.FullName "TBO Archive Setup.exe" -Force
    $setup = Get-Item "TBO Archive Setup.exe"
    "Built {0} ({1:N0} MB)" -f $setup.FullName, ($setup.Length / 1MB)
} finally {
    Pop-Location
}
