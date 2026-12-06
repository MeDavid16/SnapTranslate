@echo off
rem Saves the main window in every style (light and dark) to the styles folder.
cd /d "%~dp0"
SnapTranslate.exe --styles styles
