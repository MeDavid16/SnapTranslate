@echo off
cd /d "%~dp0"
echo Running the SnapTranslate self-test (3-5 minutes). Windows will flash - please do not use the mouse.
start /wait "" "%~dp0SnapTranslate.exe" --selftest "%~dp0selftest_report"
echo Done. Report: selftest_report\report.txt
