import os
import json

DATA_DIR = "data"
SETTINGS_FILE = "settings.json"


def ensure_dirs():
    """Создаёт необходимые папки проекта."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, "logs"), exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, "photos"), exist_ok=True)


def load_settings():
    """Загружает или создаёт settings.json."""
    default_data = {"phone": "", "password": "123"}
    if not os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(default_data, f, ensure_ascii=False, indent=4)
        return default_data

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Добавим отсутствующие ключи
        for k, v in default_data.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return default_data
