@echo off
cd /d "%~dp0"
echo Starting AGA Engineering Web Platform on http://127.0.0.1:8000 ...
echo Press Ctrl+C to stop the server.
"C:\Program Files\Blender Foundation\Blender 5.3\5.3\python\bin\python.exe" -m app.server
pause
