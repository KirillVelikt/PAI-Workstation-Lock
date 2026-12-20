from __future__ import annotations
import getpass
import hashlib
import json
import secrets
from pathlib import Path

path = Path(__file__).resolve().parent / "settings.json"
first = getpass.getpass("Новый пароль блокировки: ")
second = getpass.getpass("Повторите пароль: ")
if len(first) < 4:
    raise SystemExit("Пароль должен содержать минимум 4 символа.")
if first != second:
    raise SystemExit("Пароли не совпадают.")
try:
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
except (OSError, json.JSONDecodeError):
    data = {}
salt = secrets.token_bytes(16)
iterations = 180_000
data.update({
    "password_salt": salt.hex(),
    "password_hash": hashlib.pbkdf2_hmac("sha256", first.encode("utf-8"), salt, iterations).hex(),
    "iterations": iterations,
    "title": data.get("title", "PAI • Защита рабочего места"),
    "message": data.get("message", "Доступ к этому компьютеру временно ограничен. Для продолжения работы обратитесь к системному администратору."),
})
path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
print("Пароль успешно изменён в settings.json.")
