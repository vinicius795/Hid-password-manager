@echo off
setlocal

arduino-cli compile --fqbn arduino:avr:leonardo --build-property upload.maximum_size=32256 "%~dp0."
exit /b %ERRORLEVEL%
