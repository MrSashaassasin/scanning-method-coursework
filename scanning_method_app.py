#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Метод сканирования для поиска локального экстремума функции одной переменной.
Правильная реализация согласно теории:
  - Шаг уменьшается при развороте: h = -h / K, где K >= 2 (целое число)
  - Условие остановки: |x_i - x_{i-1}| < epsilon
    (разница между двумя последними точками поиска)
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import csv
import io

# ── Цветовая схема ───────────────────────────────────────────────────────
BG = "#2c3e50"
PANEL_BG = "#34495e"
ACCENT = "#3498db"
GREEN = "#2ecc71"
BLUE = "#3498db"
ORANGE = "#e67e22"
RED = "#e74c3c"
WHITE = "#ecf0f1"
DARK = "#1a252f"


class ScanningApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Метод сканирования — поиск экстремума")
        self.root.geometry("1100x700")
        self.root.configure(bg=BG)

        # ── Состояние ──────────────────────────────────────────────────────
        self.mode = "min"          # 'min' | 'max'
        self.is_running = False
        self.animation_id = None
        self.path_data = []        # [(x, y, h, type), ...]
        self.prev_x = None         # предыдущая точка: для |x_i - x_{i-1}| < ε
        self.func = None           # функция
        self.epsilon = None        # точность (для условия остановки)

        # ── Основная структура окна ────────────────────────────────────────
        main_frame = ttk.Frame(root, style="Main.TFrame")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        control_frame = ttk.Frame(main_frame, style="Panel.TFrame", width=300)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        control_frame.pack_propagate(False)

        plot_frame = ttk.Frame(main_frame, style="Panel.TFrame")
        plot_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # ── Левая панель ───────────────────────────────────────────────────
        self._build_control(control_frame)

        # ── График ─────────────────────────────────────────────────────────
        self.fig = Figure(figsize=(6.5, 5.5), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor(DARK)
        self.ax.grid(True, alpha=0.3)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, plot_frame)
        self.toolbar.update()
        self.toolbar.pack(fill=tk.X)

        # Начальная отрисовка
        self._update_plot_idle()

    # ─────────────────────────────────────────────────────────────────────
    #  ЛЕВАЯ ПАНЕЛЬ УПРАВЛЕНИЯ
    # ─────────────────────────────────────────────────────────────────────
    def _build_control(self, parent):
        style = ttk.Style()
        style.configure("Panel.TFrame", background=PANEL_BG)
        style.configure("Main.TFrame", background=BG)
        style.configure("Title.TLabel", background=BG, foreground=WHITE,
                        font=("Arial", 13, "bold"))
        style.configure("Group.TLabelframe.Label", background=PANEL_BG,
                        foreground=WHITE, font=("Arial", 9, "bold"))
        style.configure("Group.TLabelframe", background=PANEL_BG)
        style.configure("Group.TRadiobutton", background=PANEL_BG,
                        foreground=WHITE, font=("Arial", 9))
        style.configure("Accent.TButton", background=ACCENT, foreground=WHITE,
                        font=("Arial", 10, "bold"))
        style.map("Accent.TButton",
                  background=[("active", "#2980b9"), ("disabled", "#7f8c8d")])
        style.configure("Reset.TButton", background=RED, foreground=WHITE,
                        font=("Arial", 10, "bold"))
        style.map("Reset.TButton",
                  background=[("active", "#c0392b")])

        # --- Заголовок ---
        ttk.Label(parent, text="Метод сканирования", style="Title.TLabel").pack(
            pady=(0, 6), fill=tk.X)

        # --- Целевая функция ---
        func_frame = ttk.LabelFrame(parent, text="Целевая функция")
        func_frame.pack(fill=tk.X, padx=6, pady=(6, 4))

        self.func_var = tk.StringVar(value="cubic_poly")

        for code, text in [
            ("cubic_poly", "Кубический полином\nf(x) = 2x³ − 3x² − 12x"),
            ("w_shape",    "W-образная\nf(x) = x⁴ − 4x² + 2"),
            ("oscillating","Колебательная\nf(x) = x · sin(πx)"),
            ("gaussian",   "Гауссиана\nf(x) = exp(−x²/2)"),
        ]:
            ttk.Radiobutton(func_frame, text=text, variable=self.func_var,
                            value=code, command=self._update_plot_idle,
                            style="Group.TRadiobutton").pack(
                anchor=tk.W, padx=8, pady=2)

        # --- Параметры ---
        param_frame = ttk.LabelFrame(parent, text="Параметры")
        param_frame.pack(fill=tk.X, padx=6, pady=4)

        defaults = {"a": -2.5, "b": 3.0, "h0": 0.6, "eps": 0.001, "K": 2}
        labels = ("Начало (a)", "Конец (b)", "Нач. шаг h₀", "Точность ε",
                  "Коэф. K (≥2)")
        self.entries = []
        for lbl, d in zip(labels, defaults.values()):
            frm = ttk.Frame(param_frame)
            frm.pack(fill=tk.X, pady=1)
            ttk.Label(frm, text=lbl, width=14, anchor="e").pack(
                side=tk.LEFT, padx=(4, 4))
            e = ttk.Entry(frm, width=10)
            e.insert(0, str(d))
            e.pack(side=tk.LEFT, fill=tk.X, expand=True)
            self.entries.append(e)

        # --- Режим ---
        mode_frame = ttk.LabelFrame(parent, text="Режим поиска")
        mode_frame.pack(fill=tk.X, padx=6, pady=4)

        self.mode_var = tk.StringVar(value="min")
        ttk.Radiobutton(mode_frame, text="Найти МИНИМУМ",
                        variable=self.mode_var, value="min",
                        style="Group.TRadiobutton").pack(anchor=tk.W, padx=8)
        ttk.Radiobutton(mode_frame, text="Найти МАКСИМУМ",
                        variable=self.mode_var, value="max",
                        style="Group.TRadiobutton").pack(anchor=tk.W, padx=8)

        # --- Кнопки ---
        btn_frame = ttk.Frame(parent)
        btn_frame.pack(fill=tk.X, padx=6, pady=8)

        def _make_button(text, bg, fg, command):
            b = tk.Button(btn_frame, text=text, bg=bg, fg=fg, font=("Arial", 10, "bold"),
                          activebackground=bg, activeforeground=fg,
                          relief=tk.FLAT, bd=0, padx=10, pady=4,
                          command=command)
            return b

        self.btn_start = _make_button("Старт", ACCENT, WHITE, self._on_start)
        self.btn_start.pack(side=tk.LEFT, padx=(0, 3), fill=tk.X, expand=True)

        _make_button("Экспорт CSV", "#27ae60", WHITE,
                     self._export_csv).pack(
            side=tk.LEFT, padx=3)

        _make_button("Шаг вперёд", ACCENT, WHITE,
                     lambda: not self.is_running and self._step()).pack(
            side=tk.LEFT, padx=3)

        _make_button("Сброс", RED, WHITE,
                     self._on_reset).pack(
            side=tk.LEFT, padx=(3, 0), fill=tk.X, expand=True)

        # --- Статус ---
        self.status_var = tk.StringVar(value="Ожидание...")
        ttk.Label(parent, textvariable=self.status_var,
                  foreground=GREEN, font=("Consolas", 10)).pack(
            pady=(4, 0), anchor=tk.W)

        # --- Журнал ---
        log_frame = ttk.LabelFrame(parent, text="Журнал шагов")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        self.log_text = tk.Text(log_frame, wrap=tk.WORD, font=(
            "Consolas", 9), bg=DARK, fg=WHITE,
            insertbackground=WHITE, state=tk.DISABLED)
        scroll = ttk.Scrollbar(log_frame, orient=tk.VERTICAL,
                               command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    # ─────────────────────────────────────────────────────────────────────
    #  ЧИТАЕМ ПАРАМЕТРЫ ИЗ ПОЛЕЙ
    # ─────────────────────────────────────────────────────────────────────
    def _read_params(self):
        """Возвращает (a, b, h0, epsilon, K) или None при ошибке."""
        try:
            a = float(self.entries[0].get())
            b = float(self.entries[1].get())
            h0 = abs(float(self.entries[2].get()))
            eps = abs(float(self.entries[3].get()))
            K = int(self.entries[4].get())

            if K < 2:
                messagebox.showwarning("Ошибка",
                                       "K должно быть целым и ≥ 2")
                return None
            if eps <= 0:
                messagebox.showwarning("Ошибка", "Точность ε > 0")
                return None
            if h0 <= 0:
                messagebox.showwarning("Ошибка", "Шаг h₀ > 0")
                return None
            if a == b:
                messagebox.showwarning("Ошибка",
                                       "Границы a и b не должны совпадать")
                return None

            a, b = min(a, b), max(a, b)
            return a, b, h0, eps, K

        except ValueError:
            messagebox.showerror("Ошибка",
                                 "Проверьте числовые параметры")
            return None

    # ─────────────────────────────────────────────────────────────────────
    #  ВЫБИРАЕМ ФУНКЦИЮ
    # ─────────────────────────────────────────────────────────────────────
    def _get_func(self):
        """Возвращает (функция, строковое_представление)."""
        f = self.func_var.get()
        if f == "cubic_poly":
            func = lambda x: 2 * x**3 - 3 * x**2 - 12 * x
            name = "2x³ − 3x² − 12x"
        elif f == "w_shape":
            func = lambda x: x**4 - 4 * x**2 + 2
            name = "x⁴ − 4x² + 2"
        elif f == "oscillating":
            func = lambda x: x * np.sin(np.pi * x)
            name = "x · sin(πx)"
        else:
            func = lambda x: np.exp(-x**2 / 2)
            name = "exp(−x²/2)"
        return func, name

    # ─────────────────────────────────────────────────────────────────────
    #  ОБНОВЛЕНИЕ ГРАФИКА (БЕЗ анимации — при загрузке / сбросе)
    # ─────────────────────────────────────────────────────────────────────
    def _update_plot_idle(self):
        """Рисует только функцию и границы — без траектории."""
        params = self._read_params()
        if not params:
            return
        a, b, _, _, _ = params
        func, _ = self._get_func()

        self.ax.clear()
        self.ax.set_facecolor(DARK)
        margin = (b - a) * 0.2
        xs = np.linspace(a - margin, b + margin, 1000)
        self.ax.plot(xs, func(xs), color=ACCENT, linewidth=2.5, alpha=0.8)
        self.ax.axvline(a, color="#7f8c8d", linestyle="--", alpha=0.6)
        self.ax.axvline(b, color="#7f8c8d", linestyle="--", alpha=0.6)
        self.ax.grid(True, alpha=0.3)
        self.ax.set_facecolor(DARK)
        self.canvas.draw()

    # ─────────────────────────────────────────────────────────────────────
    #  ОБНОВЛЕНИЕ ГРАФИКА (С анимацией — с траекторией поиска)
    # ─────────────────────────────────────────────────────────────────────
    def _update_plot(self):
        """Рисует функцию, границы и траекторию поиска."""
        params = self._read_params()
        if not params:
            return
        a, b, _, _, _ = params
        func, _ = self._get_func()

        self.ax.clear()
        self.ax.set_facecolor(DARK)
        margin = (b - a) * 0.2
        xs = np.linspace(a - margin, b + margin, 1000)
        self.ax.plot(xs, func(xs), color=ACCENT, linewidth=2.5, alpha=0.8)
        self.ax.axvline(a, color="#7f8c8d", linestyle="--", alpha=0.6)
        self.ax.axvline(b, color="#7f8c8d", linestyle="--", alpha=0.6)
        self.ax.grid(True, alpha=0.3)
        self.ax.set_facecolor(DARK)

        if self.path_data:
            px = [p[0] for p in self.path_data]
            py = [p[1] for p in self.path_data]
            self.ax.plot(px, py, 'k-', alpha=0.4, linewidth=1.5)

            for x, y, h, ptype in self.path_data:
                if ptype == "start":
                    self.ax.plot(x, y, 'o', color=GREEN, markersize=10,
                                 zorder=5)
                elif ptype == "move":
                    self.ax.plot(x, y, 'o', color=BLUE, markersize=7,
                                 alpha=0.9)
                elif ptype == "probe":
                    self.ax.plot(x, y, '.', color=ORANGE, markersize=10)
                elif ptype == "boundary":
                    self.ax.plot(x, y, 'x', color=RED, markersize=12,
                                 markeredgewidth=3)

            cx, cy, _, _ = self.path_data[-1]
            self.ax.plot(cx, cy, 'o', color=RED, markersize=14,
                         markeredgecolor=WHITE, markeredgewidth=2.5,
                         zorder=10)

        steps = len(self.path_data) - 1
        self.ax.set_title(
            f"Метод сканирования — шаг {steps} | "
            f"x ≈ {self.path_data[-1][0]:.5f}",
            fontsize=13, color=WHITE)
        self.canvas.draw()

    # ─────────────────────────────────────────────────────────────────────
    #  ЖУРНАЛ
    # ─────────────────────────────────────────────────────────────────────
    def _log(self, text):
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, text + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)

    # ─────────────────────────────────────────────────────────────────────
    #  СТАРТ / ПАУЗА
    # ─────────────────────────────────────────────────────────────────────
    def _on_start(self):
        """Первая кнопка — запуск поиска, вторая — пауза."""
        if self.is_running:
            # Пауза
            self.is_running = False
            if self.animation_id:
                self.root.after_cancel(self.animation_id)
                self.animation_id = None
            self.btn_start.config(text="Продолжить")
            self.status_var.set("ПАУЗА")
            return

        params = self._read_params()
        if not params:
            return
        a, b, h0, eps, K = params
        func, _ = self._get_func()

        self.mode = self.mode_var.get()
        self.func = func
        self.epsilon = eps
        self.path_data = []
        self.prev_x = None

        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state=tk.DISABLED)

        opt_label = "МИНИМУМА" if self.mode == "min" else "МАКСИМУМА"
        self._log(f"=== НАЧАЛО ПОИСКА {opt_label} ===")
        self._log(f"  a={a:.4f}  b={b:.4f}  h₀={h0:.4f}  "
                  f"ε={eps:.4f}  K={K}")
        self._log("")

        # Начальная точка — левая граница
        x0 = a
        y0 = func(x0)

        # Знак шага: минимум → вправо (+h₀), максимум → влево (−h₀)
        sign = 1 if self.mode == "min" else -1
        h = sign * h0

        self.current_x = x0
        self.current_y = y0
        self.current_h = h
        self.K = K

        self.path_data.append((x0, y0, h, "start"))
        self.prev_x = x0  # для проверки |x_i - x_{i-1}| < ε

        self.is_running = True
        self.btn_start.config(text="Пауза")
        self.status_var.set("Идёт поиск...")
        self._update_plot()
        self._schedule_next()

    # ─────────────────────────────────────────────────────────────────────
    #  ПЛАНИРОВАНИЕ СЛЕДУЮЩЕГО ШАГА (авто-анимация)
    # ─────────────────────────────────────────────────────────────────────
    def _schedule_next(self):
        if not self.is_running:
            return
        self.animation_id = self.root.after(650, self._step)

    # ─────────────────────────────────────────────────────────────────────
    #  ОДНА ИТЕРАЦИЯ МЕТОДА (ПРАВИЛЬНАЯ ЛОГИКА)
    # ─────────────────────────────────────────────────────────────────────
    def _step(self):
        """
        Одна итерация метода сканирования.

        Алгоритм:
        1. x_next = current_x + current_h
        2. Если x_next outside [a, b]:
           - разворот: h = -h / K
           - НЕ обновлять current_x
        3. Иначе:
           - Вычислить y_next = f(x_next)
           - Если y_next лучше y_current:
             * принять шаг: x = x_next, y = y_next
             * prev_x = старый current_x
           - Иначе (y_next не лучше):
             * Проверить условие остановки:
               |current_x - prev_x| < ε  →  КОНЕЦ
             * Иначе:
               * разворот: h = -h / K
        """
        if not self.is_running:
            return

        params = self._read_params()
        if not params:
            self.is_running = False
            return
        a, b, h0, eps, K = params
        func = self.func

        # --- 1. Вычисляем пробную точку ---
        x_next = self.current_x + self.current_h
        out_of_bounds = x_next < a or x_next > b

        step_num = len(self.path_data)

        # --- 2. Выход за границу ---
        if out_of_bounds:
            self.path_data.append(
                (x_next, 0.0, self.current_h, "boundary"))
            self._log(
                f"  Шаг {step_num}: x→{x_next:+.5f}  "
                f"→ ВЫХОД ЗА ГРАНИЦУ → разворот h=-h/K")
            # Разворот только
            self.current_h = -self.current_h / K
            # current_x НЕ изменяем

        # --- 3. Внутри интервала ---
        else:
            y_next = func(x_next)

            # Проверяем улучшение
            if self.mode == "min":
                is_better = y_next < self.current_y
            else:
                is_better = y_next > self.current_y

            if is_better:
                # УЛУЧШЕНИЕ — принимаем шаг
                self.prev_x = self.current_x   # запоминаем предыдущую
                self.current_x = x_next
                self.current_y = y_next
                self.path_data.append(
                    (x_next, y_next, self.current_h, "move"))
                self._log(
                    f"  Шаг {step_num}: x→{x_next:+.5f}  "
                    f"f(x)={y_next:+.5f}  h={self.current_h:+.5f}  "
                    f"→ УЛУЧШЕНИЕ → шаг принят")

            else:
                # ХУЖЕ — не принимаем шаг
                self.path_data.append(
                    (x_next, y_next, self.current_h, "probe"))

                # --- 3а. Проверяем условие остановки ---
                # |x_i - x_{i-1}| < ε
                if (self.prev_x is not None
                        and abs(self.current_x - self.prev_x) < eps):
                    self._finish_search()
                    return

                # --- 3b. Иначе — разворот ---
                self._log(
                    f"  Шаг {step_num}: x→{x_next:+.5f}  "
                    f"f(x)={y_next:+.5f}  h={self.current_h:+.5f}  "
                    f"→ ХУЖЕ → разворот h=-h/K")
                self.current_h = -self.current_h / K
                # current_x НЕ изменяем

        # --- Обновляем график и планируем следующий шаг ---
        self._update_plot()
        self._schedule_next()

    # ─────────────────────────────────────────────────────────────────────
    #  ЗАВЕРШЕНИЕ ПОИСКА
    # ─────────────────────────────────────────────────────────────────────
    def _finish_search(self):
        self.is_running = False
        self.btn_start.config(text="Старт")
        self.status_var.set("ГОТОВО!")

        x_opt, y_opt = self.current_x, self.current_y
        opt_label = "минимум" if self.mode == "min" else "максимум"

        self._log(f"\n=== ПОИСК {opt_label.upper()} ЗАВЕРШЁН ===")
        self._log(f"  Найдено: x* ≈ {x_opt:.6f}, f(x*) ≈ {y_opt:.6f}")
        self._log(f"  Всего шагов: {len(self.path_data) - 1}")

        self._update_plot()

    # ─────────────────────────────────────────────────────────────────────
    #  СБРОС
    # ─────────────────────────────────────────────────────────────────────
    def _on_reset(self):
        self.is_running = False
        if self.animation_id:
            self.root.after_cancel(self.animation_id)
            self.animation_id = None
        self.path_data = []
        self.prev_x = None
        self.current_x = None
        self.current_y = None
        self.current_h = None
        self.func = None
        self.epsilon = None

        self.log_text.configure(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.configure(state=tk.DISABLED)

        self.status_var.set("Ожидание...")
        self.btn_start.config(text="Старт")
        self._update_plot_idle()

    # ─────────────────────────────────────────────────────────────────────
    #  ЭКСПОРТ РЕЗУЛЬТАТОВ В CSV
    # ─────────────────────────────────────────────────────────────────────
    def _export_csv(self):
        """Экспортирует журнал шагов в CSV-файл."""
        if not self.path_data:
            messagebox.showinfo("Экспорт", "Нет данных для экспорта. Запустите поиск.")
            return

        params = self._read_params()
        if not params:
            return
        a, b, h0, eps, K = params

        opt_label = "минимум" if self.mode == "min" else "максимум"
        title_line = [f"Метод сканирования — поиск {opt_label}"]
        param_line = [
            f"Функция: {self._get_func()[1]}",
            f"Интервал: [{a}, {b}]",
            f"Начальный шаг: {h0}",
            f"Точность ε: {eps}",
            f"Коэффициент K: {K}",
            f"Найдено: x* ≈ {self.current_x:.6f}, f(x*) ≈ {self.current_y:.6f}",
            f"Всего шагов: {len(self.path_data) - 1}",
        ]

        with filedialog.SaveAs(parent=self.root, defaultextension=".csv",
                               filetypes=[("CSV файлы", "*.csv"), ("Все файлы", "*.*")]) as f:
            filepath = f.filename if hasattr(f, 'filename') else None
            if not filepath:
                filepath = f.name if hasattr(f, 'name') else None
            if not filepath:
                return

            with open(filepath, "w", encoding="utf-8-sig", newline="") as csvfile:
                writer = csv.writer(csvfile)
                # Заголовок
                writer.writerow(title_line)
                for line in param_line:
                    writer.writerow([line])
                writer.writerow([])
                # Данные
                writer.writerow(["Шаг", "Точка x", "Значение f(x)", "Шаг h", "Тип"])
                for i, (x, y, h, ptype) in enumerate(self.path_data):
                    writer.writerow([i + 1, f"{x:.6f}", f"{y:.6f if y is not None else 'N/A'}", f"{h:.6f}", ptype])

        messagebox.showinfo("Экспорт завершён", f"Файл сохранён:\n{filepath}")


# ─── ЗАПУСК ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app = ScanningApp(root)
    root.mainloop()
