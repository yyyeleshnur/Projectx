import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import csv
import os
import datetime
import matplotlib.pyplot as plt
from utils import ensure_dirs, load_settings

DATA_DIR = "data"
DB_PATH_DEFAULT = os.path.join(DATA_DIR, "animals.db")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
os.makedirs(LOGS_DIR, exist_ok=True)


class ListScreen(tk.Frame):
    def __init__(self, master, switch, db_path=None):
        ensure_dirs()
        self.settings = load_settings()

        theme = getattr(master, "theme", {"bg": "#f0f2f5", "card": "white", "accent": "#4CAF50"})
        super().__init__(master, bg=theme["bg"])
        self.switch = switch
        self.db_path = db_path or DB_PATH_DEFAULT
        self.deleted_db_path = os.path.join(DATA_DIR, "deleted_animals.db")

        # Header
        header = tk.Frame(self, bg=theme["accent"], height=70)
        header.pack(fill="x", side="top")
        tk.Label(header, text="📋 Список животных", font=("Segoe UI Semibold", 26),
                 bg=theme["accent"], fg="white").pack(side="left", padx=30, pady=10)
        tk.Button(header, text="← Назад", font=("Segoe UI", 14, "bold"), bg="white", fg=theme["accent"],
                  relief="flat", padx=15, pady=5, command=lambda: switch("home")).pack(side="right", padx=20)

        # Info + Search
        top_frame = tk.Frame(self, bg=theme["bg"])
        top_frame.pack(fill="x", padx=40, pady=10)

        self.count_label = tk.Label(top_frame, text="Всего животных: 0",
                                    font=("Segoe UI Semibold", 18), bg=theme["bg"], fg="#333")
        self.count_label.pack(side="left", anchor="w")

        search_frame = tk.Frame(top_frame, bg=theme["bg"])
        search_frame.pack(side="right")

        self.search_field_var = tk.StringVar(value="rfid")
        tk.OptionMenu(search_frame, self.search_field_var, "rfid", "group_name", "breed").pack(side="left", padx=(0, 8))
        self.search_var = tk.StringVar()
        tk.Entry(search_frame, textvariable=self.search_var, width=30, font=("Segoe UI", 12)).pack(side="left", padx=(0, 8))
        tk.Button(search_frame, text="🔎 Поиск", command=self.apply_filter).pack(side="left")
        tk.Button(search_frame, text="Сброс", command=self.reset_filter).pack(side="left", padx=(8, 0))

        # Table with scroll
        list_frame = tk.Frame(self, bg=theme["card"], bd=2, relief="ridge")
        list_frame.pack(padx=40, pady=10, fill="both", expand=True)

        self.columns = ("id", "rfid", "group_name", "year", "sex", "breed", "created_at", "deleted_at", "photo")
        self.tree = ttk.Treeview(list_frame, columns=self.columns, show="headings")

        scrollbar_y = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        scrollbar_y.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        headings = ["ID", "RFID", "Группа", "Год", "Пол", "Порода", "Дата регистрации", "Дата удаления", "Фото"]
        for col, heading, w in zip(self.columns, headings, [70, 160, 160, 90, 90, 160, 160, 160, 120]):
            self.tree.heading(col, text=heading, command=lambda _c=col: self.sort_by_column(_c, False))
            self.tree.column(col, width=w, anchor="center")

        style = ttk.Style()
        style.configure("Treeview.Heading", font=("Segoe UI", 12, "bold"))
        style.configure("Treeview", font=("Segoe UI", 11), rowheight=28)
        self.tree.pack(pady=10, fill="both", expand=True)

        self.tree.bind("<Double-1>", self.on_double_click)

        # Footer buttons
        footer = tk.Frame(self, bg=theme["bg"])
        footer.pack(pady=12)

        def mkbtn(text, color, cmd):
            return tk.Button(footer, text=text, font=("Segoe UI Semibold", 14), bg=color, fg="white",
                             relief="flat", width=16, height=2, command=cmd)

        mkbtn("🔄 Обновить", theme["accent"], self.load_data).pack(side="left", padx=8)
        mkbtn("📊 Аналитика", "#2196F3", self.open_group_stats).pack(side="left", padx=8)
        mkbtn("📥 Импорт", "#455A64", self.import_data).pack(side="left", padx=8)
        mkbtn("📤 Экспорт", "#607D8B", self.export_data).pack(side="left", padx=8)
        mkbtn("🗑 Удалить", "#E74C3C", self.delete_record).pack(side="left", padx=8)
        mkbtn("📦 Списанные", "#795548", self.open_deleted_animals).pack(side="left", padx=8)

        self.init_db()
        self.init_deleted_db()
        self.filter_clause = None
        self.load_data()

    # --- Инициализация БД ---
    def init_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS animals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rfid TEXT UNIQUE,
                group_name TEXT,
                year INTEGER,
                sex TEXT,
                breed TEXT,
                created_at TEXT,
                deleted_at TEXT,
                photo TEXT
            )
        """)
        conn.commit()
        conn.close()

    def init_deleted_db(self):
        conn = sqlite3.connect(self.deleted_db_path)
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS deleted_animals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rfid TEXT,
                group_name TEXT,
                year INTEGER,
                sex TEXT,
                breed TEXT,
                created_at TEXT,
                deleted_at TEXT,
                photo TEXT
            )
        """)
        conn.commit()
        conn.close()

    # --- Загрузка данных ---
    def load_data(self):
        self.tree.delete(*self.tree.get_children())
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        query = "SELECT * FROM animals WHERE deleted_at IS NULL"
        if self.filter_clause:
            query += f" AND {self.filter_clause}"
        cur.execute(query)
        rows = cur.fetchall()
        conn.close()
        for row in rows:
            self.tree.insert("", "end", values=row)
        self.count_label.config(text=f"Всего животных: {len(rows)}")

    # --- Фильтр ---
    def apply_filter(self):
        field = self.search_field_var.get()
        value = self.search_var.get().strip()
        self.filter_clause = f"{field} LIKE '%{value}%'" if value else None
        self.load_data()

    def reset_filter(self):
        self.search_var.set("")
        self.filter_clause = None
        self.load_data()

    # --- Удаление ---
    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Выбор", "Выберите запись для удаления.")
            return
        rfid = self.tree.item(selected[0])["values"][1]
        self._perform_delete(rfid)

    def _perform_delete(self, rfid):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT * FROM animals WHERE rfid=?", (rfid,))
        row = cur.fetchone()
        if not row:
            messagebox.showwarning("Не найдено", "Запись не найдена.")
            conn.close()
            return

        now = datetime.date.today().isoformat()
        cur.execute("UPDATE animals SET deleted_at=? WHERE rfid=?", (now, rfid))
        conn.commit()
        conn.close()

        dconn = sqlite3.connect(self.deleted_db_path)
        dcur = dconn.cursor()
        dcur.execute("""
            INSERT INTO deleted_animals (rfid, group_name, year, sex, breed, created_at, deleted_at, photo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, row[1:])
        dconn.commit()
        dconn.close()

        log_path = os.path.join(LOGS_DIR, f"{datetime.date.today()}.log")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.datetime.now()}] Удалено животное RFID={rfid}\n")

        messagebox.showinfo("Удалено", f"Животное RFID={rfid} перенесено в архив.")
        self.load_data()

    # --- Двойной клик: редактирование ---
    def on_double_click(self, event):
        item = self.tree.selection()
        if not item:
            return
        values = self.tree.item(item, "values")
        EditAnimalDialog(self, values, self.db_path, self.load_data)

    def sort_by_column(self, col, reverse):
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        data.sort(reverse=reverse)
        for index, (_, k) in enumerate(data):
            self.tree.move(k, "", index)
        self.tree.heading(col, command=lambda: self.sort_by_column(col, not reverse))

    # --- Импорт / экспорт ---
    def import_data(self):
        messagebox.showinfo("Импорт", "Импорт реализуется позже.")

    def export_data(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT * FROM animals WHERE deleted_at IS NULL")
        rows = cur.fetchall()
        conn.close()
        path = os.path.join(LOGS_DIR, f"export_{datetime.date.today()}.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(self.columns)
            writer.writerows(rows)
        messagebox.showinfo("Экспорт", f"Данные экспортированы:\n{path}")

    # --- Аналитика ---
    def open_group_stats(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT created_at FROM animals")
        added = cur.fetchall()
        conn.close()

        dconn = sqlite3.connect(self.deleted_db_path)
        dcur = dconn.cursor()
        dcur.execute("SELECT deleted_at FROM deleted_animals")
        deleted = dcur.fetchall()
        dconn.close()

        def count_by_year(rows):
            years = {}
            for (d,) in rows:
                if not d:
                    continue
                year = str(d)[:4]
                years[year] = years.get(year, 0) + 1
            return years

        added_y = count_by_year(added)
        deleted_y = count_by_year(deleted)

        all_years = sorted(set(added_y.keys()) | set(deleted_y.keys()))
        add_vals = [added_y.get(y, 0) for y in all_years]
        del_vals = [deleted_y.get(y, 0) for y in all_years]

        plt.figure(figsize=(7, 4))
        plt.bar(all_years, add_vals, label="Добавлено", alpha=0.7)
        plt.bar(all_years, del_vals, label="Удалено", alpha=0.7)
        plt.xlabel("Год")
        plt.ylabel("Количество")
        plt.title("📉 Добавления и удаления по годам")
        plt.legend()
        plt.tight_layout()
        plt.show()

    def open_deleted_animals(self):
        DeletedAnimalsScreen(self, self.deleted_db_path)


# --- Диалог редактирования ---
class EditAnimalDialog(tk.Toplevel):
    def __init__(self, parent, values, db_path, reload_callback):
        super().__init__(parent)
        self.title("✏️ Редактирование животного")
        self.db_path = db_path
        self.reload_callback = reload_callback
        self.geometry("400x400")

        labels = ["RFID", "Группа", "Год", "Пол", "Порода"]
        self.entries = []
        for i, label in enumerate(labels, start=1):
            tk.Label(self, text=label, font=("Segoe UI", 12)).pack(pady=4)
            val = values[i] if i < len(values) else ""
            e = tk.Entry(self, font=("Segoe UI", 12))
            e.insert(0, val)
            e.pack(pady=2)
            self.entries.append(e)

        tk.Button(self, text="💾 Сохранить", bg="#4CAF50", fg="white", font=("Segoe UI", 13, "bold"),
                  command=self.save_changes).pack(pady=10)
        tk.Button(self, text="Отмена", bg="#f44336", fg="white", font=("Segoe UI", 13),
                  command=self.destroy).pack(pady=5)

    def save_changes(self):
        rfid, group_name, year, sex, breed = [e.get().strip() for e in self.entries]
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("""
            UPDATE animals SET group_name=?, year=?, sex=?, breed=? WHERE rfid=?
        """, (group_name, year, sex, breed, rfid))
        conn.commit()
        conn.close()
        self.reload_callback()
        self.destroy()
        messagebox.showinfo("Сохранено", "Данные обновлены!")


# --- Просмотр удалённых ---
class DeletedAnimalsScreen(tk.Toplevel):
    def __init__(self, parent, db_path):
        super().__init__(parent)
        self.title("📦 Списанные животные")
        self.geometry("900x600")
        self.db_path = db_path
        self.config(bg="#fafafa")

        tk.Label(self, text="📦 Списанные животные", font=("Segoe UI Semibold", 22), bg="#fafafa").pack(pady=12)

        search_frame = tk.Frame(self, bg="#fafafa")
        search_frame.pack(pady=6)
        self.search_var = tk.StringVar()
        tk.Entry(search_frame, textvariable=self.search_var, width=40).pack(side="left", padx=4)
        tk.Button(search_frame, text="Поиск", command=self.apply_filter).pack(side="left")
        tk.Button(search_frame, text="Сброс", command=self.reset_filter).pack(side="left", padx=4)

        frame = tk.Frame(self, bg="white", bd=2, relief="ridge")
        frame.pack(padx=20, pady=10, fill="both", expand=True)

        self.columns = ("rfid", "group_name", "year", "sex", "breed", "created_at", "deleted_at")
        self.tree = ttk.Treeview(frame, columns=self.columns, show="headings")

        scrollbar_y = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        scrollbar_y.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar_y.set)

        for col, heading in zip(self.columns,
                                ["RFID", "Группа", "Год", "Пол", "Порода", "Добавлено", "Списано"]):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=130, anchor="center")
        self.tree.pack(fill="both", expand=True)

        tk.Button(self, text="Закрыть", command=self.destroy, bg="#f44336", fg="white",
                  font=("Segoe UI", 14, "bold")).pack(pady=12)

        self.load_data()

    def load_data(self):
        conn = sqlite3.connect(self.db_path)
        cur = conn.cursor()
        cur.execute("SELECT rfid, group_name, year, sex, breed, created_at, deleted_at FROM deleted_animals")
        rows = cur.fetchall()
        conn.close()
        self.all_rows = rows
        self.refresh_table(rows)

    def apply_filter(self):
        term = self.search_var.get().lower().strip()
        if not term:
            self.refresh_table(self.all_rows)
            return
        filtered = [r for r in self.all_rows if term in str(r).lower()]
        self.refresh_table(filtered)

    def reset_filter(self):
        self.search_var.set("")
        self.refresh_table(self.all_rows)

    def refresh_table(self, rows):
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", tk.END, values=r)
