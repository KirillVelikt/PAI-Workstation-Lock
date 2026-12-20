from __future__ import annotations

import hashlib
import hmac
import json
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import font as tkfont

APP_NAME = "PAI Workstation Lock"
DEFAULT_PASSWORD = "1234"
DEFAULT_SALT = bytes.fromhex("a7" * 16)
DEFAULT_ITERATIONS = 180_000
BG_TOP = (9, 20, 36)
BG_BOTTOM = (14, 42, 57)
CARD = "#10263A"
CARD_BORDER = "#28465B"
TEXT = "#F4F8FC"
MUTED = "#9EB2C3"
TEAL = "#22C7B5"
TEAL_HOVER = "#16A995"
RED = "#FF7676"


def app_directory() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def load_settings() -> dict:
    path = app_directory() / "settings.json"
    if not path.exists():
        return {
            "password_salt": DEFAULT_SALT.hex(),
            "password_hash": hashlib.pbkdf2_hmac(
                "sha256", DEFAULT_PASSWORD.encode(), DEFAULT_SALT, DEFAULT_ITERATIONS
            ).hex(),
            "iterations": DEFAULT_ITERATIONS,
            "title": "PAI • Защита рабочего места",
            "message": "Доступ к этому компьютеру временно ограничен. Для продолжения работы обратитесь к системному администратору.",
        }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        salt = bytes.fromhex(str(data["password_salt"]))
        stored_hash = str(data["password_hash"])
        iterations = int(data.get("iterations", DEFAULT_ITERATIONS))
        if len(salt) < 16 or len(stored_hash) != 64 or not 100_000 <= iterations <= 2_000_000:
            raise ValueError("Некорректные параметры пароля")
        data["_salt"] = salt
        data["_hash"] = stored_hash
        data["_iterations"] = iterations
        return data
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
        # Fail closed: invalid custom settings must not silently restore the default password.
        raise RuntimeError(
            "Не удалось прочитать settings.json. Проверьте файл настроек или восстановите его из архива."
        )


def verify_password(candidate: str, settings: dict) -> bool:
    candidate_hash = hashlib.pbkdf2_hmac(
        "sha256", candidate.encode("utf-8"), settings["_salt"], settings["_iterations"]
    ).hex()
    return hmac.compare_digest(candidate_hash, settings["_hash"])


def hex_mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> str:
    rgb = tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    return "#%02x%02x%02x" % rgb


class WorkstationLock:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.configure(bg="#0B1A2B")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)
        self.root.protocol("WM_DELETE_WINDOW", self.emergency_exit)
        self.root.bind("<Control-Shift-F12>", self.emergency_exit)
        self.root.bind("<Return>", self.try_unlock)
        self.root.bind("<Configure>", self.on_resize)

        self.canvas = tk.Canvas(self.root, highlightthickness=0, bd=0, bg="#0B1A2B")
        self.canvas.pack(fill="both", expand=True)
        self.window_id = None
        self.card_width = 540
        self.card_height = 470
        self.failed_attempts = 0
        self.cooldown_until = 0.0
        self.cooldown_job = None
        self.message_var = tk.StringVar(value="")
        self.clock_var = tk.StringVar(value="")
        self._build_card()
        self.root.after(50, self.draw_background)
        self.root.after(100, self.position_card)
        self.update_clock()
        self.password_entry.focus_force()

    def _build_card(self) -> None:
        self.card = tk.Frame(self.canvas, bg=CARD, highlightthickness=1, highlightbackground=CARD_BORDER)
        self.card.pack_propagate(False)

        header = tk.Frame(self.card, bg=CARD)
        header.pack(fill="x", padx=38, pady=(30, 0))
        tk.Label(header, text="●  ЗАЩИЩЁННЫЙ СЕАНС", fg=TEAL, bg=CARD,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w")

        tk.Label(self.card, text="РАБОЧЕЕ МЕСТО\nЗАБЛОКИРОВАНО", fg=TEXT, bg=CARD,
                 font=("Segoe UI", 25, "bold"), justify="left", anchor="w").pack(
                     fill="x", padx=38, pady=(20, 8))
        tk.Label(self.card, text="Для продолжения работы введите пароль доступа.",
                 fg=MUTED, bg=CARD, font=("Segoe UI", 10), anchor="w").pack(
                     fill="x", padx=38, pady=(0, 24))

        tk.Label(self.card, text="ПАРОЛЬ ДОСТУПА", fg="#C6D5E1", bg=CARD,
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=38, pady=(0, 8))

        input_shell = tk.Frame(self.card, bg="#203D52", padx=1, pady=1)
        input_shell.pack(fill="x", padx=38)
        self.password_entry = tk.Entry(
            input_shell, show="●", bd=0, relief="flat", bg="#0B1D2E", fg=TEXT,
            insertbackground=TEAL, font=("Segoe UI", 15), highlightthickness=0
        )
        self.password_entry.pack(fill="x", ipady=13, padx=1, pady=1)
        self.password_entry.bind("<Return>", self.try_unlock)

        self.message_label = tk.Label(self.card, textvariable=self.message_var, fg=RED,
                                      bg=CARD, font=("Segoe UI", 9), anchor="w")
        self.message_label.pack(fill="x", padx=38, pady=(8, 0))

        self.unlock_button = tk.Button(
            self.card, text="РАЗБЛОКИРОВАТЬ  →", command=self.try_unlock,
            bg=TEAL, fg="#06221F", activebackground=TEAL_HOVER, activeforeground="#FFFFFF",
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"),
            padx=14, pady=13, takefocus=True
        )
        self.unlock_button.pack(fill="x", padx=38, pady=(18, 0))
        self.unlock_button.bind("<Enter>", lambda _e: self.unlock_button.configure(bg=TEAL_HOVER))
        self.unlock_button.bind("<Leave>", lambda _e: self.unlock_button.configure(bg=TEAL))

        tk.Label(self.card, text="Нет пароля? Обратитесь к системному администратору.",
                 fg=MUTED, bg=CARD, font=("Segoe UI", 9), wraplength=450,
                 justify="center").pack(fill="x", padx=28, pady=(22, 24))

    def draw_background(self) -> None:
        self.canvas.delete("background")
        w = max(self.root.winfo_width(), 800)
        h = max(self.root.winfo_height(), 600)
        steps = 100
        for i in range(steps):
            y1 = int(h * i / steps)
            y2 = int(h * (i + 1) / steps) + 1
            self.canvas.create_rectangle(
                0, y1, w, y2,
                fill=hex_mix(BG_TOP, BG_BOTTOM, i / max(steps - 1, 1)),
                outline="", tags="background"
            )
        # Subtle decorative rings; they do not capture input or interfere with Windows shortcuts.
        self.canvas.create_oval(w - 360, -190, w + 160, 330, outline="#1A4657", width=2, tags="background")
        self.canvas.create_oval(w - 300, -130, w + 100, 270, outline="#17394B", width=1, tags="background")
        self.canvas.create_oval(-210, h - 260, 260, h + 210, outline="#17394B", width=2, tags="background")
        self.canvas.create_text(42, 36, text="PAI  /  WORKSTATION SECURITY", fill="#9BB2C3",
                                anchor="w", font=("Segoe UI", 9, "bold"), tags="background")
        self.canvas.create_text(w - 42, 36, text="ЛОКАЛЬНЫЙ ЭКРАН ДОСТУПА", fill="#7894A8",
                                anchor="e", font=("Segoe UI", 8, "bold"), tags="background")
        self.canvas.create_text(w / 2, h - 62,
                                text="Аварийный выход: Ctrl + Shift + F12   •   Системные средства Windows остаются доступны",
                                fill="#7894A8", font=("Segoe UI", 8), tags="background")
        self.position_card()

    def position_card(self) -> None:
        if not hasattr(self, "card"):
            return
        w = max(self.root.winfo_width(), 800)
        h = max(self.root.winfo_height(), 600)
        card_w = min(self.card_width, w - 36)
        card_h = min(self.card_height, h - 120)
        if self.window_id is None:
            self.window_id = self.canvas.create_window(w / 2, h / 2, window=self.card,
                                                        width=card_w, height=card_h)
        else:
            self.canvas.coords(self.window_id, w / 2, h / 2)
            self.canvas.itemconfigure(self.window_id, width=card_w, height=card_h)

    def on_resize(self, _event=None) -> None:
        if getattr(self, "_resize_pending", False):
            return
        self._resize_pending = True
        self.root.after(100, self._finish_resize)

    def _finish_resize(self) -> None:
        self._resize_pending = False
        self.draw_background()

    def update_clock(self) -> None:
        self.clock_var.set(datetime.now().strftime("%d.%m.%Y  •  %H:%M:%S"))
        self.root.after(1000, self.update_clock)

    def try_unlock(self, _event=None) -> str:
        import time
        if time.monotonic() < self.cooldown_until:
            return "break"
        candidate = self.password_entry.get()
        if verify_password(candidate, self.settings):
            self.message_var.set("Доступ разрешён. Завершение блокировки…")
            self.message_label.configure(fg=TEAL)
            self.unlock_button.configure(state="disabled", text="ДОСТУП РАЗРЕШЁН")
            self.root.after(350, self.root.destroy)
            return "break"
        self.failed_attempts += 1
        self.password_entry.delete(0, "end")
        if self.failed_attempts >= 5:
            self.cooldown_until = time.monotonic() + 15
            self.failed_attempts = 0
            self.message_var.set("Слишком много попыток. Повторите через 15 секунд.")
            self.update_cooldown()
        else:
            left = 5 - self.failed_attempts
            self.message_var.set(f"Неверный пароль. Осталось попыток до паузы: {left}.")
        self.password_entry.focus_set()
        return "break"

    def update_cooldown(self) -> None:
        import time
        remaining = int(self.cooldown_until - time.monotonic() + 0.99)
        if remaining > 0:
            self.message_var.set(f"Слишком много попыток. Повторите через {remaining} сек.")
            self.root.after(500, self.update_cooldown)
        else:
            self.message_var.set("")
            self.password_entry.focus_set()

    def emergency_exit(self, _event=None) -> str:
        self.root.destroy()
        return "break"

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    try:
        WorkstationLock().run()
    except Exception as exc:
        # No password or other sensitive values are written to disk.
        import ctypes
        try:
            ctypes.windll.user32.MessageBoxW(0, str(exc), APP_NAME, 0x10)
        except Exception:
            print(f"{APP_NAME}: {exc}", file=sys.stderr)
        raise
