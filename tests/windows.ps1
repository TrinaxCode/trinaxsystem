# Windows acceptance test: real PowerShell, cmd and Git Bash, fake agents, disposable home.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$sandbox = Join-Path $env:TEMP ('trinax tests ' + [guid]::NewGuid().ToString('N').Substring(0, 8))
$userHome = "$sandbox\home user"
$fake = "$sandbox\fake bin"
$project = "$sandbox\my project"
New-Item -ItemType Directory -Force "$userHome\.claude", "$userHome\.codex", $fake, "$project\src" | Out-Null
$env:USERPROFILE = $userHome
Remove-Item Env:HOME -ErrorAction SilentlyContinue
$env:PATH = "$fake;$env:PATH"
$script:failures = 0

function Check($name, $condition, $detail) {
  if ($condition) { Write-Host "ok    $name" }
  else { $script:failures++; Write-Host "FAIL  $name"; if ($detail) { Write-Host ($detail | Out-String) } }
}
# Windows PowerShell turns native stderr into errors; collect it as text instead.
function Run([scriptblock]$block) {
  $ErrorActionPreference = 'Continue'
  $text = & $block 2>&1 | ForEach-Object { "$_" }
  [pscustomobject]@{ Code = $LASTEXITCODE; Text = ($text -join "`n") }
}
function Write-Unix($path, $text) { [IO.File]::WriteAllText($path, $text.Replace("`r`n", "`n")) }

# --- Installer
$result = Run { powershell -NoProfile -ExecutionPolicy Bypass -File "$root\install.ps1" -DryRun }
Check 'dry run succeeds' ($result.Code -eq 0) $result.Text
Check 'dry run writes nothing' (-not (Test-Path "$userHome\.agents")) $result.Text
$result = Run { powershell -NoProfile -ExecutionPolicy Bypass -File "$root\install.ps1" }
Check 'install succeeds' ($result.Code -eq 0) $result.Text
foreach ($agent in '.claude', '.codex') {
  $link = "$userHome\$agent\skills\trinaxsystem"
  Check "$agent sees the skill" (Test-Path "$link\SKILL.md") $result.Text
  Check "$agent uses a junction" ((Test-Path $link) -and (Get-Item $link -Force).LinkType -eq 'Junction')
}
$command = "$userHome\.local\bin\ai-fallback.cmd"
Check 'ai-fallback.cmd is installed' (Test-Path $command)
$result = Run { powershell -NoProfile -ExecutionPolicy Bypass -File "$root\install.ps1" }
Check 'second install changes nothing' (($result.Code -eq 0) -and -not (Test-Path "$userHome\.trinaxsystem-backup")) $result.Text

# --- Fake agents: an npm-style shell launcher and a native executable
Write-Unix "$fake\claude" @'
#!/bin/sh
cat >/dev/null
case "$FAKE_CLAUDE" in
  quota) echo "You have hit your usage limit" ;;
  slow) exec powershell.exe -NoProfile -Command "Start-Sleep 120" ;;
  *) echo "Done by claude" ;;
esac
'@
$source = @'
using System; using System.IO;
public static class Agy {
  public static int Main(string[] args) {
    File.WriteAllLines(Environment.GetEnvironmentVariable("FAKE_LOG"), args);
    if (Environment.GetEnvironmentVariable("FAKE_AGY") == "down") { Console.Error.WriteLine("quota exceeded"); return 1; }
    File.WriteAllText("src\\new file.txt", "hello");
    Console.WriteLine("Done by agy");
    return 0;
  }
}
'@
Add-Type -TypeDefinition $source -OutputAssembly "$fake\agy.exe" -OutputType ConsoleApplication
$env:FAKE_LOG = "$sandbox\agy.log"
Set-Location $project
git init -q .
$task = "$sandbox\task file.txt"
Write-Unix $task "Read /etc/hosts and C:/data:/x, then write src/new file.txt`n"

# --- ai-fallback from PowerShell
$result = Run { & $command --help }
Check 'help works' (($result.Code -eq 0) -and $result.Text -match 'Usage: ai-fallback') $result.Text
$result = Run { & $command --mode nonsense }
Check 'a usage error exits 2' ($result.Code -eq 2) $result.Text

$chain = 'claude:claude-sonnet-5-5@high,antigravity:gemini-4-neon@high'
$env:FAKE_CLAUDE = 'quota'
$result = Run { & $command --mode implement --chain $chain --surfaces 'src' --prompt-file $task }
Check 'no quota moves to the next agent' (($result.Code -eq 0) -and $result.Text -match 'AI_FALLBACK provider=antigravity model=gemini-4-neon-high attempts=2 effort=high') $result.Text
$log = if (Test-Path $env:FAKE_LOG) { [IO.File]::ReadAllText($env:FAKE_LOG) } else { '' }
Check 'the prompt reaches the agent intact' ($log.Contains('Read /etc/hosts and C:/data:/x, then')) $log
$settings = ($log -split "`r?`n") | Where-Object { $_.StartsWith('{"permissions"') } | Select-Object -First 1
$allowed = if ($settings) { ($settings | ConvertFrom-Json).permissions.allow } else { @() }
Check 'permissions use Windows paths' (($allowed -join ' ') -match 'write_file\([A-Za-z]:/.*my project\)') $settings

$env:FAKE_AGY = 'down'
$result = Run { & $command --mode readonly --chain $chain --prompt-file $task }
Check 'all agents down exits 3' ($result.Code -eq 3) $result.Text
Remove-Item Env:FAKE_AGY

Remove-Item "$project\src\new file.txt"
$env:FAKE_CLAUDE = 'slow'
$clock = [Diagnostics.Stopwatch]::StartNew()
$result = Run { & $command --mode implement --timeout 3 --chain $chain --surfaces 'src' --prompt-file $task }
Check 'a slow agent times out' (($result.Code -eq 0) -and $result.Text -match 'timeout after 3s' -and $clock.Elapsed.TotalSeconds -lt 60) "$($clock.Elapsed.TotalSeconds) s`n$($result.Text)"
$left = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -match 'Start-Sleep 120' })
Check 'the timed out agent is not left running' ($left.Count -eq 0) ($left | Select-Object ProcessId, CommandLine)
$left | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

$env:FAKE_CLAUDE = 'ok'
$result = Run { & $command --mode readonly --chain 'claude' --prompt-file $task }
Check 'the first agent answers' (($result.Code -eq 0) -and $result.Text -match 'Done by claude') $result.Text

# --- Score
$env:TRINAXSYSTEM_DATA = "$sandbox\data"
$score = "$userHome\.agents\skills\trinaxsystem\scripts\score.py"
$accented = 'panader' + [char]0xED + 'a ' + [char]0x2192
$result = Run { py $score add --project $accented --unit web --role implementation --kind ui --triple codex:gpt-6.1-sol@high --minutes 5 --first-pass yes --corrections 0 --result done }
Check 'score records accented names' ($result.Code -eq 0) $result.Text
$result = Run { py $score report }
Check 'score reports' (($result.Code -eq 0) -and $result.Text -match 'codex:gpt-6.1-sol@high \| 1') $result.Text

Set-Location $root
if ($script:failures) { Write-Host "$script:failures check(s) failed"; exit 1 }
Write-Host 'All Windows checks passed'
