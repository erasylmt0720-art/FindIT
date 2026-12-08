@echo off
chcp 65001 >nul
echo === Сборка FindIt.exe ===
pip install pyinstaller
pyinstaller --noconfirm --windowed --name FindIt --collect-all customtkinter ^
  --add-data "assets;assets" --add-data "data;data" main.py
echo.
echo Копируем редактируемые папки рядом с EXE...
xcopy /E /I /Y data dist\FindIt\data >nul
mkdir dist\FindIt\uploads\items dist\FindIt\uploads\avatars dist\FindIt\uploads\chat 2>nul
echo.
echo Готово: dist\FindIt\FindIt.exe  (папку FindIt можно целиком копировать на другой ПК)
echo Если используете MySQL, добавьте в команду выше: --hidden-import pymysql
pause
