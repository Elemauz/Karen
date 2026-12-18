@echo off
"%~dp0postgresql\bin\pg_ctl.exe" -D "%~dp0postgresql\data" -m fast -w stop
