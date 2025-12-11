import tkinter as tk
from tkinter import messagebox
import json
import os

from screen_home import HomeScreen
from screen_scan import ScanScreen
from screen_batch_register import BatchRegisterScreen
from screen_list import ListScreen
from screen_settings import SettingsScreen


class AppHeader(tk.Frame):
    """Единая шапка приложения с заголовком и кнопкой 'Назад'."""
    def __init__(self, master, title, on_back=None):
        theme = master.theme
        super().__init__(master, bg=theme["accent"], height=70)
        self.pack_propagate(False)

        if on_back:
            tk.Button(
                self,
                text="←",
                font=("Arial", 20, "bold"),
                bg=theme["accent"],
                fg="white",
                activebackground=theme["accent"],
                activeforeground="white",
                relief="flat",
                command=on_back
            ).pack(side="left", padx=25)

        tk.Label(
            self,
            text=title,
            font=("Segoe UI Semibold", 26),
            bg=theme["accent"],
            fg="white"
        ).pack(side="left", padx=20)


class App(tk.Tk):
    SETTINGS_FILE = "settings.json"

    def __init__(self):
        super().__init__()

        # --- Основные параметры окна ---
        self.title("🐄 RFID Animal Manager")
        self.geometry("1024x600")
        self.minsize(800, 480)
        self.configure(bg="#E8ECEF")
        self.attributes("-fullscreen", True)
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))

        try:
            self.iconbitmap("assets/icon.ico")
        except Exception:
            pass

        # --- Цветовая палитра ---
        self.theme = {
            "bg": "#E8ECEF",
            "card": "#FFFFFF",
            "accent": "#4CAF50",
            "text": "#222222",
            "danger": "#E74C3C",
            "button_bg": "#4CAF50",
            "button_fg": "#FFFFFF",
        }

        # --- Настройки ---
        self.settings = self.load_settings()
        self.password = self.settings.get("password", "123")


        # --- Экранная навигация ---
        self.screens = {
            "home": HomeScreen,
            "scan": ScanScreen,
            "register": BatchRegisterScreen,
            "list": ListScreen,
            "settings": SettingsScreen,
        }

        self.current_screen = None
        self.show_screen("home")

    # === Настройки ===
    def load_settings(self):
        """Загружает настройки из JSON или создаёт новый файл с паролем."""
        default_data = {"phone": "", "password": "123"}

        if not os.path.exists(self.SETTINGS_FILE):
            with open(self.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(default_data, f, ensure_ascii=False, indent=4)
            print("[INFO] settings.json создан с паролем по умолчанию 123")
            return default_data

        try:
            with open(self.SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            # добавляем недостающие ключи
            for k, v in default_data.items():
                data.setdefault(k, v)

            return data

        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка чтения настроек:\n{e}")
            return default_data

    def save_settings(self):
        """Сохраняет настройки (например, при смене пароля)."""
        try:
            self.settings["password"] = self.password
            with open(self.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
            print(f"[INFO] Пароль сохранён: {self.password}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить настройки:\n{e}")

    def update_password(self, new_password: str):
        """Меняет пароль и сохраняет его."""
        self.password = new_password
        self.save_settings()
        messagebox.showinfo("✅ Успех", "Пароль успешно обновлён!")

    # === Экранная логика ===
    def show_screen(self, name):
        """Переключает экран с очисткой предыдущего."""
        if self.current_screen:
            if hasattr(self.current_screen, "on_close"):
                self.current_screen.on_close()
            self.current_screen.destroy()

        frame_class = self.screens.get(name)
        if not frame_class:
            messagebox.showerror("Ошибка", f"Экран '{name}' не найден!")
            return

        self.current_screen = frame_class(self, self.show_screen)
        self.current_screen.pack(fill="both", expand=True)

    def set_theme(self, mode: str):
        """Смена светлой/тёмной темы."""
        if mode == "dark":
            self.theme = {
                "bg": "#1E1E1E",
                "card": "#2C2C2C",
                "accent": "#81C784",
                "text": "#FFFFFF",
                "danger": "#E74C3C",
                "button_bg": "#43A047",
                "button_fg": "#FFFFFF"
            }
        else:
            self.theme = {
                "bg": "#E8ECEF",
                "card": "#FFFFFF",
                "accent": "#4CAF50",
                "text": "#222222",
                "danger": "#E74C3C",
                "button_bg": "#4CAF50",
                "button_fg": "#FFFFFF"
            }

        # Перерисовываем текущий экран
        if self.current_screen:
            current = self.current_screen.__class__.__name__.lower().replace("screen", "")
            self.show_screen(current if current in self.screens else "home")


if __name__ == "__main__":
    app = App()
    app.mainloop()
