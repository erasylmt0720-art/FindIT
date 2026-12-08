"""Точка входа FindIt. Запуск:  python main.py

Если при запуске что-то сломалось, вы увидите окно с текстом ошибки,
а такой же текст попадёт в файл findit_error.log рядом с программой."""
import sys
import time
import traceback
from pathlib import Path

BASE = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent


def show_fatal(text):
    print(text, file=sys.stderr)
    try:
        with open(BASE / "findit_error.log", "a", encoding="utf-8") as f:
            f.write(time.strftime("%d.%m.%Y %H:%M:%S") + "\n" + text + "\n")
    except OSError:
        pass
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror("FindIt не запустился",
                             "Пришлите этот текст разработчику:\n\n" + text[-1500:])
        root.destroy()
    except Exception:
        pass


def main():
    try:
        from app import run
        run()
    except Exception:
        show_fatal(traceback.format_exc())


if __name__ == "__main__":
    main()
