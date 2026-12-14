<#
.SYNOPSIS
  Installs trinaxsystem on Windows. Finds Git Bash and runs install.sh with it.
.PARAMETER DryRun
  Print every action without changing anything.
.PARAMETER AddToPath
  Also add %USERPROFILE%\.local\bin to your user PATH.
#>
[CmdletBinding()]
param([switch]$DryRun, [switch]$AddToPath)
$ErrorActionPreference = 'Stop'

function Find-GitBash {
  $candidates = @($env:CLAUDE_CODE_GIT_BASH_PATH)
  foreach ($base in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs")) {
    if ($base) { $candidates += "$base\Git\bin\bash.exe" }
  }
  # git.exe lives in Git\cmd or Git\mingw64\bin. The bash.exe in System32 is WSL, not this one.
  $git = Get-Command git.exe -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($git) {
    $folder = Split-Path $git.Source
    foreach ($step in 1..2) {
      $folder = Split-Path $folder
      if ($folder) { $candidates += "$folder\bin\bash.exe" }
    }
  }
  $candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
}

$bash = Find-GitBash
if (-not $bash) {
  [Console]::Error.WriteLine('Git Bash not found. Install Git for Windows and run this again: winget install Git.Git')
  exit 2
}

# The agents read their settings from USERPROFILE, whatever HOME says.
$previousHome = $env:HOME
$env:HOME = $env:USERPROFILE
try {
  $arguments = @("$PSScriptRoot\install.sh")
  if ($DryRun) { $arguments += '--dry-run' }
  & $bash @arguments
  $code = $LASTEXITCODE
} finally {
  $env:HOME = $previousHome
}
if ($code -ne 0) { exit $code }

$localBin = "$env:USERPROFILE\.local\bin"
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($userPath -split ';') -notcontains $localBin) {
  if ($AddToPath -and -not $DryRun) {
    [Environment]::SetEnvironmentVariable('Path', (@($userPath, $localBin) | Where-Object { $_ }) -join ';', 'User')
    Write-Host "Added $localBin to your user PATH. Open a new terminal to use it."
  } else {
    Write-Host "Add $localBin to your PATH to run ai-fallback, or run this installer again with -AddToPath."
  }
}
exit 0
