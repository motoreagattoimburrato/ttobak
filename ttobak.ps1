# ttobak launcher for Windows PowerShell. Run with no arguments to collect + serve + open the board.
#
#   .\ttobak.ps1                     start: run your collectors (if any), serve, open the browser
#   .\ttobak.ps1 serve [--port N]    serve the board on 127.0.0.1 (no browser)
#   .\ttobak.ps1 collect             run local\collect.ps1 (or local/collect.sh in WSL), your own collectors
#   .\ttobak.ps1 build|check|new|inbox ...
#   .\ttobak.ps1 docker up|sync|watch|down|logs|status
#   .\ttobak.ps1 hooks               install the git pre-commit guard (only in a git clone)
#
# Uses Windows Python (py or python) when installed; otherwise it runs ttobak.sh inside WSL,
# where 127.0.0.1 is still reachable from your Windows browser. Same for Docker.
# If scripts are blocked: powershell -ExecutionPolicy Bypass -File .\ttobak.ps1
$ErrorActionPreference = 'Stop'
$Here = $PSScriptRoot
Set-Location $Here
$Cmd = if ($args.Count -gt 0) { [string]$args[0] } else { 'start' }
$Rest = @(); if ($args.Count -gt 1) { $Rest = $args[1..($args.Count - 1)] }
$Port = if ($env:TTOBAK_PORT) { $env:TTOBAK_PORT } else { '8888' }
$Url = "http://127.0.0.1:$Port/"

function Fail($msg) { Write-Host "ttobak: $msg" -ForegroundColor Red; exit 1 }

function Find-Python {
  foreach ($c in @(@('py', '-3'), @('python'), @('python3'))) {
    $exe = Get-Command $c[0] -ErrorAction SilentlyContinue
    if (-not $exe) { continue }
    if ($exe.Source -like '*\WindowsApps\*') { continue }   # the Microsoft Store stub, not a real Python
    $pre = @(); if ($c.Count -gt 1) { $pre = $c[1..($c.Count - 1)] }
    & $c[0] @pre -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>$null
    if ($LASTEXITCODE -eq 0) { return , $c }
  }
  return $null
}

function Has-Wsl { [bool](Get-Command wsl.exe -ErrorAction SilentlyContinue) }

function Invoke-InWsl([string[]]$a) {
  if (-not (Has-Wsl)) { Fail 'no Windows Python and no WSL: install Python 3 (https://www.python.org) or WSL' }
  $wslDir = (& wsl.exe wslpath -a ($Here -replace '\\', '/')).Trim()
  & wsl.exe --cd $wslDir -e bash ./ttobak.sh @a
  exit $LASTEXITCODE
}

function Get-ConfigFile {
  if ($env:TTOBAK_CONFIG) { return $env:TTOBAK_CONFIG }
  if (Test-Path (Join-Path $Here 'ttobak.local.json')) { return (Join-Path $Here 'ttobak.local.json') }
  return (Join-Path $Here 'ttobak.json')
}

function Get-NotesDir {
  $cfg = Get-ConfigFile
  $raw = $env:TTOBAK_NOTES
  if (-not $raw -and (Test-Path $cfg)) { $raw = (Get-Content $cfg -Raw -Encoding UTF8 | ConvertFrom-Json).notes_dir }
  if (-not $raw) { $raw = 'notes' }
  if ([IO.Path]::IsPathRooted($raw)) { return $raw }
  return [IO.Path]::GetFullPath((Join-Path (Split-Path $cfg -Parent) $raw))
}

function Invoke-Collect {
  if (Test-Path "$Here\local\collect.ps1") {
    Write-Host 'ttobak: running local\collect.ps1'
    try { & powershell -NoProfile -ExecutionPolicy Bypass -File "$Here\local\collect.ps1" } catch { Write-Warning "local\collect.ps1 failed: $_" }
  } elseif ((Test-Path "$Here\local\collect.sh") -and (Has-Wsl)) {
    Write-Host 'ttobak: running local/collect.sh in WSL'
    $wslDir = (& wsl.exe wslpath -a ($Here -replace '\\', '/')).Trim()
    & wsl.exe --cd $wslDir -e bash local/collect.sh
    if ($LASTEXITCODE -ne 0) { Write-Warning "local/collect.sh failed (exit $LASTEXITCODE)" }
  } else {
    Write-Host "ttobak: no local\collect.ps1 or local/collect.sh, nothing to collect"
  }
}

# -- docker: the notes are COPIED into a named volume, never bind-mounted --
function Invoke-DockerSync {
  $notes = Get-NotesDir; $cfg = Get-ConfigFile
  if (-not (Test-Path $notes)) { Fail "notes folder not found: $notes" }
  $running = (& docker compose ps -q --status running ttobak) 2>$null
  if (-not $running) { Fail 'the container is not running: .\ttobak.ps1 docker up' }
  # cmd.exe pipes bytes as they are (PowerShell 5.1 would re-encode the tar stream)
  $inner = 'set -e; rm -rf /data/notes.new; mkdir /data/notes.new; tar -C /data/notes.new -xf - --no-same-owner; rm -rf /data/notes.old; mv /data/notes /data/notes.old; mv /data/notes.new /data/notes; rm -rf /data/notes.old'
  cmd /c "tar -C `"$notes`" -cf - --exclude=*/.* . | docker compose exec -T ttobak sh -c `"$inner`""
  if ($LASTEXITCODE -ne 0) { Fail 'sync of the notes failed' }
  cmd /c "docker compose exec -T ttobak sh -c `"cat > /data/ttobak.json.new && mv /data/ttobak.json.new /data/ttobak.json`" < `"$cfg`""
  if ($LASTEXITCODE -ne 0) { Fail 'sync of the config failed' }
  $n = @(Get-ChildItem $notes -Recurse -Filter *.md -File).Count
  Write-Host ("ttobak: synced {0} notes from {1} -> volume ttobak-data ({2})" -f $n, $notes, (Get-Date -Format HH:mm:ss))
}

function Invoke-Docker([object[]]$a) {
  if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { Invoke-InWsl (@('docker') + $a) }   # Docker only in WSL
  $sub = if ($a.Count -gt 0) { [string]$a[0] } else { 'up' }
  switch ($sub) {
    'up'     { & docker compose up -d --build; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; Start-Sleep 1; Invoke-DockerSync; Write-Host "ttobak: board on $Url" }
    'sync'   { Invoke-DockerSync }
    'watch'  {
      Write-Host "ttobak: copying $(Get-NotesDir) into the container at every change (Ctrl+C to stop)"
      $last = ''
      while ($true) {
        $state = (Get-ChildItem (Get-NotesDir) -Recurse -Filter *.md -File | ForEach-Object { "$($_.FullName) $($_.LastWriteTimeUtc.Ticks) $($_.Length)" }) -join "`n"
        $state += (Get-Item (Get-ConfigFile)).LastWriteTimeUtc.Ticks
        if ($state -ne $last) { try { Invoke-DockerSync } catch { Write-Warning $_ }; $last = $state }
        $secs = 3; if ($env:TTOBAK_WATCH_SECONDS) { $secs = [int]$env:TTOBAK_WATCH_SECONDS }
        Start-Sleep -Seconds $secs
      }
    }
    'down'   { & docker compose down }
    'logs'   { & docker compose logs -f --tail 50 }
    'status' { & docker compose ps }
    default  { Fail "docker: unknown command '$sub' (up, sync, watch, down, logs, status)" }
  }
}

function Install-Hooks {
  $gitDir = (& git rev-parse --git-dir 2>$null)
  if ($LASTEXITCODE -ne 0 -or -not $gitDir) { Fail 'not a git repository (an instance without .git needs no hook)' }
  Copy-Item "$Here\scripts\hooks\pre-commit" "$gitDir\hooks\pre-commit" -Force
  if (-not (Test-Path "$gitDir\info\denylist")) { New-Item -ItemType File "$gitDir\info\denylist" | Out-Null }
  Write-Host "ttobak: pre-commit guard installed. Add words that must never be committed to $gitDir\info\denylist"
}

$env:TTOBAK_CONFIG = Get-ConfigFile
switch ($Cmd) {
  'docker'  { Invoke-Docker $Rest; exit 0 }
  'hooks'   { Install-Hooks; exit 0 }
  'collect' { Invoke-Collect; exit 0 }
  { $_ -in 'help', '-h', '--help' } { Get-Content $PSCommandPath -TotalCount 10 | Select-Object -Skip 1; exit 0 }
}

$py = Find-Python
if (-not $py) {
  # no Windows Python: the same launcher, inside WSL
  if ($Cmd -eq 'start') { Invoke-Collect; Start-Job { param($u) Start-Sleep 3; Start-Process $u } -ArgumentList $Url | Out-Null; Invoke-InWsl @('serve', '--port', $Port) }
  Invoke-InWsl (@($Cmd) + $Rest)
}
$pyExe = $py[0]; $pyPre = @(); if ($py.Count -gt 1) { $pyPre = $py[1..($py.Count - 1)] }
switch ($Cmd) {
  'start' {
    Invoke-Collect
    Start-Job { param($u) Start-Sleep 2; Start-Process $u } -ArgumentList $Url | Out-Null
    & $pyExe @pyPre ttobak.py serve --port $Port
  }
  { $_ -in 'serve', 'build', 'check', 'new', 'inbox' } { & $pyExe @pyPre ttobak.py $Cmd @Rest; exit $LASTEXITCODE }
  default { Fail "unknown command '$Cmd' (try: .\ttobak.ps1 help)" }
}
