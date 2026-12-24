@echo off
title MIRI - FastAPI Backend
cd /d "%~dp0"

call conda activate cv-agent
fastapi dev api.py

pause