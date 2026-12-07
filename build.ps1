# Builds dist\League-Watcher-Setup-<Version>.exe
# Version comes from VERSION in watcher.py — change it there, then run:  .\build.ps1
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$python = '.venv\Scripts\python.exe'
# Inno Setup: installed per user (winget --scope user), for all users, or reachable through PATH
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { $iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source }
if (-not (Test-Path $python)) { throw 'Python-Umgebung fehlt: py -3.12 -m venv .venv; .venv\Scripts\python.exe -m pip install -r requirements.txt -c constraints.txt' }
if (-not $iscc)               { throw 'Inno Setup fehlt: winget install --id JRSoftware.InnoSetup --scope user' }

$version = (Select-String -Path watcher.py -Pattern '^VERSION = "(\d+)\.(\d+)\.(\d+)"').Matches[0]
if (-not $version) { throw 'VERSION in watcher.py nicht gefunden' }
$v = $version.Groups[1..3] | ForEach-Object { $_.Value }
$semver = $v -join '.'
Write-Host "League Watcher $semver" -ForegroundColor Magenta

# Version resource of the .exe (file properties in Explorer)
# Written only when the version changed, and without an extra line break: the file stays unchanged for git
$infoOld = Get-Content build\version_info.txt -Raw
$infoNew = $infoOld `
  -replace 'filevers=\([^)]*\)', "filevers=($($v -join ', '), 0)" `
  -replace 'prodvers=\([^)]*\)', "prodvers=($($v -join ', '), 0)" `
  -replace "(FileVersion|ProductVersion)', '[^']*'", "`$1', '$semver'"
if ($infoNew -cne $infoOld) { Set-Content build\version_info.txt -Value $infoNew -Encoding utf8 -NoNewline }

Write-Host '1/3 Grafiken' -ForegroundColor DarkMagenta
& $python tools\make_icon.py
& $python tools\make_installer_art.py

Write-Host '2/3 App packen (PyInstaller)' -ForegroundColor DarkMagenta
& $python -m PyInstaller build\league_watcher.spec --noconfirm --clean --distpath dist --workpath build\work --log-level WARN
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller fehlgeschlagen' }
# License texts of the bundled parts, into the folder "licenses" next to the app
& $python tools\collect_licenses.py 'dist\League Watcher\licenses'
if ($LASTEXITCODE -ne 0) { throw 'Lizenztexte konnten nicht gesammelt werden' }

Write-Host '3/3 Installer (Inno Setup)' -ForegroundColor DarkMagenta
& $iscc /Q "/DAppVersion=$semver" build\installer.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup fehlgeschlagen' }

# Intermediate files are only needed while building
Remove-Item -Recurse -Force 'build\work', 'dist\League Watcher', '__pycache__', 'tools\__pycache__' -ErrorAction SilentlyContinue

# Keep only the installer that was just built
Get-ChildItem dist -Filter '*-Watcher-Setup-*.exe' |
  Where-Object Name -ne "League-Watcher-Setup-$semver.exe" |
  ForEach-Object { Write-Host "Entferne alten Installer: $($_.Name)" -ForegroundColor DarkGray; Remove-Item $_.FullName -Force }

$setup = Get-Item "dist\League-Watcher-Setup-$semver.exe"
Write-Host ("Fertig: {0} ({1:N1} MB)" -f $setup.FullName, ($setup.Length / 1MB)) -ForegroundColor Green
