from __future__ import annotations

import threading
import webbrowser
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from tkinter import BOTH, LEFT, RIGHT, VERTICAL, BooleanVar, Canvas, Frame, Label, StringVar, Tk
from tkinter import ttk
from typing import Any

from .pipeline import CATEGORIES, run_daily_update
from .storage import brief_path, list_brief_files, load_brief


THEME = {
    "bg": "#05080a",
    "surface": "#0c1014",
    "surface_2": "#10161c",
    "surface_3": "#151d25",
    "surface_4": "#1a232d",
    "border": "#222c37",
    "border_soft": "#172029",
    "text": "#f5f7fb",
    "muted": "#8d98a6",
    "muted_2": "#65707d",
    "green": "#62f27f",
    "green_soft": "#173522",
    "blue": "#4cb4ff",
    "amber": "#f7c96b",
    "danger": "#ff7272",
    "button_text": "#071008",
    "shadow": "#020405",
}

CATEGORY_COLORS = {
    "AI Models / Artificial Intelligence": "#62f27f",
    "Technology": "#55b8ff",
    "Economics & Policy": "#f7c96b",
    "Personal Finance / Wealth Building": "#c67cff",
}

class DailyNewsDashboard:
    def __init__(self) -> None:
        self.root = Tk()
        self.root.title("Daily News Dashboard")
        self.root.geometry("1620x1020")
        self.root.minsize(1360, 860)
        self.root.configure(bg=THEME["bg"])

        self.brief_files: list[Path] = []
        self.current_brief: dict[str, Any] = {}
        self.active_scroll_target: Canvas | None = None
        self.search_var = StringVar()
        self.date_var = StringVar()
        self.sort_var = StringVar(value="Score: high to low")
        self.status_var = StringVar(value="Ready")
        self.category_vars = {category: BooleanVar(value=True) for category in CATEGORIES}

        self.configure_styles()
        self.build_layout()
        self.bind_mousewheel()
        self.reload_brief_list()

        if brief_path(date.today()).exists():
            self.select_brief(date.today().isoformat())
        elif self.brief_files:
            self.select_brief(self.brief_files[0].stem)
            self.start_update()
        else:
            self.show_empty_state()
            self.start_update()

    def configure_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")

        self.root.option_add("*Font", "{Segoe UI} 10")
        self.root.option_add("*TCombobox*Listbox*Background", THEME["surface_3"])
        self.root.option_add("*TCombobox*Listbox*Foreground", THEME["text"])
        self.root.option_add("*TCombobox*Listbox*selectBackground", THEME["green_soft"])
        self.root.option_add("*TCombobox*Listbox*selectForeground", THEME["text"])

        style.configure(
            "App.TCombobox",
            fieldbackground=THEME["surface_3"],
            background=THEME["surface_3"],
            foreground=THEME["text"],
            bordercolor=THEME["border"],
            lightcolor=THEME["border"],
            darkcolor=THEME["border"],
            arrowcolor=THEME["muted"],
            insertcolor=THEME["green"],
            padding=(10, 5),
        )
        style.map(
            "App.TCombobox",
            fieldbackground=[("readonly", THEME["surface_3"])],
            foreground=[("readonly", THEME["text"])],
            bordercolor=[("focus", THEME["green"]), ("readonly", THEME["border"])],
        )

        style.configure(
            "App.TEntry",
            fieldbackground=THEME["surface_3"],
            foreground=THEME["text"],
            bordercolor=THEME["border"],
            lightcolor=THEME["border"],
            darkcolor=THEME["border"],
            insertcolor=THEME["green"],
            padding=(10, 5),
        )
        style.map("App.TEntry", bordercolor=[("focus", THEME["green"])])

        style.configure(
            "Primary.TButton",
            background=THEME["green"],
            foreground=THEME["button_text"],
            borderwidth=0,
            focusthickness=0,
            padding=(12, 6),
            font=("Segoe UI Semibold", 9),
        )
        style.map("Primary.TButton", background=[("active", "#85ff9c")])

        style.configure(
            "Secondary.TButton",
            background=THEME["surface_3"],
            foreground=THEME["text"],
            borderwidth=1,
            focusthickness=0,
            bordercolor=THEME["border"],
            lightcolor=THEME["border"],
            darkcolor=THEME["border"],
            padding=(12, 6),
            font=("Segoe UI Semibold", 9),
        )
        style.map("Secondary.TButton", background=[("active", THEME["surface_4"])])

        style.configure(
            "Article.TButton",
            background=THEME["green_soft"],
            foreground=THEME["green"],
            borderwidth=0,
            focusthickness=0,
            padding=(14, 8),
            font=("Segoe UI Semibold", 9),
        )
        style.map("Article.TButton", background=[("active", "#1d4630")])

        style.configure(
            "Panel.Vertical.TScrollbar",
            gripcount=0,
            background=THEME["surface_4"],
            troughcolor=THEME["surface"],
            bordercolor=THEME["surface"],
            arrowcolor=THEME["muted"],
            darkcolor=THEME["surface_4"],
            lightcolor=THEME["surface_4"],
        )

        style.configure(
            "Panel.TCheckbutton",
            background=THEME["surface"],
            foreground=THEME["text"],
            focuscolor=THEME["surface"],
            indicatorbackground=THEME["surface_3"],
            indicatorforeground=THEME["green"],
            indicatormargin=8,
            padding=(0, 6),
        )
        style.map(
            "Panel.TCheckbutton",
            background=[("active", THEME["surface"])],
            foreground=[("selected", THEME["text"]), ("active", THEME["text"])],
        )

    def build_layout(self) -> None:
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        self.sidebar = Frame(self.root, bg="#040608", width=310, highlightbackground=THEME["border_soft"], highlightthickness=1)
        self.sidebar.grid(row=0, column=0, sticky="nsw")
        self.sidebar.grid_propagate(False)

        self.main = Frame(self.root, bg=THEME["bg"])
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(3, weight=1)

        self.build_sidebar()
        self.build_main_area()

    def build_sidebar(self) -> None:
        self.sidebar_content = Frame(self.sidebar, bg="#040608")
        self.sidebar_content.pack(fill=BOTH, expand=True)

        brand = Frame(self.sidebar_content, bg="#040608")
        brand.pack(fill="x", padx=22, pady=(24, 22))
        Label(brand, text="Daily Intelligence", bg="#040608", fg=THEME["text"], font=("Bahnschrift SemiBold", 24)).pack(anchor="w")
        Label(brand, text="AI-POWERED DAILY BRIEFS", bg="#040608", fg=THEME["green"], font=("Segoe UI Semibold", 9)).pack(anchor="w", pady=(4, 0))

        dashboard_shell, dashboard_chip = self.make_rounded_panel(
            self.sidebar_content,
            bg="#12301d",
            radius=12,
            border="#1c452a",
            width=190,
            height=38,
        )
        dashboard_shell.pack(anchor="w", padx=18, pady=(0, 16))
        chip_row = Frame(dashboard_chip, bg="#12301d")
        chip_row.pack(expand=True, pady=(0, 2))
        dashboard_icon = Canvas(chip_row, width=15, height=15, bg="#12301d", highlightthickness=0, bd=0)
        dashboard_icon.create_rectangle(1, 1, 6, 6, fill=THEME["green"], outline=THEME["green"])
        dashboard_icon.create_rectangle(9, 1, 14, 6, fill=THEME["green"], outline=THEME["green"])
        dashboard_icon.create_rectangle(1, 9, 6, 14, fill=THEME["green"], outline=THEME["green"])
        dashboard_icon.create_rectangle(9, 9, 14, 14, fill=THEME["green"], outline=THEME["green"])
        dashboard_icon.pack(side=LEFT, padx=(0, 7), pady=(0, 1))
        Label(
            chip_row,
            text="Dashboard View",
            bg="#12301d",
            fg=THEME["green"],
            font=("Segoe UI Semibold", 9),
        ).pack(side=LEFT, pady=(0, 2))

        self.add_panel_title(self.sidebar_content, "Filters")
        filter_shell, filter_panel = self.make_rounded_panel(self.sidebar_content)
        filter_shell.pack(fill="x", padx=18, pady=(0, 16))

        filter_scroll_shell = Frame(filter_panel, bg=THEME["surface"])
        filter_scroll_shell.pack(fill="both", expand=True, padx=0, pady=0)
        filter_scroll_shell.grid_columnconfigure(0, weight=1)
        filter_scroll_shell.grid_rowconfigure(0, weight=1)

        self.filter_canvas = Canvas(filter_scroll_shell, bg=THEME["surface"], highlightthickness=0, bd=0, height=300)
        self.filter_scrollbar = ttk.Scrollbar(filter_scroll_shell, orient=VERTICAL, command=self.filter_canvas.yview, style="Panel.Vertical.TScrollbar")
        self.filter_content = Frame(self.filter_canvas, bg=THEME["surface"])
        self.filter_window = self.filter_canvas.create_window((0, 0), window=self.filter_content, anchor="nw")
        self.filter_canvas.configure(yscrollcommand=self.filter_scrollbar.set)
        self.filter_canvas.grid(row=0, column=0, sticky="nsew")
        self.filter_scrollbar.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=10)
        self.filter_content.bind("<Configure>", lambda _event: self.filter_canvas.configure(scrollregion=self.filter_canvas.bbox("all")))
        self.filter_canvas.bind("<Configure>", self.resize_filter_window)
        self.filter_canvas.bind("<Enter>", lambda _event: self.set_scroll_target(self.filter_canvas))
        self.filter_canvas.bind("<Leave>", lambda _event: self.set_scroll_target(self.page_canvas))
        self.filter_content.bind("<Enter>", lambda _event: self.set_scroll_target(self.filter_canvas))
        self.filter_content.bind("<Leave>", lambda _event: self.set_scroll_target(self.page_canvas))
        filter_shell.bind("<Enter>", lambda _event: self.set_scroll_target(self.filter_canvas))
        filter_shell.bind("<Leave>", lambda _event: self.set_scroll_target(self.page_canvas))

        self.add_sidebar_label(self.filter_content, "Brief date")
        self.date_combo = ttk.Combobox(self.filter_content, textvariable=self.date_var, state="readonly", style="App.TCombobox")
        self.date_combo.pack(fill="x", padx=14, pady=(0, 12))
        self.date_combo.bind("<<ComboboxSelected>>", lambda _event: self.select_brief(self.date_var.get()))

        self.add_sidebar_label(self.filter_content, "Sort")
        sort_combo = ttk.Combobox(
            self.filter_content,
            textvariable=self.sort_var,
            state="readonly",
            style="App.TCombobox",
            values=["Score: high to low", "Score: low to high", "Newest first", "Source A-Z"],
        )
        sort_combo.pack(fill="x", padx=14, pady=(0, 12))
        sort_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_articles())

        self.add_sidebar_label(self.filter_content, "Category focus")
        for category in CATEGORIES:
            checkbox = ttk.Checkbutton(
                self.filter_content,
                text=category,
                variable=self.category_vars[category],
                style="Panel.TCheckbutton",
                command=self.refresh_articles,
            )
            checkbox.pack(anchor="w", fill="x", padx=12)

        action_shell, action_panel = self.make_rounded_panel(self.sidebar_content)
        action_shell.pack(fill="x", padx=18, pady=(0, 16))
        ttk.Button(action_panel, text="Refresh today's brief", style="Primary.TButton", command=self.start_update).pack(fill="x", padx=14, pady=(14, 10))
        ttk.Button(action_panel, text="Open local data folder", style="Secondary.TButton", command=self.open_data_folder).pack(fill="x", padx=14, pady=(0, 14))

        status_shell, status_panel = self.make_rounded_panel(self.sidebar_content)
        status_shell.pack(fill="x", padx=18, pady=(0, 18))
        Label(status_panel, text="System status", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI Semibold", 9)).pack(anchor="w", padx=14, pady=(14, 6))
        Label(status_panel, textvariable=self.status_var, bg=THEME["surface"], fg=THEME["text"], font=("Segoe UI", 10), wraplength=230, justify=LEFT).pack(anchor="w", padx=14, pady=(0, 10))
        Label(
            status_panel,
            text="Runs locally. Stores dated JSON briefs. Built for a clean morning review workflow.",
            bg=THEME["surface"],
            fg=THEME["muted_2"],
            font=("Segoe UI", 9),
            wraplength=230,
            justify=LEFT,
        ).pack(anchor="w", padx=14, pady=(0, 14))

    def build_main_area(self) -> None:
        self.topbar = Frame(self.main, bg=THEME["bg"])
        self.topbar.grid(row=0, column=0, sticky="ew", padx=26, pady=(12, 6))
        self.topbar.grid_columnconfigure(0, weight=1)

        search_shell = Frame(self.topbar, bg=THEME["surface"], highlightbackground=THEME["border"], highlightthickness=1)
        search_shell.grid(row=0, column=0, sticky="ew", padx=(0, 12))
        Label(search_shell, text="Search topics, companies, or keywords", bg=THEME["surface"], fg=THEME["muted_2"], font=("Segoe UI", 8)).pack(anchor="w", padx=10, pady=(4, 0))
        search = ttk.Entry(search_shell, textvariable=self.search_var, style="App.TEntry")
        search.pack(fill="x", padx=8, pady=(0, 5))
        search.bind("<KeyRelease>", lambda _event: self.refresh_articles())

        topbar_actions = Frame(self.topbar, bg=THEME["bg"])
        topbar_actions.grid(row=0, column=1, sticky="e")
        ttk.Button(topbar_actions, text="Refresh", style="Primary.TButton", command=self.start_update).pack(side=LEFT, padx=(0, 6))
        ttk.Button(topbar_actions, text="Data Folder", style="Secondary.TButton", command=self.open_data_folder).pack(side=LEFT)

        self.hero_shell, self.hero = self.make_rounded_panel(self.main, radius=16, height=92)
        self.hero_shell.grid(row=1, column=0, sticky="ew", padx=26, pady=(0, 6))
        self.hero.grid_columnconfigure(0, weight=1)

        self.title_label = Label(self.hero, text="Daily Brief", bg=THEME["surface"], fg=THEME["text"], font=("Bahnschrift SemiBold", 16))
        self.title_label.grid(row=0, column=0, sticky="nw", padx=12, pady=(4, 0))
        self.subtitle_label = Label(self.hero, text="", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 9))
        self.subtitle_label.grid(row=1, column=0, sticky="nw", padx=12, pady=(0, 4))

        self.header_date_combo = ttk.Combobox(self.hero, textvariable=self.date_var, state="readonly", width=16, style="App.TCombobox")
        self.header_date_combo.grid(row=0, column=1, sticky="e", padx=(0, 10), pady=(4, 1))
        self.header_date_combo.bind("<<ComboboxSelected>>", lambda _event: self.select_brief(self.date_var.get()))
        self.header_sort_combo = ttk.Combobox(
            self.hero,
            textvariable=self.sort_var,
            state="readonly",
            width=18,
            style="App.TCombobox",
            values=["Score: high to low", "Score: low to high", "Newest first", "Source A-Z"],
        )
        self.header_sort_combo.grid(row=1, column=1, sticky="e", padx=(0, 10), pady=(0, 4))
        self.header_sort_combo.bind("<<ComboboxSelected>>", lambda _event: self.refresh_articles())

        self.metrics = Frame(self.main, bg=THEME["bg"])
        self.metrics.grid(row=2, column=0, sticky="ew", padx=26, pady=(0, 6))

        body = Frame(self.main, bg=THEME["bg"])
        body.grid(row=3, column=0, sticky="nsew", padx=26, pady=(0, 18))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self.page_canvas = Canvas(body, bg=THEME["bg"], highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(body, orient=VERTICAL, command=self.page_canvas.yview, style="Panel.Vertical.TScrollbar")
        self.page_content = Frame(self.page_canvas, bg=THEME["bg"])
        self.page_window = self.page_canvas.create_window((0, 0), window=self.page_content, anchor="nw")
        self.page_canvas.configure(yscrollcommand=self.scrollbar.set)
        self.page_canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        self.page_content.bind("<Configure>", lambda _event: self.page_canvas.configure(scrollregion=self.page_canvas.bbox("all")))
        self.page_canvas.bind("<Configure>", self.resize_page_window)
        self.page_canvas.bind("<Enter>", lambda _event: self.set_scroll_target(self.page_canvas))

        self.page_content.grid_columnconfigure(0, weight=1)

        self.side_panel = Frame(self.page_content, bg=THEME["bg"])
        self.side_panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        for index in range(4):
            self.side_panel.grid_columnconfigure(index, weight=1)

        self.feed_panel = Frame(self.page_content, bg=THEME["bg"])
        self.feed_panel.grid(row=1, column=0, sticky="nsew")

        self.article_container = Frame(self.feed_panel, bg=THEME["bg"])
        self.article_container.pack(fill="both", expand=True)

    def draw_rounded_rect(self, canvas: Canvas, x1: int, y1: int, x2: int, y2: int, radius: int, fill: str, outline: str) -> None:
        radius = max(8, min(radius, int((x2 - x1) / 2), int((y2 - y1) / 2)))
        points = [
            x1 + radius, y1,
            x2 - radius, y1,
            x2, y1,
            x2, y1 + radius,
            x2, y2 - radius,
            x2, y2,
            x2 - radius, y2,
            x1 + radius, y2,
            x1, y2,
            x1, y2 - radius,
            x1, y1 + radius,
            x1, y1,
        ]
        canvas.create_polygon(points, smooth=True, fill=fill, outline=outline, width=1, tags=("panel_shape",))

    def make_rounded_panel(
        self,
        parent: Frame,
        bg: str | None = None,
        radius: int = 22,
        border: str | None = None,
        width: int | None = None,
        height: int | None = None,
        auto_height: bool = False,
    ) -> tuple[Frame, Frame]:
        bg = bg or THEME["surface"]
        border = border or THEME["border"]
        outer = Frame(parent, bg=parent.cget("bg"))
        canvas_kwargs: dict[str, Any] = {
            "bg": parent.cget("bg"),
            "highlightthickness": 0,
            "bd": 0,
        }
        if width is not None:
            canvas_kwargs["width"] = width
        if height is not None:
            canvas_kwargs["height"] = height
        canvas = Canvas(outer, **canvas_kwargs)
        if width is not None:
            outer.configure(width=width)
        if height is not None:
            outer.configure(height=height)
        if width is not None or height is not None:
            outer.pack_propagate(False)
            outer.grid_propagate(False)
        canvas.pack(fill="both", expand=True)
        inset = 6 if height is not None and height <= 44 else max(10, radius // 2)
        inner = Frame(canvas, bg=bg, highlightthickness=0, bd=0)
        inner_window = canvas.create_window((inset, inset), window=inner, anchor="nw")

        def resize_to_content(_event: Any | None = None) -> None:
            if not auto_height:
                return
            requested_height = max(inner.winfo_reqheight() + (inset * 2), 1)
            if abs(canvas.winfo_height() - requested_height) > 1:
                canvas.configure(height=requested_height)
                outer.configure(height=requested_height)

        def redraw(event: Any) -> None:
            canvas.delete("panel_shape")
            width = max(event.width - 1, 2)
            height = max(event.height - 1, 2)
            self.draw_rounded_rect(canvas, 1, 1, width, height, radius, bg, border)
            inner_width = max(width - (inset * 2), 40)
            inner_height = max(height - (inset * 2), 40)
            canvas.coords(inner_window, inset, inset)
            canvas.itemconfigure(inner_window, width=inner_width, height=inner_height)
            canvas.tag_raise(inner_window)

        inner.bind("<Configure>", resize_to_content)
        canvas.bind("<Configure>", redraw)
        return outer, inner

    def add_panel_title(self, parent: Frame, text: str) -> None:
        Label(parent, text=text, bg=parent.cget("bg"), fg=THEME["muted"], font=("Segoe UI Semibold", 9)).pack(anchor="w", padx=20, pady=(0, 8))

    def add_sidebar_label(self, parent: Frame, text: str) -> None:
        Label(parent, text=text, bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI Semibold", 9)).pack(anchor="w", padx=14, pady=(14, 6))

    def resize_page_window(self, event: Any) -> None:
        self.page_canvas.itemconfigure(self.page_window, width=event.width)
        self.refresh_wrap_lengths()

    def resize_filter_window(self, event: Any) -> None:
        self.filter_canvas.itemconfigure(self.filter_window, width=max(event.width - 18, 50))

    def set_scroll_target(self, target: Canvas | None) -> None:
        self.active_scroll_target = target

    def bind_mousewheel(self) -> None:
        self.active_scroll_target = self.page_canvas
        self.root.bind_all("<MouseWheel>", self.on_mousewheel)
        self.root.bind_all("<Button-4>", self.on_mousewheel)
        self.root.bind_all("<Button-5>", self.on_mousewheel)

    def on_mousewheel(self, event: Any) -> None:
        target = self.scroll_target_at_pointer()
        if getattr(event, "num", None) == 4:
            target.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5:
            target.yview_scroll(3, "units")
        else:
            steps = int(-1 * (event.delta / 120))
            target.yview_scroll(steps * 3, "units")

    def scroll_target_at_pointer(self) -> Canvas:
        pointer_x = self.root.winfo_pointerx()
        pointer_y = self.root.winfo_pointery()
        filter_left = self.filter_canvas.winfo_rootx()
        filter_top = self.filter_canvas.winfo_rooty()
        filter_right = filter_left + self.filter_canvas.winfo_width()
        filter_bottom = filter_top + self.filter_canvas.winfo_height()
        if filter_left <= pointer_x <= filter_right and filter_top <= pointer_y <= filter_bottom:
            return self.filter_canvas
        return self.page_canvas

    def content_wrap_width(self) -> int:
        width = self.feed_panel.winfo_width() or self.page_canvas.winfo_width() or 980
        return max(560, width - 190)

    def refresh_wrap_lengths(self) -> None:
        body_wrap = self.content_wrap_width()
        for child in self.article_container.winfo_children():
            self.update_child_wraplengths(child, body_wrap)
        self.article_container.update_idletasks()

    def update_child_wraplengths(self, widget: Any, body_wrap: int) -> None:
        for child in widget.winfo_children():
            if getattr(child, "_wrap_group", None) == "body":
                child.configure(wraplength=body_wrap)
            self.update_child_wraplengths(child, body_wrap)

    def reload_brief_list(self) -> None:
        self.brief_files = list_brief_files()
        values = [path.stem for path in self.brief_files]
        self.date_combo.configure(values=values)
        self.header_date_combo.configure(values=values)
        if not values:
            self.date_var.set("No saved briefs")
        elif not self.date_var.get() or self.date_var.get() == "No saved briefs":
            self.date_var.set(values[0])

    def select_brief(self, day: str) -> None:
        if not day:
            return
        path = brief_path(day)
        if not path.exists():
            return
        self.current_brief = load_brief(path)
        self.date_var.set(day)
        self.refresh_dashboard()

    def refresh_dashboard(self) -> None:
        brief_date = self.current_brief.get("date", "No brief selected")
        created_at = self.current_brief.get("created_at", "")
        self.title_label.configure(text=self.build_headline(brief_date))
        self.subtitle_label.configure(text=f"Your saved intelligence brief for {brief_date}  |  Generated {self.format_created_at(created_at)}")
        self.refresh_metrics()
        self.refresh_articles()
        self.refresh_side_panels()

    def refresh_metrics(self) -> None:
        self.clear(self.metrics)
        articles = self.current_brief.get("articles", [])
        top_score = max((article.get("score", 0) for article in articles), default=0)
        feed_errors = len(self.current_brief.get("feed_errors", []))
        source_count = len({article.get("source", "Unknown") for article in articles})
        metrics = [
            ("Articles surfaced", len(articles), THEME["green"]),
            ("Highest score", top_score, THEME["amber"]),
            ("Sources tracked", source_count, THEME["green"]),
            ("Feed issues", feed_errors, THEME["danger"] if feed_errors else THEME["muted"]),
        ]
        for index, (label, value, tone) in enumerate(metrics):
            card_shell, card = self.make_rounded_panel(self.metrics, radius=12, height=64)
            card_shell.pack(side=LEFT, fill="x", expand=True, padx=(0 if index == 0 else 10, 0))
            Label(card, text=label, bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=8, pady=(4, 0))
            Label(card, text=str(value), bg=THEME["surface"], fg=tone, font=("Bahnschrift SemiBold", 13)).pack(anchor="w", padx=8, pady=(0, 4))

    def refresh_articles(self) -> None:
        self.clear(self.article_container)
        articles = self.filtered_articles()
        if not articles:
            self.show_message(self.article_container, "No articles match the current search or category filters.")
            return
        for article in articles:
            self.add_article_card(article)
        self.refresh_wrap_lengths()
        self.root.after_idle(self.refresh_wrap_lengths)
        self.page_canvas.yview_moveto(0)

    def refresh_side_panels(self) -> None:
        self.clear(self.side_panel)
        articles = self.current_brief.get("articles", [])

        overview_rows = [
            ("High impact updates", str(len(articles))),
            ("Sources scanned", str(self.current_brief.get("source_count", len({article.get('source', '') for article in articles})))),
            ("Tracked categories", str(len(CATEGORIES))),
            ("Feed issues", str(len(self.current_brief.get("feed_errors", [])))),
        ]
        overview_panel = self.add_summary_panel(
            "Today's overview",
            overview_rows,
            description="A quick snapshot of this saved brief and the article set currently loaded into the dashboard.",
        )
        trending_panel = self.add_ranked_panel("Trending topics", self.topic_rows(articles))
        source_panel = self.add_summary_panel("Source mix", self.source_rows(articles))
        category_panel = self.add_summary_panel("Category mix", self.category_rows(articles))

        for column, panel in enumerate((overview_panel, trending_panel, source_panel, category_panel)):
            panel.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 10, 0))

    def filtered_articles(self) -> list[dict[str, Any]]:
        articles = list(self.current_brief.get("articles", []))
        active_categories = {category for category, var in self.category_vars.items() if var.get()}
        query = self.search_var.get().lower().strip()

        def matches(article: dict[str, Any]) -> bool:
            if article.get("category") not in active_categories:
                return False
            if not query:
                return True
            haystack = " ".join([
                article.get("title", ""),
                article.get("source", ""),
                article.get("category", ""),
                article.get("summary", ""),
                article.get("why_it_matters", ""),
                " ".join(article.get("matched_topics", [])),
            ]).lower()
            return query in haystack

        filtered = [article for article in articles if matches(article)]
        sort_mode = self.sort_var.get()
        if sort_mode == "Score: low to high":
            filtered.sort(key=lambda item: item.get("score", 0))
        elif sort_mode == "Newest first":
            filtered.sort(key=lambda item: item.get("published_at", ""), reverse=True)
        elif sort_mode == "Source A-Z":
            filtered.sort(key=lambda item: (item.get("source", ""), -item.get("score", 0)))
        else:
            filtered.sort(key=lambda item: item.get("score", 0), reverse=True)
        return filtered

    @staticmethod
    def trim_display_words(text: str, max_words: int = 72) -> str:
        words = text.split()
        if len(words) <= max_words:
            return text
        return " ".join(words[:max_words]).rstrip(" ,.;:") + "..."

    def display_summary(self, article: dict[str, Any]) -> str:
        summary = article.get("summary", "")
        rss_summary = article.get("rss_summary", "")
        if len(rss_summary.split()) > len(summary.split()):
            return self.trim_display_words(rss_summary)
        return summary

    def add_article_card(self, article: dict[str, Any]) -> None:
        accent = CATEGORY_COLORS.get(article.get("category", ""), THEME["green"])
        body_wrap = self.content_wrap_width()
        card_shell, card = self.make_rounded_panel(self.article_container, radius=24, auto_height=True)
        card_shell.pack(fill="x", pady=(0, 18), padx=(0, 6))

        accent_bar = Frame(card, bg=accent, width=4)
        accent_bar.pack(side=LEFT, fill="y")

        content = Frame(card, bg=THEME["surface"])
        content.pack(fill="both", expand=True, padx=18, pady=18)
        top = Frame(content, bg=THEME["surface"])
        top.pack(fill="x")

        Label(
            top,
            text=article.get("category", "").upper(),
            bg=THEME["green_soft"] if accent == THEME["green"] else THEME["surface_3"],
            fg=accent,
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=5,
        ).pack(side=LEFT)
        Label(
            top,
            text=f"SCORE {article.get('score', 0)}",
            bg=THEME["surface_3"],
            fg=THEME["text"],
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=5,
        ).pack(side=LEFT, padx=(8, 0))
        rank = article.get("rank")
        if rank:
            Label(top, text=f"Rank #{rank}", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 9)).pack(side=RIGHT)

        title = Label(
            content,
            text=article.get("title", "Untitled"),
            bg=THEME["surface"],
            fg=THEME["text"],
            font=("Bahnschrift SemiBold", 21),
            justify=LEFT,
            anchor="w",
            wraplength=body_wrap,
        )
        title._wrap_group = "body"
        title.pack(fill="x", anchor="w", pady=(16, 8))

        meta = f"{article.get('source', 'Unknown Source')}  |  {article.get('published_display', 'Date unavailable')}"
        Label(content, text=meta, bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 10), anchor="w").pack(fill="x", anchor="w", pady=(0, 12))

        self.add_article_section(content, "Summary", self.display_summary(article), accent)
        self.add_article_section(content, "Why this matters", article.get("why_it_matters", ""), accent)
        self.add_article_section(content, "Takeaways", article.get("practical_takeaway", ""), accent)

        topics = ", ".join(article.get("matched_topics", [])[:6]) or "No strong keyword match"
        signals = Label(
            content,
            text=f"Signals: {topics}",
            bg=THEME["surface_2"],
            fg=THEME["muted"],
            font=("Segoe UI", 9),
            justify=LEFT,
            anchor="w",
            wraplength=body_wrap,
            padx=12,
            pady=10,
        )
        signals._wrap_group = "body"
        signals.pack(fill="x", pady=(0, 14))

        breakdown = article.get("score_breakdown", {})
        breakdown_rows = [
            f"Source quality {breakdown.get('source_quality', 0)}",
            f"Recency {breakdown.get('recency', 0)}",
            f"Keyword relevance {breakdown.get('keyword_relevance', 0)}",
            f"Practical significance {breakdown.get('practical_significance', 0)}",
        ]
        breakdown_text = "  |  ".join(breakdown_rows)
        breakdown_label = Label(
            content,
            text=f"Score breakdown: {breakdown_text}",
            bg=THEME["surface"],
            fg=THEME["muted"],
            font=("Segoe UI", 9),
            justify=LEFT,
            anchor="w",
            wraplength=body_wrap,
        )
        breakdown_label._wrap_group = "body"
        breakdown_label.pack(fill="x", anchor="w", pady=(0, 14))

        footer = Frame(content, bg=THEME["surface"])
        footer.pack(fill="x")
        ttk.Button(footer, text="Open article", style="Article.TButton", command=lambda url=article.get("url", ""): self.open_article(url)).pack(side=LEFT)
        Label(footer, text="Saved brief item", bg=THEME["surface"], fg=THEME["muted_2"], font=("Segoe UI", 9)).pack(side=LEFT, padx=12)

    def add_article_section(self, parent: Frame, heading: str, text: str, accent: str) -> None:
        if not text:
            return
        Label(
            parent,
            text=heading,
            bg=THEME["surface"],
            fg=accent,
            font=("Segoe UI Semibold", 10),
            anchor="w",
        ).pack(fill="x", anchor="w", pady=(8, 3))
        body = Label(
            parent,
            text=text,
            bg=THEME["surface"],
            fg="#d7dde6",
            font=("Segoe UI", 10),
            justify=LEFT,
            anchor="w",
            wraplength=self.content_wrap_width(),
        )
        body._wrap_group = "body"
        body.pack(fill="x", anchor="w", pady=(0, 4))

    def add_summary_panel(self, title: str, rows: list[tuple[str, str]], description: str | None = None) -> None:
        panel_shell, panel = self.make_rounded_panel(self.side_panel, radius=16)
        Label(panel, text=title, bg=THEME["surface"], fg=THEME["text"], font=("Bahnschrift SemiBold", 13)).pack(anchor="w", padx=10, pady=(7, 2))
        if description:
            Label(panel, text=description, bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 8), wraplength=320, justify=LEFT).pack(anchor="w", padx=10, pady=(0, 5))
        if not rows:
            Label(panel, text="No data yet", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 9)).pack(anchor="w", padx=10, pady=(0, 8))
            return panel_shell
        for index, (left_text, right_text) in enumerate(rows):
            row = Frame(panel, bg=THEME["surface_2"])
            row.pack(fill="x", padx=10, pady=(0, 4))
            Label(row, text=left_text, bg=THEME["surface_2"], fg=THEME["muted"], font=("Segoe UI", 8), padx=7, pady=5).pack(side=LEFT)
            Label(row, text=right_text, bg=THEME["surface_2"], fg=THEME["green"], font=("Segoe UI Semibold", 8), padx=7, pady=5).pack(side=RIGHT)
            if index == len(rows) - 1:
                row.pack_configure(pady=(0, 7))
        return panel_shell

    def add_ranked_panel(self, title: str, rows: list[tuple[str, str]]) -> None:
        panel_shell, panel = self.make_rounded_panel(self.side_panel, radius=16)
        Label(panel, text=title, bg=THEME["surface"], fg=THEME["text"], font=("Bahnschrift SemiBold", 13)).pack(anchor="w", padx=10, pady=(7, 5))
        if not rows:
            Label(panel, text="No topics yet", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 9)).pack(anchor="w", padx=10, pady=(0, 8))
            return panel_shell
        for index, (topic, count) in enumerate(rows[:5], start=1):
            row = Frame(panel, bg=THEME["surface"])
            row.pack(fill="x", padx=10, pady=(0, 5))
            chip = Label(row, text=str(index), bg=THEME["surface_3"], fg=THEME["text"], font=("Segoe UI Semibold", 8), width=2, pady=2)
            chip.pack(side=LEFT)
            Label(row, text=topic, bg=THEME["surface"], fg=THEME["text"], font=("Segoe UI", 8), padx=6).pack(side=LEFT)
            Label(row, text=f"{count} mentions", bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 8)).pack(side=RIGHT)
        Frame(panel, bg=THEME["surface"], height=2).pack(fill="x")
        return panel_shell

    def category_rows(self, articles: list[dict[str, Any]]) -> list[tuple[str, str]]:
        counts = Counter(article.get("category", "Unknown") for article in articles)
        return [(category, str(counts.get(category, 0))) for category in CATEGORIES]

    def topic_rows(self, articles: list[dict[str, Any]]) -> list[tuple[str, str]]:
        counter: Counter[str] = Counter()
        for article in articles:
            counter.update(article.get("matched_topics", []))
        return [(topic, str(count)) for topic, count in counter.most_common(8)]

    def source_rows(self, articles: list[dict[str, Any]]) -> list[tuple[str, str]]:
        counts = Counter(article.get("source", "Unknown") for article in articles)
        return [(source, str(count)) for source, count in counts.most_common(8)]

    def show_empty_state(self) -> None:
        self.current_brief = {"articles": [], "date": "No brief yet", "created_at": ""}
        self.title_label.configure(text="No brief yet")
        self.subtitle_label.configure(text="The dashboard will fetch RSS feeds and build today's local brief automatically.")
        self.clear(self.metrics)
        self.clear(self.article_container)
        self.clear(self.side_panel)
        self.show_message(self.article_container, "Fetching today's brief. The first run can take a minute while feeds are collected and scored.")

    def show_message(self, parent: Frame, message: str) -> None:
        shell = Frame(parent, bg=THEME["surface"], highlightbackground=THEME["border"], highlightthickness=1)
        shell.pack(fill="x", pady=10, padx=(0, 6))
        Label(shell, text=message, bg=THEME["surface"], fg=THEME["muted"], font=("Segoe UI", 13), wraplength=760, justify=LEFT, padx=20, pady=22).pack(anchor="w")

    def start_update(self) -> None:
        self.status_var.set("Updating today's brief from RSS feeds...")
        thread = threading.Thread(target=self.update_today, daemon=True)
        thread.start()

    def update_today(self) -> None:
        try:
            brief = run_daily_update(date.today(), force=True)
            self.root.after(0, lambda: self.finish_update(brief))
        except Exception as error:
            self.root.after(0, lambda: self.status_var.set(f"Update failed: {error}"))

    def finish_update(self, brief: dict[str, Any]) -> None:
        self.reload_brief_list()
        self.current_brief = brief
        self.date_var.set(brief.get("date", date.today().isoformat()))
        self.status_var.set(f"Updated {brief.get('article_count', 0)} articles. Feed issues: {len(brief.get('feed_errors', []))}.")
        self.refresh_dashboard()

    def open_article(self, url: str) -> None:
        if url:
            webbrowser.open(url)

    def open_data_folder(self) -> None:
        from .paths import DATA_DIR

        webbrowser.open(str(DATA_DIR))

    def build_headline(self, brief_date: str) -> str:
        try:
            parsed = datetime.fromisoformat(brief_date).strftime("%B %d, %Y")
            return f"Good morning. Brief for {parsed}"
        except ValueError:
            return f"Good morning. Brief for {brief_date}"

    def format_created_at(self, value: str) -> str:
        if not value:
            return "an unknown time"
        try:
            parsed = datetime.fromisoformat(value)
            return parsed.strftime("%b %d, %Y %I:%M %p")
        except ValueError:
            return value

    @staticmethod
    def clear(parent: Frame) -> None:
        for child in parent.winfo_children():
            child.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    DailyNewsDashboard().run()

