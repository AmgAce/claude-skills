@echo off
REM Wrapper used by Windows Task Scheduler. Keeps the working directory
REM pinned to this folder so weekly_sum.py finds .env, and captures any
REM output that isn't already caught by weekly_sum.py's own logging.
cd /d "%~dp0"

if exist venv\Scripts\python.exe (
    set PY=venv\Scripts\python.exe
) else (
    set PY=python
)

"%PY%" weekly_sum.py >> run_weekly_sum_stdout.log 2>&1
