import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import random
import sqlite3
import os


class BatchRegisterScreen(tk.Frame):
    def __init__(self, master, switch, db_path=None):
        theme = master.theme
        super().__init__(master, bg=theme["bg"])

        self.switch = switch
        self.db_path = db_path or os.path.join("data", "animals.db")
        self.create_database()
        self.scanned_tags = []

        # === HEADER ===
        header = tk.Frame(self, bg=theme["accent"], height=80)
        header.pack(fill="x", side="top")

        tk.Label(
            header,
            text="🏷 Массовая регистрация",
            font=("Arial Rounded MT Bold", 30),
            bg=theme["accent"],
            fg="white"
        ).pack(side="left", padx=30)

        tk.Button(
            header,
            text="⬅",
            font=("Arial Rounded MT Bold", 26),
            bg=theme["accent"],
            fg="white",
            relief="flat",
            activebackground=theme["accent"],
            activeforeground="white",
            bd=0,
            command=lambda: switch("home")
        ).pack(side="right", padx=30)

        # === CONTENT ===
        content = tk.Frame(self, bg=theme["bg"])
        content.pack(fill="both", expand=True, padx=40, pady=20)

        # --- Карточка параметров ---
        params_card = tk.Frame(content, bg=theme["card"], highlightbackground=theme["accent"], highlightthickness=2)
        params_card.pack(fill="x", pady=10, ipadx=10, ipady=10)

        tk.Label(
            params_card,
            text="⚙️ Параметры регистрации",
            font=("Arial Rounded MT Bold", 26),
            bg=theme["card"], fg=theme["text"]
        ).grid(row=0, column=0, columnspan=2, pady=(10, 20))

        def add_row(label, widget, row):
            tk.Label(params_card, text=label, font=("Arial", 20), bg=theme["card"], fg=theme["text"])\
                .grid(row=row, column=0, sticky="w", padx=30, pady=8)
            widget.grid(row=row, column=1, sticky="w", padx=20, pady=8)

        # Порода
        self.breed_var = tk.StringVar()
        breed_cb = ttk.Combobox(params_card, textvariable=self.breed_var, values=[
            "Абердин-Ангус", "Герефорд", "Симментальская", "Казахская белоголовая"
        ], font=("Arial", 18), width=25)
        add_row("🐄 Порода:", breed_cb, 1)

        # Год рождения
        self.year_var = tk.StringVar(value=str(datetime.datetime.now().year))
        year_entry = tk.Entry(params_card, textvariable=self.year_var, font=("Arial", 18), width=10)
        add_row("📅 Год рождения:", year_entry, 2)

        # Пол
        self.sex_var = tk.StringVar(value="Самец")
        sex_frame = tk.Frame(params_card, bg=theme["card"])
        tk.Radiobutton(sex_frame, text="Самец", variable=self.sex_var, value="Самец",
                       font=("Arial", 18), bg=theme["card"], fg=theme["text"])\
            .pack(side="left", padx=10)
        tk.Radiobutton(sex_frame, text="Самка", variable=self.sex_var, value="Самка",
                       font=("Arial", 18), bg=theme["card"], fg=theme["text"])\
            .pack(side="left", padx=30)
        add_row("⚤ Пол:", sex_frame, 3)

        # Группа
        self.group_var = tk.StringVar()
        group_entry = tk.Entry(params_card, textvariable=self.group_var, font=("Arial", 18), width=25)
        add_row("📋 Группа:", group_entry, 4)

        # --- Кнопка запуска ---
        tk.Button(
            content,
            text="🚀 Начать сканирование",
            font=("Arial Rounded MT Bold", 26),
            bg=theme["accent"],
            fg="white",
            activebackground="#43A047",
            relief="flat",
            padx=60, pady=15,
            command=self.start_scan
        ).pack(pady=30)

        # --- Нижняя панель ---
        footer = tk.Frame(self, bg=theme["bg"])
        footer.pack(fill="x", pady=15)

        self.count_label = tk.Label(
            footer,
            text="Зарегистрировано: 0",
            font=("Arial Rounded MT Bold", 20),
            bg=theme["bg"],
            fg=theme["text"]
        )
        self.count_label.pack(side="left", padx=50)

        tk.Button(
            footer,
            text="📡 Считанные метки",
            font=("Arial Rounded MT Bold", 18),
            bg=theme["button_bg"],
            fg=theme["button_fg"],
            relief="flat",
            padx=40, pady=10,
            command=self.show_scanned_window
        ).pack(side="right", padx=20)

        tk.Button(
            footer,
            text="🗑 Очистить",
            font=("Arial Rounded MT Bold", 18),
            bg=theme["danger"],
            fg="white",
            relief="flat",
            padx=40, pady=10,
            command=self.clear_log
        ).pack(side="right", padx=20)

    # === БАЗА ДАННЫХ ===
    def create_database(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS animals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rfid TEXT UNIQUE,
                breed TEXT,
                year INTEGER,
                sex TEXT,
                group_name TEXT,
                created_at TEXT,
                deleted_at TEXT,
                photo TEXT
            )
        """)
        conn.commit()
        conn.close()

    def save_to_db(self, tag_data):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR IGNORE INTO animals (rfid, breed, year, sex, group_name, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            tag_data["rfid"],
            tag_data["breed"],
            tag_data["year"],
            tag_data["sex"],
            tag_data["group"],
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))
        conn.commit()
        conn.close()

    # === ЛОГИКА СКАНИРОВАНИЯ ===
    def start_scan(self):
        if not self.breed_var.get() or not self.year_var.get():
            messagebox.showwarning("Ошибка", "Укажите породу и год рождения перед сканированием.")
            return

        for _ in range(5):
            tag_id = f"RFID-{random.randint(100000, 999999)}"
            tag_data = {
                "rfid": tag_id,
                "breed": self.breed_var.get(),
                "year": self.year_var.get(),
                "sex": self.sex_var.get(),
                "group": self.group_var.get(),
            }
            self.save_to_db(tag_data)
            self.scanned_tags.append(tag_data)

        self.count_label.config(text=f"Зарегистрировано: {len(self.scanned_tags)}")
        messagebox.showinfo("Готово", "Сканирование завершено. Метки сохранены в базе.")

    # === ОТКРЫТИЕ НОВОГО ОКНА С МЕТКАМИ ===
    def show_scanned_window(self):
        if not self.scanned_tags:
            messagebox.showinfo("Пусто", "Пока нет считанных RFID меток.")
            return

        win = tk.Toplevel(self)
        win.title("Считанные RFID-метки")
        win.geometry("800x500")
        win.configure(bg="#f5f5f5")

        tk.Label(
            win, text="📡 Считанные RFID-метки",
            font=("Arial Rounded MT Bold", 26),
            bg="#4CAF50", fg="white"
        ).pack(fill="x")

        table = ttk.Treeview(win, columns=("rfid", "breed", "year", "sex", "group", "time"), show="headings")
        table.pack(fill="both", expand=True, padx=20, pady=20)

        headings = {
            "rfid": "RFID",
            "breed": "Порода",
            "year": "Год",
            "sex": "Пол",
            "group": "Группа",
            "time": "Время регистрации"
        }

        for col, name in headings.items():
            table.heading(col, text=name)
            table.column(col, anchor="center", width=120)

        for tag in self.scanned_tags:
            table.insert("", "end", values=(
                tag["rfid"], tag["breed"], tag["year"], tag["sex"],
                tag["group"], datetime.datetime.now().strftime("%H:%M:%S")
            ))

        tk.Button(
            win, text="Закрыть",
            font=("Arial Rounded MT Bold", 16),
            bg="#f44336", fg="white",
            relief="flat", padx=20, pady=10,
            command=win.destroy
        ).pack(pady=10)

    def clear_log(self):
        self.scanned_tags.clear()
        self.count_label.config(text="Зарегистрировано: 0")
