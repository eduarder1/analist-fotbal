@echo off
setlocal
set "page=%~dp0data\Analist-fotbal.html"
if not exist "%page%" (
 echo Genereaza mai intai raportul cu epl.py.
 pause
 exit /b 1
)
set "edge=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if exist "%edge%" (
 start "" "%edge%" "--app=file:///%page:\=/%"
) else (
 start "" "%page%"
)
