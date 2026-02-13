@echo off
title quest completer - made by emodi
color 0b

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo python is not installed, go get it from python.org
    pause
    exit
)

pip install websocket-client -q
python quest_completer.py
