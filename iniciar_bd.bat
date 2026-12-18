@echo off
"%~dp0postgresql\bin\pg_ctl.exe" -D "%~dp0postgresql\data" -l "%~dp0postgresql\postgres.log" -w start
