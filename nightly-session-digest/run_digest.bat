@echo off
REM Wrapper used by Windows Task Scheduler. Keeps the working directory
REM pinned to this folder so digest.py finds .env, and captures any output
REM that isn't already caught by digest.py's own logging.
cd /d "%~dp0"

if exist venv\Scripts\python.exe (
    set PY=venv\Scripts\python.exe
) else (
    set PY=python
)

"%PY%" digest.py >> run_digest_stdout.log 2>&1
