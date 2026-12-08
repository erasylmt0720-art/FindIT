@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   FindIt -^> GitHub
echo ============================================
echo.

where git >nul 2>nul
if errorlevel 1 (
    echo Git не найден. Установите его с https://git-scm.com
    pause
    exit /b 1
)

rem --- 1. Первый раз: создаём репозиторий в папке проекта ---
if not exist ".git" (
    git init
    git branch -M main
)

rem --- 2. Адрес репозитория на GitHub (спрашиваем только один раз) ---
git remote get-url origin >nul 2>nul
if errorlevel 1 (
    echo Вставьте адрес репозитория, например https://github.com/LOGIN/findit.git
    set /p REPO_URL=Адрес:
    call git remote add origin %%REPO_URL%%
)

rem --- 3. Убираем из репозитория то, что могло попасть туда раньше (база, логи, фото) ---
git rm -r --cached --quiet findit.db findit_error.log data/settings.json uploads >nul 2>nul

rem --- 4. Сохраняем изменения (коммит) ---
git add .
set MSG=
set /p MSG=Описание изменений (Enter = "update"):
if "%MSG%"=="" set MSG=update
git commit -m "%MSG%"

rem --- 5. Отправляем на GitHub ---
git push -u origin main
if errorlevel 1 (
    echo.
    echo Не получилось отправить. Если пишет "rejected", выполните:
    echo     git pull origin main --allow-unrelated-histories
    echo и запустите этот файл ещё раз.
) else (
    echo.
    echo Готово! Проект на GitHub.
)
pause
