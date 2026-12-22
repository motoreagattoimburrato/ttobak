<#
.SYNOPSIS
  Collects the emails of one Outlook folder into ttobak's inbox: one Markdown file per thread.

.DESCRIPTION
  Uses Outlook COM automation (classic Outlook for Windows), read-only: nothing is moved,
  marked as read, flagged or sent. Messages with the same subject (without RE:/FW:/[FIRING:n])
  form one thread. A thread is written again only when it gets new messages, so the ttobak
  skill sees only what changed. It also records whether you already replied (Sent Items).

  Tip: create a folder such as "ttobak" and drag there the emails you want on the board,
  or point -Folder to a folder filled by an Outlook rule (alerts, a customer, a mailing list).

  With -Calendar it also reads your default calendar (read-only). If you keep an email because you
  are waiting for someone, and put an event in your calendar to chase them, that event is found
  (same ticket key or CVE, or the same words as the subject) and written as `reminder:` (the next
  future event) or `last_reminder:` (the last one, already past). The skill then shows the note as
  waiting until the reminder date.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder ttobak
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder "Inbox/Customers" -Days 14
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts\outlook-to-inbox.ps1 -Folder Alerts -Source alert
#>
param(
  [string]$Folder = 'ttobak',     # a folder under the mailbox root, or a path such as 'Inbox/Customers'
  [string]$Source = 'email',      # ttobak section key
  [int]$Days = 60,                # ignore messages older than this
  [string]$Inbox = '',            # default: $env:TTOBAK_INBOX, then <repo>\inbox
  [int]$BodyChars = 3000,         # per message
  [switch]$Calendar,              # also read your default calendar: an event linked to a thread is its reminder
  [int]$CalendarDays = 365        # how far ahead to look for reminders
)
$ErrorActionPreference = 'Stop'
if (-not $Inbox) { $Inbox = if ($env:TTOBAK_INBOX) { $env:TTOBAK_INBOX } else { Join-Path (Split-Path $PSScriptRoot -Parent) 'inbox' } }

function Get-Norm([string]$s) {
  ($s -replace '^\s*((re|fw|fwd|aw|wg|r|i|rif|inoltra)\s*:\s*|\[(firing|resolved)(:\d+)?\]\s*)+', '' -replace '\s+', ' ').Trim()
}
function Get-Quoted([string]$s) { '"' + ($s -replace '\\', '\\' -replace '"', '\"' -replace '[\r\n]+', ' ') + '"' }
function Get-Hash([string]$s) {
  $md5 = [Security.Cryptography.MD5]::Create()
  (($md5.ComputeHash([Text.Encoding]::UTF8.GetBytes($s.ToLower())) | Select-Object -First 6) | ForEach-Object { $_.ToString('x2') }) -join ''
}
function Get-CleanBody([string]$b) {
  $b = ($b -replace "`r", '' -replace "\n[ \t]+\n", "`n`n" -replace "\n{3,}", "`n`n").Trim()
  if ($b.Length -gt $BodyChars) { $b = $b.Substring(0, $BodyChars) + ' [...]' }
  $b
}

$ol = New-Object -ComObject Outlook.Application
$ns = $ol.Session
$f = $ns.GetDefaultFolder(6).Parent
foreach ($part in $Folder -split '/') {
  if ($part -eq 'Inbox' -and $f.EntryID -eq $ns.GetDefaultFolder(6).Parent.EntryID) { $f = $ns.GetDefaultFolder(6) }
  else { $f = $f.Folders.Item($part) }
}
$since = (Get-Date).AddDays(-$Days)

# first reply you sent in each conversation
$replies = @{}
foreach ($s in $ns.GetDefaultFolder(5).Items) {
  if ($s.Class -ne 43 -or $s.SentOn -lt $since -or -not $s.ConversationID) { continue }
  if (-not $replies.ContainsKey($s.ConversationID) -or $s.SentOn -lt $replies[$s.ConversationID]) { $replies[$s.ConversationID] = $s.SentOn }
}

$msgs = foreach ($m in $f.Items) {
  if ($m.Class -ne 43 -or $m.ReceivedTime -lt $since) { continue }
  [pscustomobject]@{
    Thread = (Get-Norm $m.Subject); Subject = $m.Subject; From = $m.SenderName; At = $m.ReceivedTime
    Body = (Get-CleanBody $m.Body); Conv = $m.ConversationID; Flag = ($m.FlagStatus -eq 2); Unread = $m.UnRead
  }
}

# calendar events (recurrences expanded) from -Days ago to -CalendarDays ahead
$events = @()
if ($Calendar) {
  try {
    $items = $ns.GetDefaultFolder(9).Items
    $items.IncludeRecurrences = $true
    $items.Sort('[Start]')
    $us = [Globalization.CultureInfo]::GetCultureInfo('en-US')
    $range = "[Start] >= '{0}' AND [Start] <= '{1}'" -f $since.ToString('g', $us), (Get-Date).AddDays($CalendarDays).ToString('g', $us)
    foreach ($a in $items.Restrict($range)) {
      $events += [pscustomobject]@{ Subject = [string]$a.Subject; Norm = (Get-Norm ([string]$a.Subject)).ToLower()
                                    Text = ([string]$a.Subject + ' ' + [string]$a.Body).ToLower(); Start = $a.Start; End = $a.End }
      if ($events.Count -ge 3000) { break }
    }
  } catch { Write-Warning "calendar not readable: $_" }
}
$stop = @('the', 'and', 'for', 'with', 'from', 'your', 'about', 'this', 'that', 'meeting', 'call', 'sync', 'update', 'reminder', 'please', 'info', 'https')
function Get-Events([string]$thread, [string]$text) {
  if (-not $events.Count) { return }
  $t = $thread.ToLower()
  $keys = @([regex]::Matches("$thread $text", '\b(CVE-\d{4}-\d{4,}|[A-Z][A-Z0-9]{1,9}-\d{2,6})\b') | ForEach-Object { $_.Value.ToLower() } | Select-Object -Unique -First 8)
  $words = @([regex]::Matches($t, '[a-z0-9][a-z0-9+.]{3,}') | ForEach-Object { $_.Value.TrimEnd('+', '.') } |
             Where-Object { $_.Length -ge 4 -and $stop -notcontains $_ } | Select-Object -Unique)
  foreach ($e in $events) {
    $hit = ($t.Length -ge 12 -and $e.Text.Contains($t)) -or ($e.Norm.Length -ge 8 -and $t.Contains($e.Norm))
    if (-not $hit) { foreach ($k in $keys) { if ($e.Text.Contains($k)) { $hit = $true; break } } }
    if (-not $hit -and $words.Count) {
      $overlap = @($words | Where-Object { $e.Norm.Contains($_) }).Count
      $hit = ($overlap -ge 2) -or ($words.Count -eq 1 -and $overlap -eq 1)
    }
    if ($hit) { $e }
  }
}

$now = Get-Date
$count = @{ new = 0; updated = 0; same = 0 }
foreach ($g in ($msgs | Group-Object { $_.Thread.ToLower() })) {
  $t = @($g.Group | Sort-Object At)
  $id = Get-Hash $g.Name
  $last = $t[-1]
  $sig = '{0}|{1:s}' -f $t.Count, $last.At
  $calLines = @(); $calBody = @()
  if ($Calendar) {
    $linked = @(Get-Events $last.Thread (($t | ForEach-Object { $_.Body }) -join ' ') | Sort-Object Start)
    $next = $linked | Where-Object { $_.End -ge $now } | Select-Object -First 1
    $prev = $linked | Where-Object { $_.End -lt $now } | Select-Object -Last 1
    $sig += '|' + $(if ($next) { $next.Start.ToString('s') } else { '-' })     # a new or passed reminder updates the item
    $calLines = @(
      "reminder: $(if ($next) { Get-Quoted $next.Start.ToString('yyyy-MM-ddTHH:mm') } else { '' })"
      "reminder_title: $(if ($next) { Get-Quoted $next.Subject } else { '' })"
      "last_reminder: $(if ($prev) { Get-Quoted ($prev.Start.ToString('yyyy-MM-ddTHH:mm') + ' ' + $prev.Subject) } else { '' })"
    )
    if ($linked.Count) {
      $calBody = @('## Calendar', '') + @($linked | Select-Object -First 10 | ForEach-Object {
        "- $($_.Start.ToString('yyyy-MM-dd HH:mm')) - $($_.Subject)$(if ($_.End -lt $now) { ' (past)' })" }) + ''
    }
  }
  $pending = Join-Path $Inbox "$Source\$id.md"
  $done = Join-Path $Inbox "_done\$Source\$id.md"
  $old = @($pending, $done) | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($old -and ((Get-Content $old -Raw -Encoding UTF8) -match ('signature: ' + [regex]::Escape((Get-Quoted $sig))))) { $count.same++; continue }

  $replied = @($t | ForEach-Object { $replies[$_.Conv] } | Where-Object { $_ -and $_ -ge $t[0].At } | Sort-Object)
  $from = ($t | ForEach-Object { $_.From } | Select-Object -Unique) -join ', '
  $head = @(
    '---'
    "inbox_id: $(Get-Quoted "$Source/$id")"
    "source: $(Get-Quoted $Source)"
    "title: $(Get-Quoted $last.Thread)"
    "from: $(Get-Quoted $from)"
    "messages: $($t.Count)"
    "first: $(Get-Quoted $t[0].At.ToString('yyyy-MM-ddTHH:mm'))"
    "last: $(Get-Quoted $last.At.ToString('yyyy-MM-ddTHH:mm'))"
    "replied: $(if ($replied.Count) { Get-Quoted $replied[0].ToString('yyyy-MM-dd') } else { '' })"
    "flagged: $(([bool]($t | Where-Object Flag)).ToString().ToLower())"
    "unread: $(@($t | Where-Object Unread).Count)"
    $calLines
    "signature: $(Get-Quoted $sig)"
    "collected: $(Get-Quoted (Get-Date -Format 'yyyy-MM-ddTHH:mm'))"
    '---'
  )
  $body = $calBody + @(foreach ($m in ($t | Sort-Object At -Descending)) { "## $($m.At.ToString('yyyy-MM-dd HH:mm')) - $($m.From)"; ''; $m.Body; '' })
  New-Item -ItemType Directory -Force (Split-Path $pending) | Out-Null
  [IO.File]::WriteAllText($pending, (($head + '' + $body) -join "`n"), (New-Object Text.UTF8Encoding $false))
  if (Test-Path $done) { Remove-Item $done }
  if ($old) { $count.updated++ } else { $count.new++ }
}
"outlook: $(@($msgs).Count) messages in '$Folder' - new $($count.new), updated $($count.updated), unchanged $($count.same) -> $Inbox"
