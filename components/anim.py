"""Маленькие анимации."""


def count_up(label, target, steps=20, delay=25):
    """Число на карточке «набегает» от 0 до значения."""
    def tick(i=0):
        try:
            if not label.winfo_exists():
                return
            t = i / steps
            label.configure(text=str(round(target * (1 - (1 - t) ** 3))))
        except Exception:
            return
        if i < steps:
            label.after(delay, lambda: tick(i + 1))
    tick()
