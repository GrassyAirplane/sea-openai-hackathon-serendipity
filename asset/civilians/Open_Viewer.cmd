@echo off
cd /d "%~dp0"
start "Civilian animation viewer" /min node server.mjs
start "" http://127.0.0.1:8937
