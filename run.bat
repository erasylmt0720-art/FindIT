@echo off
chcp 65001 >nul
if not exist .venv (
  echo Первый запуск: ставим библиотеки...
  python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
.venv\Scripts\python main.py
