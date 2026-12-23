@echo off
setlocal EnableExtensions EnableDelayedExpansion

if "%~1"=="" goto usage
if "%~2"=="" goto usage
set "SRC=%~f1"
set "OUT=%~f2"
set "EXPECTED=7a924cf9bec27abc421fcd0076c3baa0fd8abbed70f54f35c1b3d24e1140d3ea"
set "PATCH_SOURCE=%SRC%"
set "PATCH_OUTPUT=%OUT%"
powershell -NoProfile -Command "$s=[IO.Path]::GetFullPath($env:PATCH_SOURCE).TrimEnd('\')+'\'; $o=[IO.Path]::GetFullPath($env:PATCH_OUTPUT); if($o.StartsWith($s,[StringComparison]::OrdinalIgnoreCase)){exit 7}"
if errorlevel 1 (
  echo Output must be outside the original game directory.
  exit /b 1
)

if not exist "%SRC%\data.win" (
  echo Missing "%SRC%\data.win". Extract the original v0.1.4 package first.
  exit /b 1
)
if /I "%SRC%"=="%OUT%" (
  echo Output must be a separate copy, not the original directory.
  exit /b 1
)
if exist "%OUT%" (
  echo Output path already exists. Choose a new directory: "%OUT%"
  exit /b 1
)
where xdelta3 >nul 2>nul
if errorlevel 1 (
  echo xdelta3.exe must be installed and available in PATH.
  exit /b 1
)
set "ACTUAL="
for /f "tokens=*" %%H in ('certutil -hashfile "%SRC%\data.win" SHA256 ^| findstr /r /v /i "hash CertUtil"') do set "ACTUAL=%%H"
set "ACTUAL=!ACTUAL: =!"
if /I not "!ACTUAL!"=="%EXPECTED%" (
  echo Wrong base data.win SHA-256: !ACTUAL!
  echo Expected: %EXPECTED%
  exit /b 1
)

mkdir "%OUT%"
robocopy "%SRC%" "%OUT%" /E /COPY:DAT /R:1 /W:1 >nul
if errorlevel 8 (
  echo Failed to copy the original game directory.
  exit /b 1
)
attrib -R "%OUT%\data.win" "%OUT%\Localization\AvailableLanguages.json"
if errorlevel 1 (
  echo Failed to clear read-only attributes in the output copy.
  exit /b 1
)
xdelta3 -d -s "%SRC%\data.win" "%~dp0patch\data.win.xdelta" "%OUT%\data.win.patch.tmp"
if errorlevel 1 exit /b 1
move /Y "%OUT%\data.win.patch.tmp" "%OUT%\data.win" >nul
copy /Y "%~dp0overlay\Localization\AvailableLanguages.json" "%OUT%\Localization\AvailableLanguages.json" >nul
copy /Y "%~dp0overlay\Localization\StringsCN.json" "%OUT%\Localization\StringsCN.json" >nul
copy /Y "%~dp0overlay\CREDITS.md" "%OUT%\CREDITS.md" >nul
xcopy "%~dp0overlay\Localization\SpritesCN\*" "%OUT%\Localization\SpritesCN\" /E /I /Y >nul

echo Simplified Chinese patch applied to: "%OUT%"
echo Original source directory was left unchanged.
exit /b 0

:usage
echo Usage: %~nx0 ^<extracted-original-game-dir^> ^<new-output-dir^>
echo Requires xdelta3.exe in PATH. The source directory is never modified.
exit /b 2
