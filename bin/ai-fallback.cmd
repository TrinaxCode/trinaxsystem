@echo off
rem Runs ai-fallback with Git Bash, so it works from PowerShell and cmd.
rem cmd expands the arguments: never pass it values that contain " & | < > ^ or %.
rem Free text belongs in the prompt file.
setlocal
if not defined HOME set "HOME=%USERPROFILE%"
set "GIT_BASH="
if defined CLAUDE_CODE_GIT_BASH_PATH if exist "%CLAUDE_CODE_GIT_BASH_PATH%" set "GIT_BASH=%CLAUDE_CODE_GIT_BASH_PATH%"
if not defined GIT_BASH if exist "%ProgramFiles%\Git\bin\bash.exe" set "GIT_BASH=%ProgramFiles%\Git\bin\bash.exe"
if not defined GIT_BASH if exist "%LocalAppData%\Programs\Git\bin\bash.exe" set "GIT_BASH=%LocalAppData%\Programs\Git\bin\bash.exe"
if not defined GIT_BASH for /f "delims=" %%G in ('%SystemRoot%\System32\where.exe $PATH:git.exe 2^>nul') do if not defined GIT_BASH if exist "%%~dpG..\bin\bash.exe" set "GIT_BASH=%%~dpG..\bin\bash.exe"
if not defined GIT_BASH (
  echo ai-fallback: Git Bash not found. Install Git for Windows: winget install Git.Git 1>&2
  exit /b 2
)
"%GIT_BASH%" "%~dp0ai-fallback" %*
exit /b %ERRORLEVEL%
