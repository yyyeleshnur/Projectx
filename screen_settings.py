import tkinter as tk
from tkinter import simpledialog, messagebox


class SettingsScreen(tk.Frame):
    def __init__(self, master, switch):
        self.master = master
        theme = master.theme
        super().__init__(master, bg=theme["bg"])

        # === Используем настройки и пароль из App ===
        settings_data = master.settings

        # === Верхняя панель ===
        header = tk.Frame(self, bg=theme["accent"], height=80)
        header.pack(fill="x", side="top")

        # Заголовок
        tk.Label(
            header,
            text="⚙️ Настройки",
            font=("Arial Rounded MT Bold", 28),
            bg=theme["accent"],
            fg="white"
        ).pack(side="left", padx=30, pady=10)

        # === Кнопки справа ===
        right_buttons = tk.Frame(header, bg=theme["accent"])
        right_buttons.pack(side="right", padx=20)

        # Переключатели тем
        tk.Button(
            right_buttons,
            text="🌞",
            font=("Arial", 24),
            bg=theme["accent"],
            fg="white",
            relief="flat",
            command=lambda: master.set_theme("light")
        ).pack(side="left", padx=10)

        tk.Button(
            right_buttons,
            text="🌙",
            font=("Arial", 24),
            bg=theme["accent"],
            fg="white",
            relief="flat",
            command=lambda: master.set_theme("dark")
        ).pack(side="left", padx=10)

        # Кнопка "Назад"
        tk.Button(
            right_buttons,
            text="⬅",
            font=("Arial", 28, "bold"),
            bg="white",
            fg=theme["accent"],
            relief="flat",
            command=lambda: switch("home")
        ).pack(side="left", padx=15)

        # === Основной контент ===
        content = tk.Frame(self, bg=theme["bg"])
        content.pack(expand=True, fill="both", pady=20)

        settings = [
            ("📡 Порт RFID", "/dev/ttyUSB0"),
            ("🌐 Режим работы", "Оффлайн"),
        ]

        for name, value in settings:
            frame = tk.Frame(
                content,
                bg=theme["card"],
                highlightbackground=theme["accent"],
                highlightthickness=2
            )
            frame.pack(pady=15, padx=60, fill="x")

            tk.Label(
                frame, text=name,
                font=("Arial Rounded MT Bold", 20),
                bg=theme["card"], fg=theme["text"],
                anchor="w"
            ).pack(side="left", padx=20, pady=15)

            tk.Label(
                frame, text=value,
                font=("Arial", 20),
                bg=theme["card"], fg="#555",
                anchor="e"
            ).pack(side="right", padx=20, pady=15)

        # === Поле для номера телефона ===
        phone_frame = tk.Frame(
            content,
            bg=theme["card"],
            highlightbackground=theme["accent"],
            highlightthickness=2
        )
        phone_frame.pack(pady=15, padx=60, fill="x")

        tk.Label(
            phone_frame,
            text="📞 Номер для отчётов",
            font=("Arial Rounded MT Bold", 20),
            bg=theme["card"],
            fg=theme["text"]
        ).pack(side="left", padx=20, pady=15)

        self.phone_var = tk.StringVar(value=settings_data.get("phone", ""))
        tk.Entry(
            phone_frame,
            textvariable=self.phone_var,
            font=("Arial", 20),
            bg="#F7F7F7",
            fg="#333",
            relief="flat",
            width=20,
            justify="center"
        ).pack(side="right", padx=20, pady=10)

        # === Кнопка изменить пароль ===
        tk.Button(
            self,
            text="🔑 Изменить пароль",
            font=("Arial Rounded MT Bold", 18),
            bg="#FFC107",
            fg="black",
            relief="flat",
            command=self.change_password
        ).pack(pady=15)

        # === Кнопка сохранить ===
        tk.Button(
            self,
            text="💾 Сохранить",
            font=("Arial Rounded MT Bold", 20),
            bg=theme["button_bg"],
            fg=theme["button_fg"],
            activebackground=theme["accent"],
            activeforeground="white",
            relief="flat",
            command=self.ask_password_and_save
        ).pack(pady=25)

        # === Подпись ===
        tk.Label(
            self,
            text="Версия 1.0 | Разработано для фермеров 👨‍🌾",
            font=("Arial", 14),
            bg=theme["bg"],
            fg="#777"
        ).pack(side="bottom", pady=10)

    # === Методы ===
    def ask_password_and_save(self):
        """Запрашивает пароль перед сохранением"""
        password = simpledialog.askstring("🔐 Пароль", "Введите пароль для сохранения:", show="*")
        if password is None:
            return
        if password != self.master.password:
            messagebox.showerror("Ошибка", "Неверный пароль!")
            return
        self.save_settings()

    def save_settings(self):
        """Сохраняет настройки"""
        phone = self.phone_var.get().strip()
        self.master.settings["phone"] = phone
        self.master.settings["password"] = self.master.password
        self.master.save_settings()  # используем метод из App
        messagebox.showinfo("✅ Успех", "Настройки сохранены!")

    def change_password(self):
        """Меняет пароль (с проверкой старого)"""
        old_pass = simpledialog.askstring("🔐 Текущий пароль", "Введите старый пароль:", show="*")
        if old_pass is None:
            return
        if old_pass != self.master.password:
            messagebox.showerror("Ошибка", "Неверный пароль!")
            return

        new_pass = simpledialog.askstring("🆕 Новый пароль", "Введите новый пароль:", show="*")
        if not new_pass:
            messagebox.showwarning("Внимание", "Пароль не может быть пустым!")
            return

        confirm = simpledialog.askstring("🔁 Подтверждение", "Повторите новый пароль:", show="*")
        if new_pass != confirm:
            messagebox.showerror("Ошибка", "Пароли не совпадают!")
            return

        self.master.update_password(new_pass)
