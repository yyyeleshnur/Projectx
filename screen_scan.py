# screen_scan.py
import tkinter as tk
from tkinter import ttk, messagebox
import os
import datetime
import random
import csv
import sqlite3

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
DB_PATH = os.path.join(DATA_DIR, "animals.db")

def ensure_dirs():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(LOGS_DIR, exist_ok=True)

class ScanScreen(tk.Frame):
    def __init__(self, master, switch):
        super().__init__(master, bg=master.theme["bg"] if hasattr(master, "theme") else "#fffbea")
        ensure_dirs()

        self.master = master
        self.switch = switch

        # scanning state
        self.is_scanning = False
        self.scan_after_id = None
        self.session_seen = set()   # duplicates in current session
        self.start_time = None

        # stats
        self.stats = {"total": 0, "match": 0, "unknown": 0, "duplicate": 0}

        # UI
        self.create_ui()

        # load reference from DB (just store it as set for fast lookup; refresh on start)
        self.refresh_reference_from_db()

    # ---------------- UI ----------------
    def create_ui(self):
        theme = getattr(self.master, "theme", {"accent": "#4CAF50", "bg": "#fffbea", "card": "#fff"})
        header = tk.Frame(self, bg=theme["accent"], height=84)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        tk.Label(header, text="📡 Сканирование RFID", font=("Segoe UI Semibold", 28),
                 bg=theme["accent"], fg="white").pack(side="left", padx=20)

        self.status_var = tk.StringVar(value="Ожидание")
        self.status_label = tk.Label(header, textvariable=self.status_var, font=("Segoe UI", 14),
                                     bg=theme["accent"], fg="white")
        self.status_label.pack(side="right", padx=20)

        # main area
        body = tk.Frame(self, bg=self["bg"])
        body.pack(fill="both", expand=True, padx=20, pady=12)

        left = tk.Frame(body, bg=self["bg"])
        left.pack(side="left", fill="both", expand=True)

        right = tk.Frame(body, bg=self["bg"], width=320)
        right.pack(side="right", fill="y")

        # Treeview (live reads)
        cols = ("time", "rfid", "status")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", height=18)
        self.tree.heading("time", text="Время")
        self.tree.heading("rfid", text="RFID")
        self.tree.heading("status", text="Статус")
        self.tree.column("time", width=120, anchor="center")
        self.tree.column("rfid", width=260, anchor="center")
        self.tree.column("status", width=160, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=(0,10), pady=6)

        # configure tag colors (ttk Treeview supports tags even if not full style)
        self.tree.tag_configure("match", background="#E8F5E9")
        self.tree.tag_configure("unknown", background="#FFEBEE")
        self.tree.tag_configure("duplicate", background="#FFF3E0")

        # Controls
        ctrl = tk.LabelFrame(right, text="Управление", bg=self["bg"])
        ctrl.pack(fill="x", pady=6, padx=6)

        # Big prominent start/stop buttons
        self.btn_start = tk.Button(ctrl, text="🚀 СТАРТ", bg="#1E9B3B", fg="white",
                                   font=("Segoe UI", 14, "bold"), width=16, height=2,
                                   relief="flat", command=self.start_scan)
        self.btn_start.pack(pady=8)

        self.btn_stop = tk.Button(ctrl, text="⏹ СТОП", bg="#D32F2F", fg="white",
                                  font=("Segoe UI", 14, "bold"), width=16, height=2,
                                  relief="flat", command=self.stop_scan, state="disabled")
        self.btn_stop.pack(pady=4)

        tk.Button(ctrl, text="🔁 Очистить сессию", command=self.clear_session).pack(pady=6, fill="x", padx=6)
        tk.Button(ctrl, text="📤 Экспорт логов (CSV)", command=self.export_logs).pack(pady=6, fill="x", padx=6)
        tk.Button(ctrl, text="📂 Открыть папку логов", command=self.open_logs_folder).pack(pady=6, fill="x", padx=6)

        # interval slider
        interval_frame = tk.Frame(ctrl, bg=self["bg"])
        interval_frame.pack(pady=8, padx=6, fill="x")
        tk.Label(interval_frame, text="Интервал (мс):", bg=self["bg"]).pack(side="left")
        self.interval_var = tk.IntVar(value=1000)
        tk.Scale(interval_frame, from_=200, to=3000, orient="horizontal", variable=self.interval_var, length=180).pack(side="left", padx=6)

        # stats box
        stats_box = tk.LabelFrame(right, text="Статистика", bg=self["bg"])
        stats_box.pack(fill="x", pady=10, padx=6)

        self.stat_total = tk.Label(stats_box, text="Всего: 0", anchor="w", bg=self["bg"])
        self.stat_total.pack(fill="x", padx=8, pady=2)
        self.stat_match = tk.Label(stats_box, text="Совпало: 0", anchor="w", bg=self["bg"])
        self.stat_match.pack(fill="x", padx=8, pady=2)
        self.stat_unknown = tk.Label(stats_box, text="Неизв.: 0", anchor="w", bg=self["bg"])
        self.stat_unknown.pack(fill="x", padx=8, pady=2)
        self.stat_duplicate = tk.Label(stats_box, text="Дубликаты: 0", anchor="w", bg=self["bg"])
        self.stat_duplicate.pack(fill="x", padx=8, pady=2)

        # runtime
        self.runtime_label = tk.Label(right, text="Время сеанса: 00:00:00", bg=self["bg"])
        self.runtime_label.pack(pady=8)

        # bottom row
        bottom = tk.Frame(self, bg=self["bg"])
        bottom.pack(fill="x", side="bottom", pady=10)
        tk.Button(bottom, text="⬅ Назад", bg="#607D8B", fg="white", font=("Segoe UI", 12, "bold"),
                  command=lambda: self.switch("home")).pack(side="right", padx=20)
        tk.Button(bottom, text="Очистить файл логов", bg="#E65100", fg="white",
                  command=self.clear_log_file).pack(side="left", padx=20)

    # ---------------- DB reference ----------------
    def refresh_reference_from_db(self):
        """Load all RFIDs from local animals.db into a set for fast lookup."""
        tags = set()
        if not os.path.exists(DB_PATH):
            # DB missing — nothing to compare to, but do not fail
            self.reference_tags = tags
            return
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("SELECT rfid FROM animals WHERE rfid IS NOT NULL")
            rows = cur.fetchall()
            for r in rows:
                if r and r[0]:
                    tags.add(r[0])
            conn.close()
        except Exception:
            tags = set()
        self.reference_tags = tags

    # ---------------- scanning ----------------
    def start_scan(self):
        if self.is_scanning:
            return
        # Refresh DB snapshot each new session so changes are taken into account
        self.refresh_reference_from_db()

        self.is_scanning = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.status_var.set("Сканирование активно")
        self.start_time = datetime.datetime.now()
        self._update_runtime()
        # schedule first read
        self._schedule_next()

    def stop_scan(self):
        if not self.is_scanning:
            return
        self.is_scanning = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        self.status_var.set("Остановлено")
        if self.scan_after_id:
            try:
                self.after_cancel(self.scan_after_id)
            except Exception:
                pass
            self.scan_after_id = None

    def _schedule_next(self):
        if not self.is_scanning:
            return
        ms = max(100, self.interval_var.get())
        self.scan_after_id = self.after(ms, self._do_read)

    def _do_read(self):
        """
        Replace this simulation with real reader integration later.
        For now: simulate tag generation and check against DB-set.
        """
        # simulate tag
        tag_id = f"RFID-{random.randint(100000, 999999)}"
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        tag_lower = tag_id.lower()

        # duplicate?
        if tag_lower in self.session_seen:
            status_key = "duplicate"
            self.stats["duplicate"] += 1
        else:
            self.session_seen.add(tag_lower)
            if tag_id in self.reference_tags:
                status_key = "match"
                self.stats["match"] += 1
            else:
                status_key = "unknown"
                self.stats["unknown"] += 1

        self.stats["total"] += 1

        # insert row and append log
        self._insert_row(timestamp, tag_id, status_key)
        self._append_log_file(timestamp, tag_id, status_key)
        self.update_stats_labels()

        # optional sound on unknown
        if status_key == "unknown":
            try:
                self.bell()
            except Exception:
                pass

        # next read
        self._schedule_next()

    # ---------------- tree / logging ----------------
    def _insert_row(self, time_s, rfid, status_key):
        text_status = {"match": "✅ Совпало", "unknown": "❌ Не найдено", "duplicate": "⚠️ Дубликат"}.get(status_key, status_key)
        # insert at top
        self.tree.insert("", 0, values=(time_s, rfid, text_status), tags=(status_key,))
        # keep tree manageable: optional prune if too many rows (e.g., keep last 1000)
        if len(self.tree.get_children()) > 3000:
            # remove last item(s)
            children = self.tree.get_children()
            for iid in children[1000:]:
                self.tree.delete(iid)

    def _append_log_file(self, time_s, rfid, status_key):
        # Write to daily log file (one file per date)
        date_str = datetime.date.today().strftime("%Y%m%d")
        log_path = os.path.join(LOGS_DIR, f"log_{date_str}.txt")
        line = f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {rfid} {status_key}\n"
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass

    # ---------------- filters / stats ----------------
    def apply_filter(self):
        choice = self.filter_var.get()
        for iid in self.tree.get_children():
            tag = self.tree.item(iid, "tags")[0] if self.tree.item(iid, "tags") else ""
            if choice == "all":
                self.tree.reattach(iid, "", 0)
            else:
                if tag == choice:
                    self.tree.reattach(iid, "", 0)
                else:
                    self.tree.detach(iid)

    def reset_filter(self):
        # show all
        for iid in self.tree.get_children(''):
            self.tree.reattach(iid, "", 0)

    def update_stats_labels(self):
        self.stat_total.config(text=f"Всего: {self.stats['total']}")
        self.stat_match.config(text=f"Совпало: {self.stats['match']}")
        self.stat_unknown.config(text=f"Неизв.: {self.stats['unknown']}")
        self.stat_duplicate.config(text=f"Дубликаты: {self.stats['duplicate']}")

    def clear_session(self):
        if messagebox.askyesno("Очистить сессию", "Очистить текущую сессию (включая список в окне)?"):
            self.session_seen.clear()
            self.tree.delete(*self.tree.get_children())
            self.stats = {"total": 0, "match": 0, "unknown": 0, "duplicate": 0}
            self.update_stats_labels()
            self.start_time = datetime.datetime.now()
            self.update_runtime_label(0)

    # ---------------- logs operations ----------------
    def clear_log_file(self):
        # clear today's log (only)
        date_str = datetime.date.today().strftime("%Y%m%d")
        log_path = os.path.join(LOGS_DIR, f"log_{date_str}.txt")
        if not os.path.exists(log_path):
            messagebox.showinfo("Файл логов", "Файл логов на сегодня не найден.")
            return
        if not messagebox.askyesno("Очистить файл логов", f"Удалить файл логов за сегодня?\n{log_path}"):
            return
        try:
            with open(log_path, "w", encoding="utf-8") as f:
                f.write("")  # truncate
            messagebox.showinfo("Готово", "Файл логов очищен.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось очистить файл:\n{e}")

    def export_logs(self):
        # Export today's log to CSV via save dialog
        date_str = datetime.date.today().strftime("%Y%m%d")
        log_path = os.path.join(LOGS_DIR, f"log_{date_str}.txt")
        if not os.path.exists(log_path):
            messagebox.showinfo("Экспорт", "Файла логов за сегодня нет.")
            return
        from tkinter import filedialog
        dest = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not dest:
            return
        try:
            with open(log_path, "r", encoding="utf-8") as src, open(dest, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            messagebox.showinfo("Экспорт", f"Лог успешно экспортирован:\n{dest}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать лог:\n{e}")

    def open_logs_folder(self):
        try:
            if os.name == "nt":
                os.startfile(LOGS_DIR)
            else:
                # unix-like (may not work on all systems)
                os.system(f'xdg-open "{LOGS_DIR}"')
        except Exception:
            messagebox.showerror("Ошибка", "Не удалось открыть папку логов.")

    # ---------------- runtime timer ----------------
    def _update_runtime(self):
        if not self.is_scanning:
            return
        delta = datetime.datetime.now() - self.start_time
        self.update_runtime_label(delta.total_seconds())
        self.after(1000, self._update_runtime)

    def update_runtime_label(self, seconds):
        secs = int(seconds or 0)
        h = secs // 3600
        m = (secs % 3600) // 60
        s = secs % 60
        self.runtime_label.config(text=f"Время сеанса: {h:02d}:{m:02d}:{s:02d}")

    # ---------------- cleanup on close ----------------
    def on_close(self):
        if self.scan_after_id:
            try:
                self.after_cancel(self.scan_after_id)
            except Exception:
                pass
            self.scan_after_id = None
        # stop scanning thread loop
        self.is_scanning = False
