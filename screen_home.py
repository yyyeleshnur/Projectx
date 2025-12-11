import tkinter as tk
from tkinter import messagebox, simpledialog


class HomeScreen(tk.Frame):
    def __init__(self, master, switch):
        theme = master.theme
        super().__init__(master, bg=theme["bg"])

        self.master = master
        self.switch = switch
        self.auto_mode = tk.BooleanVar(value=False)

        # Берём пароль из настроек (settings.json)
        self.password = master.password

        # --- Заголовок ---
        header = tk.Frame(self, bg=theme["accent"], height=80)
        header.pack(fill="x")
        tk.Label(
            header,
            text="🐄 RFID Animal Manager",
            font=("Arial Rounded MT Bold", 30),
            bg=theme["accent"],
            fg="white"
        ).pack(pady=15)

        # --- Основные кнопки ---
        container = tk.Frame(self, bg=theme["bg"])
        container.pack(expand=True)

        buttons = [
            ("📡  Сканировать / учёт", "scan", "#43A047"),
            ("➕  Регистрация животного", "register", "#1976D2"),
            ("📋  Список животных", "list", "#009688"),
            ("⚙️  Настройки", "settings", "#F57C00"),
        ]

        for text, screen, color in buttons:
            btn = tk.Button(
                container,
                text=text,
                font=("Arial Rounded MT Bold", 22),
                bg=color,
                fg="white",
                relief="flat",
                height=2,
                width=25,
                activebackground=color,
                activeforeground="white",
                command=lambda s=screen: switch(s)
            )
            btn.pack(pady=18)

        # --- Нижняя панель ---
        footer_frame = tk.Frame(self, bg=theme["bg"])
        footer_frame.pack(side="bottom", fill="x", pady=20)

        # Ползунок авто-режима
        auto_frame = tk.Frame(footer_frame, bg=theme["bg"])
        auto_frame.pack(side="left", padx=40)

        tk.Label(
            auto_frame,
            text="📲 Авто-режим (SMS отчёт каждый день)",
            font=("Arial", 16, "bold"),
            bg=theme["bg"],
            fg="#333"
        ).pack(anchor="w")

        self.auto_slider = tk.Scale(
            auto_frame,
            from_=0, to=1,
            orient="horizontal",
            showvalue=0,
            length=120,
            width=25,
            sliderlength=40,
            troughcolor="#ccc",
            bg=theme["bg"],
            command=self.handle_auto_switch
        )
        self.auto_slider.pack(anchor="w", pady=5)
        self.update_slider_color()

        # Кнопка выхода
        exit_frame = tk.Frame(footer_frame, bg=theme["bg"])
        exit_frame.pack(side="right", padx=40)

        tk.Button(
            exit_frame,
            text="🚪 Выход",
            font=("Arial Rounded MT Bold", 18),
            bg="#D32F2F",
            fg="white",
            relief="flat",
            height=1,
            width=10,
            command=self.secure_exit
        ).pack()

        # --- Подпись ---
        footer = tk.Label(
            self,
            text="Версия 1.0 | Разработано для фермеров 👨‍🌾",
            font=("Arial", 13),
            bg=theme["bg"],
            fg="#777"
        )
        footer.pack(side="bottom", pady=10)

    # === Обработка переключения авто-режима ===
    def handle_auto_switch(self, value):
        new_state = bool(int(value))
        password = simpledialog.askstring(
            "Подтверждение",
            f"Введите пароль, чтобы {'включить' if new_state else 'отключить'} авто-режим:",
            show="*"
        )

        if password == self.master.password:  # ← сверяем с текущим из App
            self.auto_mode.set(new_state)
            self.update_slider_color()
            if new_state:
                messagebox.showinfo("✅ Авто-режим", "Авто-режим включён. Данные будут отправляться ежедневно по SMS.")
            else:
                messagebox.showinfo("❌ Авто-режим", "Авто-режим отключён.")
        else:
            messagebox.showerror("Ошибка", "Неверный пароль!")
            # Возврат ползунка в предыдущее состояние
            self.auto_slider.set(1 if not new_state else 0)

    # === Обновление цвета ползунка ===
    def update_slider_color(self):
        if self.auto_mode.get():
            self.auto_slider.config(troughcolor="#4CAF50")  # зелёный при активном
        else:
            self.auto_slider.config(troughcolor="#ccc")  # серый при выключенном

    # === Безопасный выход ===
    def secure_exit(self):
        password = simpledialog.askstring("Подтверждение выхода", "Введите пароль для выхода:", show="*")
        if password == self.master.password:
            self.master.destroy()
        else:
            messagebox.showerror("Ошибка", "Неверный пароль! Выход отклонён.")
