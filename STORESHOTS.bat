@echo off
rem Makes the Microsoft Store screenshots (store\listing\screenshots). Takes about a minute;
rem don't touch the mouse or keyboard while it runs.
cd /d "%~dp0"
SnapTranslate.exe --storeshots store\listing\screenshots
