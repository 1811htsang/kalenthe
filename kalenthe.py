import csv
import datetime as dt
import os
import tkinter as tk
import uuid
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

APP_DIR = os.path.dirname(os.path.abspath(__file__))
EVENTS_FILE = os.path.join(APP_DIR, "events.csv")
EVENT_FIELDS = ["id", "title", "date", "start", "end", "category", "gantt", "note"]
ARROW = "→"
UNLINKED = "(không)"

# name: (color, text color)
CATEGORIES = {
    "Personal & Life": ("#8E8E96", "#FFFFFF"),
    "Exams & Deadlines": ("#C62828", "#FFFFFF"),
    "Major Courses & Office Hours": ("#D4A017", "#1F2937"),
    "Practice & Revision": ("#D46A5A", "#FFFFFF"),
    "Project Engagement": ("#3B4BA8", "#FFFFFF"),
    "Self-Study & Research": ("#2E8B57", "#FFFFFF"),
    "Tasks": ("#4F7CF0", "#FFFFFF"),
}
DEFAULT_CATEGORY = "Tasks"
URGENCY_COLORS = {
    "critical": "#D9383A",
    "high": "#E67E22",
    "medium": "#3498DB",
    "low": "#2ECC71",
}
UNKNOWN_URGENCY = "#7A7A84"

THEMES = {
    "dark": {
        "bg": "#0F172A",
        "canvas": "#0B1220",
        "surface": "#1E293B",
        "input": "#0F172A",
        "border": "#334155",
        "btn_active": "#475569",
        "grid": "#1E293B",
        "grid_strong": "#334155",
        "grid_half": "#172236",
        "weekend": "#111B2E",
        "text": "#F1F5F9",
        "muted": "#94A3B8",
        "today": "#F59E0B",
        "now": "#F87171",
        "button_label": "☀ Light",
    },
    "light": {
        "bg": "#F1F5F9",
        "canvas": "#FFFFFF",
        "surface": "#E2E8F0",
        "input": "#FFFFFF",
        "border": "#CBD5E1",
        "btn_active": "#CBD5E1",
        "grid": "#E2E8F0",
        "grid_strong": "#CBD5E1",
        "grid_half": "#F1F5F9",
        "weekend": "#F8FAFC",
        "text": "#0F172A",
        "muted": "#64748B",
        "today": "#D97706",
        "now": "#DC2626",
        "button_label": "🌙 Dark",
    },
}

FONT = ("Segoe UI", 9)
FONT_B = ("Segoe UI", 9, "bold")

WEEKDAYS = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
BASE_HOUR_H = 56
BASE_DAY_W = 150
HEADER_H = 44
BAND_PAD = 6
LANE_H = 24
LINE_H = 15
NAME_W = 300
TIME_W = 56
SIDE_W = NAME_W + TIME_W
WEEKS = 104
ZOOM_MIN = 50
ZOOM_MAX = 200
ZOOM_STEP = 10


def parse_hm(text):
    h, m = text.strip().split(":")
    h, m = int(h), int(m)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError
    return h * 60 + m


def fmt_min(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def urgency_color(urgency):
    return URGENCY_COLORS.get((urgency or "").strip().lower(), UNKNOWN_URGENCY)


def load_tasks(path):
    tasks = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            urgency = (row.get("Urgency") or "").strip()
            if urgency.lower() == "deprecated":
                continue
            raw = (row.get("Date") or "").strip()
            if not raw:
                continue
            parts = [p.strip() for p in raw.split(ARROW)]
            try:
                start = dt.date.fromisoformat(parts[0])
                end = dt.date.fromisoformat(parts[-1])
            except ValueError:
                continue
            tasks.append({
                "name": (row.get("Name") or "").strip(),
                "start": start,
                "end": max(start, end),
                "urgency": urgency,
            })
    tasks.sort(key=lambda t: (t["start"], t["end"]))
    return tasks


def read_events(path):
    events, skipped = [], 0
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            try:
                title = (row.get("title") or "").strip()
                if not title:
                    raise ValueError
                start = parse_hm(row["start"])
                end = parse_hm(row["end"])
                if end <= start:
                    raise ValueError
                category = (row.get("category") or "").strip()
                events.append({
                    "id": (row.get("id") or "").strip() or uuid.uuid4().hex,
                    "title": title,
                    "date": dt.date.fromisoformat((row.get("date") or "").strip()).isoformat(),
                    "start": start,
                    "end": end,
                    "category": category if category in CATEGORIES else DEFAULT_CATEGORY,
                    "gantt": (row.get("gantt") or "").strip(),
                    "note": (row.get("note") or "").strip(),
                })
            except (KeyError, ValueError, AttributeError):
                skipped += 1
    return events, skipped


def write_events(path, events):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=EVENT_FIELDS)
        writer.writeheader()
        for e in events:
            writer.writerow({
                "id": e["id"],
                "title": e["title"],
                "date": e["date"],
                "start": fmt_min(e["start"]),
                "end": fmt_min(e["end"]),
                "category": e["category"],
                "gantt": e["gantt"],
                "note": e["note"],
            })


def load_events():
    if not os.path.exists(EVENTS_FILE):
        return []
    events, _ = read_events(EVENTS_FILE)
    return events


def save_events(events):
    write_events(EVENTS_FILE, events)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("kalenthe - Calendar & Gantt")
        self.geometry("1600x900")
        self.minsize(900, 560)

        self.mode = "dark"
        self.T = THEMES[self.mode]
        self._style()

        self.events = load_events()
        self.tasks = []
        self.task_lines = []
        self.lane_tops = []
        self.lane_heights = []
        self.zoom_pct = 100
        self.day_w = BASE_DAY_W
        self.hour_h = BASE_HOUR_H
        self.visible = {}
        self.selected_id = None
        self.today = dt.date.today()
        self.week0 = self.today - dt.timedelta(days=self.today.weekday() + 7 * (WEEKS // 2))
        self.days = [self.week0 + dt.timedelta(days=i) for i in range(WEEKS * 7)]
        self.press = None
        self._sr = None

        self._build_toolbar()
        self.legend = tk.Frame(self)
        self.legend.pack(fill=tk.X, padx=12, pady=(0, 6))
        self._fill_legend()
        self._build_canvas()
        self._build_detail()
        self._apply_scale()
        self._apply_theme()
        self.after(100, self.go_today)

    def _style(self):
        t = self.T
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=t["bg"], foreground=t["text"])
        style.configure("TFrame", background=t["bg"])
        style.configure("TLabel", background=t["bg"], foreground=t["text"])
        style.configure("TButton", background=t["surface"], foreground=t["text"],
                        bordercolor=t["border"], padding=(8, 4))
        style.map("TButton", background=[("active", t["btn_active"]), ("pressed", t["btn_active"])])
        style.configure("TEntry", fieldbackground=t["input"], foreground=t["text"],
                        insertcolor=t["text"], bordercolor=t["border"])
        style.configure("TCombobox", fieldbackground=t["input"], background=t["surface"],
                        foreground=t["text"], arrowcolor=t["text"], bordercolor=t["border"])
        style.map("TCombobox", fieldbackground=[("readonly", t["input"])],
                  foreground=[("readonly", t["text"])])
        style.configure("TScrollbar", background=t["surface"], troughcolor=t["bg"],
                        bordercolor=t["border"], arrowcolor=t["text"])
        self.option_add("*TCombobox*Listbox.background", t["input"])
        self.option_add("*TCombobox*Listbox.foreground", t["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", t["btn_active"])

    def _apply_theme(self):
        t = self.T
        self._style()
        self.configure(bg=t["bg"])
        self.legend.configure(bg=t["bg"])
        for name in self.visible:
            cb = self._legend_checks[name]
            cb.configure(bg=t["bg"], activebackground=t["bg"], selectcolor=t["surface"])
        self.canvas.configure(bg=t["canvas"])
        self.side.configure(bg=t["canvas"])
        self.theme_btn.configure(text=t["button_label"])
        self.d_note.configure(bg=t["input"], fg=t["text"], insertbackground=t["text"],
                              highlightbackground=t["border"], highlightcolor=t["border"])
        self._msg(self.d_msg.cget("text"), error=self._msg_is_error)
        self.redraw()

    def toggle_theme(self):
        self.mode = "light" if self.mode == "dark" else "dark"
        self.T = THEMES[self.mode]
        self._apply_theme()

    def _build_toolbar(self):
        bar = ttk.Frame(self, padding=(10, 8, 10, 6))
        bar.pack(fill=tk.X)
        ttk.Button(bar, text="◀", width=3, command=lambda: self.shift_weeks(-1)).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="Hôm nay", command=self.go_today).pack(side=tk.LEFT, padx=2)
        ttk.Button(bar, text="▶", width=3, command=lambda: self.shift_weeks(1)).pack(side=tk.LEFT, padx=2)

        ttk.Label(bar, text="Từ").pack(side=tk.LEFT, padx=(18, 4))
        self.h_start = ttk.Combobox(bar, width=7, state="readonly",
                                    values=[f"{h:02d}:00" for h in range(24)])
        self.h_start.set("07:00")
        self.h_start.bind("<<ComboboxSelected>>", lambda _e: self.redraw())
        self.h_start.pack(side=tk.LEFT)
        ttk.Label(bar, text="đến").pack(side=tk.LEFT, padx=(8, 4))
        self.h_end = ttk.Combobox(bar, width=7, state="readonly",
                                  values=[f"{h:02d}:00" for h in range(1, 25)])
        self.h_end.set("23:00")
        self.h_end.bind("<<ComboboxSelected>>", lambda _e: self.redraw())
        self.h_end.pack(side=tk.LEFT)

        ttk.Button(bar, text="Zoom -", command=lambda: self.zoom(-ZOOM_STEP)).pack(side=tk.LEFT, padx=(18, 2))
        self.zoom_label = ttk.Label(bar, width=5, anchor="center")
        self.zoom_label.pack(side=tk.LEFT)
        ttk.Button(bar, text="Zoom +", command=lambda: self.zoom(ZOOM_STEP)).pack(side=tk.LEFT, padx=2)

        self.theme_btn = ttk.Button(bar, text="", command=self.toggle_theme)
        self.theme_btn.pack(side=tk.RIGHT, padx=2)
        ttk.Button(bar, text="Gantt CSV", command=self.choose_csv).pack(side=tk.RIGHT, padx=2)
        ttk.Button(bar, text="Export", command=self.export_events).pack(side=tk.RIGHT, padx=2)
        ttk.Button(bar, text="Import", command=self.import_events).pack(side=tk.RIGHT, padx=2)
        ttk.Button(bar, text="+ Event", command=self.new_event).pack(side=tk.RIGHT, padx=(2, 8))

    def _fill_legend(self):
        for w in self.legend.winfo_children():
            w.destroy()
        self._legend_checks = {}
        for name, (color, _text) in CATEGORIES.items():
            var = self.visible.setdefault(name, tk.BooleanVar(value=True))
            cb = tk.Checkbutton(
                self.legend, text=name, variable=var, command=self.redraw,
                bg=self.T["bg"], fg=color, activebackground=self.T["bg"], activeforeground=color,
                selectcolor=self.T["surface"], highlightthickness=0, bd=0, font=FONT,
            )
            cb.pack(side=tk.LEFT, padx=(0, 10))
            self._legend_checks[name] = cb

    def _build_canvas(self):
        wrap = ttk.Frame(self)
        wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        wrap.rowconfigure(0, weight=1)
        wrap.columnconfigure(1, weight=1)

        self.side = tk.Canvas(wrap, width=SIDE_W, bg=self.T["canvas"], highlightthickness=0)
        self.side.grid(row=0, column=0, sticky="ns")
        self.side.bind("<Configure>", lambda _e: self.redraw())
        self.side.bind("<MouseWheel>", self._on_wheel)

        self.canvas = tk.Canvas(wrap, bg=self.T["canvas"], highlightthickness=0)
        self.canvas.grid(row=0, column=1, sticky="nsew")
        self.ybar = ttk.Scrollbar(wrap, orient=tk.VERTICAL, command=self.canvas.yview)
        self.ybar.grid(row=0, column=2, sticky="ns")
        self.xbar = ttk.Scrollbar(wrap, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.xbar.grid(row=1, column=1, sticky="ew")

        c = self.canvas
        c.configure(xscrollcommand=self._on_xscroll, yscrollcommand=self._on_yscroll)
        c.bind("<Configure>", lambda _e: self.redraw())
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_motion)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<MouseWheel>", self._on_wheel)
        c.bind("<Shift-MouseWheel>", self._on_shift_wheel)
        c.bind("<Control-MouseWheel>", lambda e: self.zoom(ZOOM_STEP if e.delta > 0 else -ZOOM_STEP))

    def _build_detail(self):
        f = ttk.Frame(self.side, padding=(6, 4))
        f.columnconfigure(1, weight=1)
        self.detail = f
        self.d_title = tk.StringVar()
        self.d_date = tk.StringVar()
        self.d_start = tk.StringVar()
        self.d_end = tk.StringVar()
        self.d_cat = tk.StringVar(value=DEFAULT_CATEGORY)
        self.d_gantt = tk.StringVar(value=UNLINKED)

        self.d_status = ttk.Label(f, text="", font=FONT_B)
        self.d_status.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        title_entry = ttk.Entry(f, textvariable=self.d_title)
        title_entry.bind("<Return>", lambda _e: self._save_detail())
        self.gantt_box = ttk.Combobox(f, textvariable=self.d_gantt, values=[UNLINKED], state="readonly")
        rows = [
            ("Tiêu đề", title_entry),
            ("Ngày", ttk.Entry(f, textvariable=self.d_date)),
            ("Bắt đầu", ttk.Entry(f, textvariable=self.d_start)),
            ("Kết thúc", ttk.Entry(f, textvariable=self.d_end)),
            ("Loại", ttk.Combobox(f, textvariable=self.d_cat, values=list(CATEGORIES), state="readonly")),
            ("Gantt", self.gantt_box),
        ]
        r = 1
        for label, widget in rows:
            ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", padx=(0, 6), pady=2)
            widget.grid(row=r, column=1, sticky="ew", pady=2)
            r += 1

        ttk.Label(f, text="Ghi chú / Google Task").grid(row=r, column=0, columnspan=2, sticky="w", pady=(6, 2))
        r += 1
        self.d_note = tk.Text(f, height=4, wrap=tk.WORD, font=FONT, relief=tk.FLAT, highlightthickness=1)
        self.d_note.grid(row=r, column=0, columnspan=2, sticky="ew")
        r += 1

        btns = ttk.Frame(f)
        btns.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(btns, text="Lưu", command=self._save_detail).pack(side=tk.LEFT)
        ttk.Button(btns, text="Xóa", command=self._delete_detail).pack(side=tk.LEFT, padx=4)
        ttk.Button(btns, text="Mới", command=self.new_event).pack(side=tk.LEFT)
        r += 1

        btns2 = ttk.Frame(f)
        btns2.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        ttk.Button(btns2, text="Từ Gantt", command=self._from_gantt).pack(side=tk.LEFT)
        ttk.Button(btns2, text="Copy Google Task", command=self._copy_google_task).pack(side=tk.LEFT, padx=4)
        r += 1

        self.d_msg = ttk.Label(f, text="", wraplength=NAME_W - 30)
        self.d_msg.grid(row=r, column=0, columnspan=2, sticky="w", pady=(4, 0))
        self._msg_is_error = False
        self._fill_detail(None)

    def _msg(self, text, error=False):
        self._msg_is_error = error
        self.d_msg.configure(text=text, foreground=self.T["now"] if error else self.T["muted"])

    def _fill_detail(self, ev, day=None, minute=None):
        self.selected_id = ev["id"] if ev else None
        if ev:
            title, date, start, end = ev["title"], ev["date"], ev["start"], ev["end"]
            cat, gantt, note = ev["category"], ev["gantt"] or UNLINKED, ev["note"]
        else:
            title, date = "", day or self.today.isoformat()
            start = minute if minute is not None else 9 * 60
            end = min(start + 60, 23 * 60 + 59)
            cat, gantt, note = DEFAULT_CATEGORY, UNLINKED, ""
        self.d_title.set(title)
        self.d_date.set(date)
        self.d_start.set(fmt_min(start))
        self.d_end.set(fmt_min(end))
        self.d_cat.set(cat)
        self.d_gantt.set(gantt)
        self.d_note.delete("1.0", tk.END)
        self.d_note.insert("1.0", note)
        self.d_status.configure(text="Sửa event" if ev else "Event mới")
        self._msg("")
        self.redraw()

    def _read_detail(self):
        title = self.d_title.get().strip()
        try:
            day = dt.date.fromisoformat(self.d_date.get().strip()).isoformat()
            start = parse_hm(self.d_start.get())
            end = parse_hm(self.d_end.get())
        except ValueError:
            raise ValueError("Ngày hoặc giờ không hợp lệ")
        if not title:
            raise ValueError("Nhập tiêu đề")
        if end <= start:
            raise ValueError("Giờ kết thúc phải sau giờ bắt đầu")
        gantt = self.d_gantt.get()
        return {
            "id": self.selected_id,
            "title": title,
            "date": day,
            "start": start,
            "end": end,
            "category": self.d_cat.get(),
            "gantt": "" if gantt == UNLINKED else gantt,
            "note": self.d_note.get("1.0", tk.END).strip(),
        }

    def _save_detail(self):
        try:
            data = self._read_detail()
        except ValueError as ex:
            self._msg(str(ex), error=True)
            return
        if data["id"] is None:
            data["id"] = uuid.uuid4().hex
            self.events.append(data)
        else:
            self.events = [data if e["id"] == data["id"] else e for e in self.events]
        self.selected_id = data["id"]
        save_events(self.events)
        self._msg("Đã lưu")
        self.redraw()

    def _delete_detail(self):
        if self.selected_id is None:
            return
        if not messagebox.askyesno("Xóa event", "Xóa event này?", parent=self):
            return
        self.events = [e for e in self.events if e["id"] != self.selected_id]
        save_events(self.events)
        self._fill_detail(None)

    def _from_gantt(self):
        name = self.d_gantt.get()
        task = next((t for t in self.tasks if t["name"] == name), None)
        if task is None:
            self._msg("Chọn một Gantt item trước", error=True)
            return
        self.d_title.set(task["name"])
        self.d_date.set(task["start"].isoformat())
        self.d_cat.set(DEFAULT_CATEGORY)
        self._msg("Đã điền từ Gantt, bấm Lưu để tạo event")

    def _copy_google_task(self):
        try:
            data = self._read_detail()
        except ValueError as ex:
            self._msg(str(ex), error=True)
            return
        title = f"{data['category']} - {data['title']}"
        details = "\n".join([
            f"Gantt: {data['gantt'] or UNLINKED}",
            f"Ngày: {data['date']} {fmt_min(data['start'])} - {fmt_min(data['end'])}",
            f"Ghi chú: {data['note']}",
        ])
        self.clipboard_clear()
        self.clipboard_append(f"{title}\n{details}")
        self._msg("Đã copy Google Task")

    def _on_xscroll(self, first, last):
        self.xbar.set(first, last)
        self.redraw()

    def _on_yscroll(self, first, last):
        self.ybar.set(first, last)
        self.redraw()

    def _on_wheel(self, e):
        self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")

    def _on_shift_wheel(self, e):
        self.canvas.xview_scroll(-1 if e.delta > 0 else 1, "units")

    def _apply_scale(self):
        self.day_w = round(BASE_DAY_W * self.zoom_pct / 100)
        self.hour_h = round(BASE_HOUR_H * self.zoom_pct / 100)
        self.canvas.configure(xscrollincrement=self.day_w, yscrollincrement=max(1, self.hour_h // 2))
        self.zoom_label.configure(text=f"{self.zoom_pct}%")

    def zoom(self, delta):
        new = max(ZOOM_MIN, min(ZOOM_MAX, self.zoom_pct + delta))
        if new == self.zoom_pct:
            return
        anchor = self.canvas.canvasx(0) / self.day_w
        self.zoom_pct = new
        self._apply_scale()
        self._set_scrollregion()
        total_w, _ = self.extent()
        self.canvas.xview_moveto(anchor * self.day_w / total_w)
        self.redraw()

    def window(self):
        return int(self.h_start.get()[:2]) * 60, int(self.h_end.get()[:2]) * 60

    def category_visible(self, name):
        var = self.visible.get(name)
        return var.get() if var else True

    def _layout_tasks(self):
        f = tkfont.Font(font=FONT)
        width = NAME_W - 34
        self.task_lines = []
        for task in self.tasks:
            lines, cur = [], ""
            for word in task["name"].split():
                cand = f"{cur} {word}".strip()
                if not cur or f.measure(cand) <= width:
                    cur = cand
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
            self.task_lines.append(lines)
        self.lane_heights = [max(LANE_H, len(lines) * LINE_H + 8) for lines in self.task_lines]
        self.lane_tops = []
        y = 0
        for h in self.lane_heights:
            self.lane_tops.append(y)
            y += h

    def header_h(self):
        if not self.tasks:
            return HEADER_H
        return HEADER_H + BAND_PAD * 2 + sum(self.lane_heights)

    def extent(self):
        h0, h1 = self.window()
        return len(self.days) * self.day_w, self.header_h() + max(0, h1 - h0) / 60 * self.hour_h

    def _set_scrollregion(self):
        w, h = self.extent()
        size = (int(w), int(h))
        if size != self._sr:
            self._sr = size
            self.canvas.configure(scrollregion=(0, 0, size[0], size[1]))

    def redraw(self):
        self._set_scrollregion()
        self.canvas.delete("all")
        self.side.delete("all")
        self.draw_calendar()

    def go_today(self):
        self.redraw()
        mon = (self.today - self.week0).days - self.today.weekday()
        total_w, _ = self.extent()
        self.canvas.xview_moveto(mon * self.day_w / total_w)

    def shift_weeks(self, n):
        total_w, _ = self.extent()
        cur = self.canvas.xview()[0] * total_w
        self.canvas.xview_moveto((cur + n * 7 * self.day_w) / total_w)

    def draw_calendar(self):
        t = self.T
        c = self.canvas
        h0, h1 = self.window()
        if h1 <= h0:
            c.create_text(20, 20, anchor="nw", fill=t["now"], font=FONT_B,
                          text="Giờ kết thúc phải lớn hơn giờ bắt đầu")
            return

        dw, hh_px = self.day_w, self.hour_h
        hh = self.header_h()
        total_w, total_h = self.extent()
        x0, y0 = c.canvasx(0), c.canvasy(0)
        w, hgt = c.winfo_width(), c.winfo_height()
        first = max(0, int(x0 // dw))
        last = min(len(self.days) - 1, int((x0 + w) // dw))
        n_hours = (h1 - h0) // 60
        today = dt.date.today()

        by_date = {}
        for ev in self.events:
            by_date.setdefault(ev["date"], []).append(ev)

        for k in range(n_hours + 1):
            y = hh + k * hh_px
            c.create_line(x0, y, x0 + w, y, fill=t["grid"])
        for k in range(n_hours):
            y = hh + (k + 0.5) * hh_px
            c.create_line(x0, y, x0 + w, y, fill=t["grid_half"], dash=(2, 4))

        for i in range(first, last + 1):
            d = self.days[i]
            x = i * dw
            if d.weekday() >= 5:
                c.create_rectangle(x, 0, x + dw, total_h, fill=t["weekend"], outline="")
            monday = d.weekday() == 0
            c.create_line(x, 0, x, total_h, fill=t["grid_strong"] if monday else t["grid"],
                          width=2 if monday else 1)
            for ev in by_date.get(d.isoformat(), []):
                if not self.category_visible(ev["category"]):
                    continue
                s, e = max(ev["start"], h0), min(ev["end"], h1)
                if e <= s:
                    continue
                color, text_color = CATEGORIES.get(ev["category"], CATEGORIES[DEFAULT_CATEGORY])
                top = hh + (s - h0) / 60 * hh_px
                bottom = hh + (e - h0) / 60 * hh_px - 2
                selected = ev["id"] == self.selected_id
                c.create_rectangle(x + 3, top, x + dw - 3, bottom, fill=color,
                                   outline=t["text"] if selected else "", width=2 if selected else 1)
                c.create_text(x + 8, top + 4, anchor="nw", fill=text_color, font=FONT, width=dw - 14,
                              text=f'{ev["title"]}\n{fmt_min(ev["start"])} – {fmt_min(ev["end"])}')
            if d == today:
                now = dt.datetime.now()
                nm = now.hour * 60 + now.minute
                if h0 <= nm < h1:
                    y = hh + (nm - h0) / 60 * hh_px
                    c.create_line(x, y, x + dw, y, fill=t["now"], width=2)

        c.create_rectangle(x0, y0, x0 + w, y0 + hh, fill=t["canvas"], outline="")
        for i in range(first, last + 1):
            d = self.days[i]
            x = i * dw
            c.create_line(x, y0 + HEADER_H, x, y0 + hh, fill=t["grid_strong"] if d.weekday() == 0 else t["grid"])
            cx = x + dw / 2
            c.create_text(cx, y0 + 12, text=d.strftime("%d/%m"),
                          fill=t["today"] if d == today else t["text"], font=FONT_B)
            c.create_text(cx, y0 + 30, text=WEEKDAYS[d.weekday()], fill=t["muted"], font=FONT)
        c.create_line(x0, y0 + HEADER_H, x0 + w, y0 + HEADER_H, fill=t["grid_strong"])
        c.create_line(x0, y0 + hh, x0 + w, y0 + hh, fill=t["grid_strong"])

        for r, task in enumerate(self.tasks):
            s = (task["start"] - self.week0).days
            e = (task["end"] - self.week0).days
            if e < first or s > last:
                continue
            mid = y0 + HEADER_H + BAND_PAD + self.lane_tops[r] + self.lane_heights[r] / 2
            c.create_rectangle(s * dw + 3, mid - 9, (e + 1) * dw - 3, mid + 9,
                               fill=urgency_color(task["urgency"]), outline="")

        s_ = self.side
        vis_h = s_.winfo_height()
        for k in range(n_hours + 1):
            y = hh + k * hh_px - y0
            if -hh_px < y < vis_h + hh_px:
                s_.create_text(SIDE_W - 6, y, anchor="e", fill=t["muted"], font=FONT,
                               text=f"{h0 // 60 + k:02d}:00")
        s_.create_rectangle(0, 0, SIDE_W, hh, fill=t["canvas"], outline="")
        s_.create_line(0, hh, SIDE_W, hh, fill=t["grid_strong"])
        s_.create_text(10, HEADER_H / 2, anchor="w", fill=t["muted"], font=FONT_B, text="Task")
        s_.create_text(SIDE_W - 6, HEADER_H / 2, anchor="e", fill=t["muted"], font=FONT_B, text="Giờ")

        for r, task in enumerate(self.tasks):
            lines = self.task_lines[r]
            mid = HEADER_H + BAND_PAD + self.lane_tops[r] + self.lane_heights[r] / 2
            first_y = mid - (len(lines) - 1) * LINE_H / 2
            s_.create_rectangle(10, first_y - 4, 18, first_y + 4, fill=urgency_color(task["urgency"]), outline="")
            for k, line in enumerate(lines):
                s_.create_text(24, first_y + k * LINE_H, anchor="w", fill=t["text"], font=FONT, text=line)
        s_.create_line(SIDE_W - 1, 0, SIDE_W - 1, vis_h, fill=t["grid_strong"])

        self.detail.place(x=4, y=hh + 4, width=NAME_W - 8, height=max(120, vis_h - hh - 8))

        if today in self.days[first:last + 1]:
            i = (today - self.week0).days
            x = i * dw + dw / 2
            c.create_line(x, y0 + HEADER_H, x, y0 + hh, fill=t["today"], width=2)

    def _on_press(self, e):
        self.press = [e.x, e.y, False]
        self.canvas.scan_mark(e.x, e.y)

    def _on_motion(self, e):
        if not self.press:
            return
        if abs(e.x - self.press[0]) > 4 or abs(e.y - self.press[1]) > 4:
            self.press[2] = True
        self.canvas.scan_dragto(e.x, e.y, gain=1)

    def _on_release(self, e):
        if not self.press:
            return
        moved = self.press[2]
        self.press = None
        if not moved:
            self.on_click(e)

    def on_click(self, e):
        h0, h1 = self.window()
        x = self.canvas.canvasx(e.x)
        y = self.canvas.canvasy(e.y)
        hh = self.header_h()
        if y < hh:
            return
        idx = int(x // self.day_w)
        if not 0 <= idx < len(self.days):
            return
        mins = h0 + (y - hh) / self.hour_h * 60
        if not h0 <= mins < h1:
            return
        day = self.days[idx].isoformat()
        hit = next((ev for ev in self.events
                    if ev["date"] == day and ev["start"] <= mins < ev["end"]
                    and self.category_visible(ev["category"])), None)
        if hit:
            self._fill_detail(hit)
        else:
            self._fill_detail(None, day, int(mins // 30 * 30))

    def new_event(self):
        h0, _ = self.window()
        self._fill_detail(None, self.today.isoformat(), h0 + 60)

    def choose_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if path:
            self.reload_tasks(path)

    def import_events(self):
        path = filedialog.askopenfilename(title="Import event CSV", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            incoming, skipped = read_events(path)
        except OSError as ex:
            messagebox.showerror("Lỗi", f"Không đọc được file:\n{ex}")
            return
        by_id = {e["id"]: e for e in self.events}
        added = updated = 0
        for e in incoming:
            if e["id"] in by_id:
                updated += 1
            else:
                added += 1
            by_id[e["id"]] = e
        self.events = list(by_id.values())
        save_events(self.events)
        self._fill_detail(None)
        messagebox.showinfo(
            "Import xong",
            f"Thêm mới: {added}\nCập nhật: {updated}\nBỏ qua (dòng lỗi): {skipped}",
        )

    def export_events(self):
        path = filedialog.asksaveasfilename(
            title="Export event CSV", defaultextension=".csv",
            initialfile="events_export.csv", filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return
        try:
            write_events(path, self.events)
        except OSError as ex:
            messagebox.showerror("Lỗi", f"Không ghi được file:\n{ex}")
            return
        messagebox.showinfo("Export xong", f"Đã xuất {len(self.events)} event.")

    def reload_tasks(self, path):
        try:
            self.tasks = load_tasks(path)
        except OSError as ex:
            messagebox.showerror("Lỗi", f"Không đọc được CSV:\n{ex}")
            return
        self._layout_tasks()
        self.gantt_box.configure(values=[UNLINKED] + [t["name"] for t in self.tasks])
        self.redraw()


if __name__ == "__main__":
    App().mainloop()
