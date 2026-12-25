@echo off
title MIRI - FastAPI Backend

REM Change to the project root (parent of the dev directory)
cd /d "%~dp0.."

call conda activate cv-agent
fastapi dev api.py

pause