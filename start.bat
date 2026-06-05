
@echo off
title LiteChat X
pip install -r backend\requirements.txt
start http://127.0.0.1:8000
uvicorn backend.main:app --reload
