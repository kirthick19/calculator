"""Tkinter calculator app — wires state models, theming, and layouts.

The `Calculator` class is the thin orchestrator: it owns state, renders the
widgets, and routes user input. Pure logic lives in `evaluator`, data in
`state`, presentation in `theme`, structure in `layouts`.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from typing import Callable

from .evaluator import (
    CalcError,
    evaluate_expression,
    format_result,
)
from .layouts import LAYOUTS, ButtonSpec, Role
from .state import ExpressionBuffer, History, Memory
from .theme import DEFAULT_THEME, Theme, lighten, text_color_for

__all__ = ["Calculator"]

WINDOW_SIZES: dict[str, tuple[int, int]] = {
    "simple": (560, 540),
    "scientific": (780, 540),
}
HISTORY_PANEL_WIDTH = 220
SIGN_INSERT_CHARS = "+-×÷−*/"


class Calculator(tk.Tk):
    """Top-level Tk window. Default mode is `simple`, theme is iOS."""

    def __init__(self, theme: Theme = DEFAULT_THEME) -> None:
        super().__init__()
        self.title("Calculator")
        self.theme = theme
        self.configure(bg=theme.bg)
        self.resizable(False, False)

        self.mode: str = "simple"
        self._just_evaluated = False

        self.expression = ExpressionBuffer(on_change=self._on_expr_change)
        self.memory = Memory(on_change=self._on_memory_change)
        self.history = History(
            on_add=self._on_history_add, on_clear=self._on_history_clear
        )

        self._init_fonts()
        self._build_ui()
        self._bind_keys()

    # --------------------------------------------------------------- setup #
    def _init_fonts(self) -> None:
        self.font_display = tkfont.Font(family="Segoe UI", size=36)
        self.font_expression = tkfont.Font(family="Segoe UI", size=14)
        self.font_button = tkfont.Font(family="Segoe UI", size=14, weight="bold")
        self.font_history = tkfont.Font(family="Segoe UI", size=10)
        self.font_label = tkfont.Font(family="Segoe UI", size=9, weight="bold")

    def _build_ui(self) -> None:
        self._apply_window_size()
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        self.rowconfigure(0, weight=1)

        calc = tk.Frame(self, bg=self.theme.bg)
        calc.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)
        self._build_calc_panel(calc)

        hist = tk.Frame(self, bg=self.theme.panel, width=HISTORY_PANEL_WIDTH)
        hist.grid(row=0, column=1, sticky="ns", padx=(6, 12), pady=12)
        hist.grid_propagate(False)
        self._build_history_panel(hist)

    def _apply_window_size(self) -> None:
        w, h = WINDOW_SIZES[self.mode]
        self.geometry(f"{w}x{h}")
        self.minsize(w, h)

    def _build_calc_panel(self, parent: tk.Misc) -> None:
        t = self.theme

        header = tk.Frame(parent, bg=t.bg)
        header.pack(fill="x", pady=(0, 8))
        tk.Label(
            header, text="CALCULATOR", font=self.font_label, fg=t.subtle, bg=t.bg
        ).pack(side="left", padx=4)

        toggle = tk.Frame(header, bg=t.bg)
        toggle.pack(side="right")
        self._simple_btn = self._make_toggle(toggle, "Simple", lambda: self.set_mode("simple"))
        self._simple_btn.pack(side="left", padx=(0, 2))
        self._sci_btn = self._make_toggle(toggle, "Scientific", lambda: self.set_mode("scientific"))
        self._sci_btn.pack(side="left")
        self._refresh_toggle()

        display = tk.Frame(parent, bg=t.display_bg, height=120)
        display.pack(fill="x", pady=(0, 12))
        display.pack_propagate(False)

        self.expression_var = tk.StringVar(value="")
        self.result_var = tk.StringVar(value="0")
        tk.Label(
            display, textvariable=self.expression_var, font=self.font_expression,
            fg=t.subtle, bg=t.display_bg, anchor="e",
        ).pack(fill="x", padx=16, pady=(12, 0))
        tk.Label(
            display, textvariable=self.result_var, font=self.font_display,
            fg=t.text, bg=t.display_bg, anchor="e",
        ).pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self.mem_indicator = tk.Label(
            parent, text="", font=self.font_label, fg=t.btn_mem, bg=t.bg, anchor="w"
        )
        self.mem_indicator.pack(fill="x", pady=(0, 4))

        self.grid_frame = tk.Frame(parent, bg=t.bg)
        self.grid_frame.pack(fill="both", expand=True)
        self._build_grid()

    def _build_history_panel(self, parent: tk.Misc) -> None:
        t = self.theme
        tk.Label(
            parent, text="HISTORY", font=self.font_label,
            fg=t.subtle, bg=t.panel, anchor="w",
        ).pack(fill="x", padx=14, pady=(14, 6))

        container = tk.Frame(parent, bg=t.panel)
        container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.history_list = tk.Listbox(
            container, bg=t.panel, fg=t.text, font=self.font_history,
            selectbackground=t.btn_op, selectforeground=t.text,
            activestyle="none", borderwidth=0, highlightthickness=0, relief="flat",
        )
        self.history_list.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(container, command=self.history_list.yview, bg=t.panel)
        scroll.pack(side="right", fill="y")
        self.history_list.config(yscrollcommand=scroll.set)
        self.history_list.bind("<<ListboxSelect>>", self._on_history_pick)

        tk.Button(
            parent, text="Clear history", font=self.font_label,
            bg=t.panel, fg=t.subtle,
            activebackground=t.btn_op, activeforeground=t.text,
            borderwidth=0, relief="flat", cursor="hand2",
            command=self.history.clear,
        ).pack(fill="x", padx=8, pady=(0, 12))

    # ------------------------------------------------------- widget helpers #
    def _color_for(self, role: str) -> str:
        t = self.theme
        return {
            Role.NUM: t.btn_num, Role.OP: t.btn_op, Role.FUNC: t.btn_func,
            Role.EQ: t.btn_eq, Role.MEM: t.btn_mem, Role.DEL: t.btn_del,
        }[role]

    def _fg_for(self, bg: str) -> str:
        return text_color_for(bg, light=self.theme.text, dark=self.theme.dark_text)

    def _hover_for(self, role: str, color: str) -> str:
        return self.theme.btn_eq_hover if role == Role.EQ else lighten(color)

    def _make_button(self, parent: tk.Misc, spec: ButtonSpec) -> tk.Button:
        color = self._color_for(spec.role)
        hover = self._hover_for(spec.role, color)
        fg = self._fg_for(color)

        btn = tk.Button(
            parent, text=spec.label, font=self.font_button,
            bg=color, fg=fg, activebackground=hover, activeforeground=fg,
            borderwidth=0, relief="flat", cursor="hand2",
            command=spec.command,
        )
        btn.bind("<Enter>", lambda _e, b=btn, h=hover: b.config(bg=h))
        btn.bind("<Leave>", lambda _e, b=btn, c=color: b.config(bg=c))
        return btn

    def _make_toggle(
        self, parent: tk.Misc, label: str, command: Callable[[], None]
    ) -> tk.Button:
        return tk.Button(
            parent, text=label, font=self.font_label,
            borderwidth=0, relief="flat", cursor="hand2",
            padx=14, pady=6, command=command,
        )

    def _refresh_toggle(self) -> None:
        active, inactive = (
            (self._simple_btn, self._sci_btn)
            if self.mode == "simple"
            else (self._sci_btn, self._simple_btn)
        )
        eq, op = self.theme.btn_eq, self.theme.btn_op
        active.config(
            bg=eq, fg=self._fg_for(eq),
            activebackground=self.theme.btn_eq_hover,
            activeforeground=self._fg_for(eq),
        )
        inactive.config(
            bg=op, fg=self._fg_for(op),
            activebackground=lighten(op),
            activeforeground=self._fg_for(op),
        )

    def _build_grid(self) -> None:
        for child in self.grid_frame.winfo_children():
            child.destroy()
        layout = LAYOUTS[self.mode](self)
        rows, cols = len(layout), len(layout[0])
        for c in range(cols):
            self.grid_frame.columnconfigure(c, weight=1, uniform="cols")
        for r in range(rows):
            self.grid_frame.rowconfigure(r, weight=1, uniform="rows")
        for r, row in enumerate(layout):
            for c, spec in enumerate(row):
                self._make_button(self.grid_frame, spec).grid(
                    row=r, column=c, padx=3, pady=3, sticky="nsew"
                )

    # ---------------------------------------------------------- mode toggle #
    def set_mode(self, mode: str) -> None:
        if mode == self.mode or mode not in LAYOUTS:
            return
        self.mode = mode
        self._refresh_toggle()
        self._apply_window_size()
        self._build_grid()

    # ------------------------------------------------------- key bindings #
    def _bind_keys(self) -> None:
        self.bind("<Return>", lambda _e: self.equals())
        self.bind("<KP_Enter>", lambda _e: self.equals())
        self.bind("<Escape>", lambda _e: self.clear_all())
        self.bind("<BackSpace>", lambda _e: self.backspace())
        for ch in "0123456789.+-*/()%":
            self.bind(ch, lambda _e, c=ch: self.insert(c))
        self.bind("x", lambda _e: self.insert("×"))
        self.bind("X", lambda _e: self.insert("×"))
        self.bind(
            "<Control-m>",
            lambda _e: self.set_mode(
                "scientific" if self.mode == "simple" else "simple"
            ),
        )

    # -------------------------------------------------------- input actions #
    def insert(self, text: str) -> None:
        if self._just_evaluated:
            if text in SIGN_INSERT_CHARS:
                base = self.result_var.get()
                if base in ("Error", "0"):
                    base = ""
                self.expression.set(base + text)
            else:
                self.expression.set(text)
            self._just_evaluated = False
            return
        self.expression.append(text)

    def backspace(self) -> None:
        self._just_evaluated = False
        self.expression.backspace()

    def clear_all(self) -> None:
        self.expression.clear()
        self.result_var.set("0")
        self._just_evaluated = False

    def toggle_sign(self) -> None:
        self.expression.toggle_sign()

    def reciprocal(self) -> None:
        if not self.expression.is_empty():
            self.expression.set(f"1/({self.expression.text})")

    def sqrt_current(self) -> None:
        if not self.expression.is_empty():
            self.expression.set(f"({self.expression.text})**0.5")

    def apply_sci(self, fn: str) -> None:
        if self.expression.ends_with_value():
            self.expression.set(f"{fn}{self.expression.text})")
        else:
            self.insert(fn)

    # --------------------------------------------------------------- memory #
    def mem_clear(self) -> None:
        self.memory.clear()

    def mem_recall(self) -> None:
        self._just_evaluated = False
        self.expression.append(format_result(self.memory.value))

    def mem_add(self) -> None:
        try:
            self.memory.add(self._current_value())
        except CalcError:
            pass

    def mem_sub(self) -> None:
        try:
            self.memory.subtract(self._current_value())
        except CalcError:
            pass

    # ----------------------------------------------------------- evaluation #
    def _current_value(self) -> float:
        if self.expression.is_empty():
            shown = self.result_var.get()
            if shown in ("0", "Error"):
                return 0.0
            try:
                return float(shown)
            except ValueError:
                return 0.0
        return evaluate_expression(self.expression.text)

    def equals(self) -> None:
        try:
            value = self._current_value()
            display = format_result(value)
        except CalcError:
            self.result_var.set("Error")
            self._just_evaluated = True
            return
        if not self.expression.is_empty():
            self.history.add(self.expression.text, display)
        self.expression.set(display)
        self.result_var.set(display)
        self._just_evaluated = True

    # ------------------------------------------------------------ observers #
    def _on_expr_change(self, text: str) -> None:
        self.expression_var.set(text)

    def _on_memory_change(self, is_set: bool) -> None:
        self.mem_indicator.config(text="M" if is_set else "")

    def _on_history_add(self, entry: str) -> None:
        self.history_list.insert("end", entry)
        self.history_list.see("end")

    def _on_history_clear(self) -> None:
        self.history_list.delete(0, "end")

    def _on_history_pick(self, _event: tk.Event) -> None:
        sel = self.history_list.curselection()
        if not sel:
            return
        parts = History.split_entry(self.history_list.get(sel[0]))
        if not parts:
            return
        expr, _ = parts
        try:
            value = evaluate_expression(expr)
        except CalcError:
            return
        self.expression.set(expr)
        self.result_var.set(format_result(value))
        self._just_evaluated = True
