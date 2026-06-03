"""Modern minimal calculator — Python/Tkinter.

Features: basic + scientific arithmetic, memory, calculation history, keyboard input,
and safe expression evaluation via the `ast` module.
"""
import ast
import math
import operator as op
import tkinter as tk
from tkinter import font as tkfont
from typing import Callable, Optional


# ----------------------------- Safe Evaluator ------------------------------- #

_BIN_OPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.FloorDiv: op.floordiv,
    ast.Mod: op.mod,
    ast.Pow: op.pow,
}

_UNARY_OPS: dict[type, Callable[[float], float]] = {
    ast.UAdd: lambda x: +x,
    ast.USub: lambda x: -x,
}

_FUNCTIONS: dict[str, Callable[[float], float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "ln": math.log,
    "sqrt": math.sqrt,
    "abs": abs,
}


class CalcError(Exception):
    """Raised on malformed or non-finite expressions."""


def _to_float(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    raise CalcError("invalid number")


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise CalcError("invalid number")
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise CalcError("unsupported function")
        if node.keywords:
            raise CalcError("keyword arguments not allowed")
        if len(node.args) != 1:
            raise CalcError("functions take exactly one argument")
        return _FUNCTIONS[node.func.id](_eval(node.args[0]))
    raise CalcError("unsupported expression")


def evaluate(expr: str) -> float:
    """Safely evaluate a math expression. Raises CalcError on bad input."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise CalcError(f"syntax error: {e.msg}")
    try:
        result = _eval(tree)
    except ZeroDivisionError:
        raise CalcError("division by zero")
    if not math.isfinite(result):
        raise CalcError("result is not finite")
    return result


# ----------------------------- Preprocessing -------------------------------- #
# Replace display symbols (×, ÷, −, π, e, √, x²) with parser-friendly tokens
# *before* handing the string to `ast.parse`.

_CONSTANTS = {"π": math.pi, "e": math.e}


def preprocess(expr: str) -> str:
    out: list[str] = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch == "×":
            out.append("*")
        elif ch == "÷":
            out.append("/")
        elif ch == "−":
            out.append("-")
        elif ch == "π":
            out.append(str(math.pi))
        elif ch == "²":
            # x² -> x**2
            out.append("**2")
        elif ch in "0123456789.()+-*/%^ ":
            out.append(ch)
        elif ch == "^":
            out.append("**")
        elif ch.isalpha():
            # identifier (e, pi, sin, cos, ...). Pass through to ast if it
            # looks like a function call, otherwise translate via constants.
            j = i
            while j < n and (expr[j].isalnum() or expr[j] == "_"):
                j += 1
            word = expr[i:j]
            # function call: identifier immediately followed by "("
            if j < n and expr[j] == "(" and word in _FUNCTIONS:
                out.append(word + "(")
                i = j + 1
                continue
            if word in _CONSTANTS:
                out.append(str(_CONSTANTS[word]))
            elif word == "pi":
                out.append(str(math.pi))
            else:
                raise CalcError(f"unknown symbol: {word}")
            i = j
            continue
        else:
            raise CalcError(f"unsupported character: {ch!r}")
        i += 1
    return "".join(out)


# ----------------------------- Calculator App ------------------------------- #

BG = "#000000"
PANEL = "#1c1c1e"
DISPLAY_BG = "#000000"
TEXT = "#ffffff"
SUBTLE = "#86868b"
BTN_NUM = "#333333"
BTN_OP = "#ff9500"
BTN_FUNC = "#a5a5a5"
BTN_EQ = "#ff9500"
BTN_EQ_HOVER = "#ffb04d"
BTN_MEM = "#5e5ce6"
BTN_DEL = "#a5a5a5"
DARK_TEXT = "#000000"


class Calculator(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Calculator")
        self.configure(bg=BG)
        self.resizable(False, False)

        self.memory: float = 0.0
        self.history: list[str] = []
        self._just_evaluated = False
        self.mode: str = "simple"  # "simple" or "scientific"

        self._fonts()
        self._build_layout()
        self._bind_keys()

    # -- fonts --------------------------------------------------------------- #
    def _fonts(self) -> None:
        self.font_display = tkfont.Font(family="Segoe UI", size=36, weight="normal")
        self.font_expression = tkfont.Font(family="Segoe UI", size=14)
        self.font_button = tkfont.Font(family="Segoe UI", size=14, weight="bold")
        self.font_history = tkfont.Font(family="Segoe UI", size=10)
        self.font_label = tkfont.Font(family="Segoe UI", size=9, weight="bold")

    # -- layout -------------------------------------------------------------- #
    def _build_layout(self) -> None:
        self._apply_window_size()

        # left: calculator, right: history
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=0)
        self.rowconfigure(0, weight=1)

        calc = tk.Frame(self, bg=BG)
        calc.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)
        self._build_calculator(calc)

        hist = tk.Frame(self, bg=PANEL, width=220)
        hist.grid(row=0, column=1, sticky="ns", padx=(6, 12), pady=12)
        hist.grid_propagate(False)
        self._build_history(hist)

    def _apply_window_size(self) -> None:
        if self.mode == "scientific":
            w, h = 780, 540
        else:
            w, h = 560, 540
        self.geometry(f"{w}x{h}")
        self.minsize(w, h)

    def _build_calculator(self, parent: tk.Misc) -> None:
        self._calc_parent = parent

        # Header with title + mode toggle
        header = tk.Frame(parent, bg=BG)
        header.pack(fill="x", pady=(0, 8))

        title = tk.Label(
            header,
            text="CALCULATOR",
            font=self.font_label,
            fg=SUBTLE,
            bg=BG,
        )
        title.pack(side="left", padx=4)

        toggle_wrap = tk.Frame(header, bg=BG)
        toggle_wrap.pack(side="right")
        self._simple_btn = tk.Button(
            toggle_wrap,
            text="Simple",
            font=self.font_label,
            bg=BTN_EQ,
            fg=self._fg_for(BTN_EQ),
            activebackground=BTN_EQ_HOVER,
            activeforeground=self._fg_for(BTN_EQ),
            borderwidth=0,
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=6,
            command=lambda: self.set_mode("simple"),
        )
        self._simple_btn.pack(side="left", padx=(0, 2))
        self._sci_btn = tk.Button(
            toggle_wrap,
            text="Scientific",
            font=self.font_label,
            bg=BTN_OP,
            fg=self._fg_for(BTN_OP),
            activebackground=self._lighten(BTN_OP),
            activeforeground=self._fg_for(BTN_OP),
            borderwidth=0,
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=6,
            command=lambda: self.set_mode("scientific"),
        )
        self._sci_btn.pack(side="left")

        # Display
        display_frame = tk.Frame(parent, bg=DISPLAY_BG, height=120)
        display_frame.pack(fill="x", pady=(0, 12))
        display_frame.pack_propagate(False)

        self.expression_var = tk.StringVar(value="")
        self.result_var = tk.StringVar(value="0")

        expr_lbl = tk.Label(
            display_frame,
            textvariable=self.expression_var,
            font=self.font_expression,
            fg=SUBTLE,
            bg=DISPLAY_BG,
            anchor="e",
        )
        expr_lbl.pack(fill="x", padx=16, pady=(12, 0))

        res_lbl = tk.Label(
            display_frame,
            textvariable=self.result_var,
            font=self.font_display,
            fg=TEXT,
            bg=DISPLAY_BG,
            anchor="e",
        )
        res_lbl.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        # Memory indicator
        self.mem_indicator = tk.Label(
            parent, text="", font=self.font_label, fg=BTN_MEM, bg=BG, anchor="w"
        )
        self.mem_indicator.pack(fill="x", pady=(0, 4))

        # Button grid (rebuilt on mode change)
        self.grid_frame = tk.Frame(parent, bg=BG)
        self.grid_frame.pack(fill="both", expand=True)
        self._build_grid()

    def _simple_layout(self) -> list[list[tuple[str, str, Callable[[], None]]]]:
        return [
            [
                ("C", BTN_DEL, self.clear_all),
                ("⌫", BTN_DEL, self.backspace),
                ("%", BTN_OP, lambda: self.insert("%")),
                ("÷", BTN_OP, lambda: self.insert("÷")),
            ],
            [
                ("7", BTN_NUM, lambda: self.insert("7")),
                ("8", BTN_NUM, lambda: self.insert("8")),
                ("9", BTN_NUM, lambda: self.insert("9")),
                ("×", BTN_OP, lambda: self.insert("×")),
            ],
            [
                ("4", BTN_NUM, lambda: self.insert("4")),
                ("5", BTN_NUM, lambda: self.insert("5")),
                ("6", BTN_NUM, lambda: self.insert("6")),
                ("−", BTN_OP, lambda: self.insert("−")),
            ],
            [
                ("1", BTN_NUM, lambda: self.insert("1")),
                ("2", BTN_NUM, lambda: self.insert("2")),
                ("3", BTN_NUM, lambda: self.insert("3")),
                ("+", BTN_OP, lambda: self.insert("+")),
            ],
            [
                ("±", BTN_FUNC, self.toggle_sign),
                ("0", BTN_NUM, lambda: self.insert("0")),
                (".", BTN_NUM, lambda: self.insert(".")),
                ("=", BTN_EQ, self.equals),
            ],
        ]

    def _scientific_layout(self) -> list[list[tuple[str, str, Callable[[], None]]]]:
        return [
            [
                ("MC", BTN_MEM, self.mem_clear),
                ("MR", BTN_MEM, self.mem_recall),
                ("M+", BTN_MEM, lambda: self.mem_op(1)),
                ("M−", BTN_MEM, lambda: self.mem_op(-1)),
                ("sin", BTN_FUNC, lambda: self.apply_sci("sin(")),
                ("cos", BTN_FUNC, lambda: self.apply_sci("cos(")),
            ],
            [
                ("√", BTN_FUNC, self.sqrt_current),
                ("x²", BTN_FUNC, lambda: self.insert("²")),
                ("π", BTN_FUNC, lambda: self.insert("π")),
                ("e", BTN_FUNC, lambda: self.insert("e")),
                ("tan", BTN_FUNC, lambda: self.apply_sci("tan(")),
                ("log", BTN_FUNC, lambda: self.apply_sci("log(")),
            ],
            [
                ("C", BTN_DEL, self.clear_all),
                ("⌫", BTN_DEL, self.backspace),
                ("(", BTN_OP, lambda: self.insert("(")),
                (")", BTN_OP, lambda: self.insert(")")),
                ("^", BTN_OP, lambda: self.insert("^")),
                ("%", BTN_OP, lambda: self.insert("%")),
            ],
            [
                ("7", BTN_NUM, lambda: self.insert("7")),
                ("8", BTN_NUM, lambda: self.insert("8")),
                ("9", BTN_NUM, lambda: self.insert("9")),
                ("÷", BTN_OP, lambda: self.insert("÷")),
                ("×", BTN_OP, lambda: self.insert("×")),
                ("±", BTN_FUNC, self.toggle_sign),
            ],
            [
                ("4", BTN_NUM, lambda: self.insert("4")),
                ("5", BTN_NUM, lambda: self.insert("5")),
                ("6", BTN_NUM, lambda: self.insert("6")),
                ("−", BTN_OP, lambda: self.insert("−")),
                ("+", BTN_OP, lambda: self.insert("+")),
                ("1/x", BTN_FUNC, self.reciprocal),
            ],
            [
                ("1", BTN_NUM, lambda: self.insert("1")),
                ("2", BTN_NUM, lambda: self.insert("2")),
                ("3", BTN_NUM, lambda: self.insert("3")),
                ("0", BTN_NUM, lambda: self.insert("0")),
                (".", BTN_NUM, lambda: self.insert(".")),
                ("=", BTN_EQ, self.equals),
            ],
        ]

    def _build_grid(self) -> None:
        for child in self.grid_frame.winfo_children():
            child.destroy()

        layout = self._scientific_layout() if self.mode == "scientific" else self._simple_layout()
        cols = len(layout[0])
        rows = len(layout)
        for c in range(cols):
            self.grid_frame.columnconfigure(c, weight=1, uniform="cols")
        for r in range(rows):
            self.grid_frame.rowconfigure(r, weight=1, uniform="rows")

        for r, row in enumerate(layout):
            for c, (label, color, cmd) in enumerate(row):
                self._make_button(self.grid_frame, label, color, cmd).grid(
                    row=r, column=c, padx=3, pady=3, sticky="nsew"
                )

    def set_mode(self, mode: str) -> None:
        if mode == self.mode:
            return
        self.mode = mode
        # update toggle visuals
        if mode == "simple":
            self._simple_btn.config(bg=BTN_EQ, fg=self._fg_for(BTN_EQ), activebackground=BTN_EQ_HOVER)
            self._sci_btn.config(bg=BTN_OP, fg=self._fg_for(BTN_OP), activebackground=self._lighten(BTN_OP))
        else:
            self._sci_btn.config(bg=BTN_EQ, fg=self._fg_for(BTN_EQ), activebackground=BTN_EQ_HOVER)
            self._simple_btn.config(bg=BTN_OP, fg=self._fg_for(BTN_OP), activebackground=self._lighten(BTN_OP))
        self._apply_window_size()
        self._build_grid()

    def _build_history(self, parent: tk.Misc) -> None:
        title = tk.Label(
            parent,
            text="HISTORY",
            font=self.font_label,
            fg=SUBTLE,
            bg=PANEL,
            anchor="w",
        )
        title.pack(fill="x", padx=14, pady=(14, 6))

        container = tk.Frame(parent, bg=PANEL)
        container.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self.history_list = tk.Listbox(
            container,
            bg=PANEL,
            fg=TEXT,
            font=self.font_history,
            selectbackground=BTN_OP,
            selectforeground=TEXT,
            activestyle="none",
            borderwidth=0,
            highlightthickness=0,
            relief="flat",
        )
        self.history_list.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(container, command=self.history_list.yview, bg=PANEL)
        scroll.pack(side="right", fill="y")
        self.history_list.config(yscrollcommand=scroll.set)
        self.history_list.bind("<<ListboxSelect>>", self._on_history_pick)

        clear = tk.Button(
            parent,
            text="Clear history",
            font=self.font_label,
            bg=PANEL,
            fg=SUBTLE,
            activebackground=BTN_OP,
            activeforeground=TEXT,
            borderwidth=0,
            relief="flat",
            cursor="hand2",
            command=self.clear_history,
        )
        clear.pack(fill="x", padx=8, pady=(0, 12))

    def _make_button(
        self, parent: tk.Misc, label: str, color: str, command: Callable[[], None]
    ) -> tk.Button:
        hover = {
            BTN_EQ: BTN_EQ_HOVER,
        }.get(color, self._lighten(color))
        fg = self._fg_for(color)

        btn = tk.Button(
            parent,
            text=label,
            font=self.font_button,
            bg=color,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            borderwidth=0,
            relief="flat",
            cursor="hand2",
            command=command,
        )
        btn.bind("<Enter>", lambda _e, b=btn, h=hover: b.config(bg=h))
        btn.bind("<Leave>", lambda _e, b=btn, c=color: b.config(bg=c))
        return btn

    @staticmethod
    def _lighten(hex_color: str, amount: float = 0.12) -> str:
        h = hex_color.lstrip("#")
        r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
        r = min(255, int(r + (255 - r) * amount))
        g = min(255, int(g + (255 - g) * amount))
        b = min(255, int(b + (255 - b) * amount))
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _fg_for(bg_hex: str) -> str:
        h = bg_hex.lstrip("#")
        r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
        luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
        mx, mn = max(r, g, b), min(r, g, b)
        saturation = (mx - mn) / mx if mx > 0 else 0
        if saturation > 0.5 and luminance < 0.8:
            return TEXT
        return DARK_TEXT if luminance > 0.6 else TEXT

    # -- input handling ------------------------------------------------------ #
    def _bind_keys(self) -> None:
        self.bind("<Return>", lambda _e: self.equals())
        self.bind("<KP_Enter>", lambda _e: self.equals())
        self.bind("<Escape>", lambda _e: self.clear_all())
        self.bind("<BackSpace>", lambda _e: self.backspace())
        for ch in "0123456789.+-*/()%":
            self.bind(ch, lambda e, c=ch: self.insert(c))
        self.bind("x", lambda _e: self.insert("×"))
        self.bind("X", lambda _e: self.insert("×"))
        self.bind("<Control-m>", lambda _e: self.set_mode("scientific" if self.mode == "simple" else "simple"))

    def _current(self) -> str:
        return self.expression_var.get()

    def _set_current(self, value: str) -> None:
        self.expression_var.set(value)

    def insert(self, text: str) -> None:
        if self._just_evaluated:
            # start fresh after equals
            if text in "+-×÷−*/":
                # continue from result
                base = self.result_var.get()
                if base == "Error" or base == "0":
                    base = ""
                self._set_current(base + text)
            else:
                self._set_current("")
            self._just_evaluated = False
        self._set_current(self._current() + text)

    def backspace(self) -> None:
        self._just_evaluated = False
        self._set_current(self._current()[:-1])

    def clear_all(self) -> None:
        self._set_current("")
        self.result_var.set("0")
        self._just_evaluated = False

    def toggle_sign(self) -> None:
        cur = self._current()
        if not cur:
            self._set_current("−")
            return
        # toggle sign of the trailing number
        i = len(cur)
        while i > 0 and (cur[i - 1].isdigit() or cur[i - 1] == "."):
            i -= 1
        if i == len(cur):
            # toggle a leading unary
            if cur.startswith("−"):
                self._set_current(cur[1:])
            elif cur.startswith("-"):
                self._set_current(cur[1:])
            else:
                self._set_current("−" + cur)
        else:
            head, num = cur[:i], cur[i:]
            if head.endswith("−"):
                self._set_current(head[:-1] + num)
            elif head.endswith("-"):
                self._set_current(head[:-1] + num)
            else:
                self._set_current(head + "−" + num)

    def reciprocal(self) -> None:
        if self._current():
            self._set_current(f"1/({self._current()})")

    def sqrt_current(self) -> None:
        if self._current():
            self._set_current(f"({self._current()})**0.5")

    def apply_sci(self, fn: str) -> None:
        # If there's a current number, wrap it: sin( -> sin(<current>)
        cur = self._current()
        if cur and (cur[-1].isdigit() or cur[-1] == ")" or cur[-1] == "π" or cur[-1] == "e"):
            self._set_current(f"{fn}{cur})")
        else:
            self.insert(fn)

    # -- memory -------------------------------------------------------------- #
    def _refresh_mem_indicator(self) -> None:
        self.mem_indicator.config(text="M" if self.memory != 0.0 else "")

    def mem_clear(self) -> None:
        self.memory = 0.0
        self._refresh_mem_indicator()

    def mem_recall(self) -> None:
        self._just_evaluated = False
        cur = self._current()
        if cur and (cur[-1].isdigit() or cur[-1] == ")" or cur[-1] == "."):
            self._set_current(cur + str(self.memory))
        else:
            self._set_current(cur + str(self.memory))
        self._refresh_mem_indicator()

    def mem_op(self, sign: int) -> None:
        # M+ / M- adds/subtracts the current display to memory
        try:
            value = self._evaluate_display()
        except CalcError:
            return
        if sign > 0:
            self.memory += value
        else:
            self.memory -= value
        self._refresh_mem_indicator()

    # -- evaluation ---------------------------------------------------------- #
    def _evaluate_display(self) -> float:
        cur = self._current()
        if not cur:
            return float(self.result_var.get()) if self.result_var.get() not in ("0", "Error") else 0.0
        return evaluate(preprocess(cur))

    def equals(self) -> None:
        try:
            value = self._evaluate_display()
            display = self._format(value)
        except CalcError:
            self.result_var.set("Error")
            self._just_evaluated = True
            return
        cur = self._current()
        if cur:
            self._add_history(f"{cur} = {display}")
        self._set_current(display)
        self.result_var.set(display)
        self._just_evaluated = True

    @staticmethod
    def _format(value: float) -> str:
        if value == int(value) and abs(value) < 1e16:
            return str(int(value))
        # trim float to 10 significant digits
        return f"{value:.10g}"

    # -- history ------------------------------------------------------------- #
    def _add_history(self, entry: str) -> None:
        self.history.append(entry)
        self.history_list.insert("end", entry)
        self.history_list.see("end")

    def clear_history(self) -> None:
        self.history.clear()
        self.history_list.delete(0, "end")

    def _on_history_pick(self, _event: tk.Event) -> None:
        sel = self.history_list.curselection()
        if not sel:
            return
        entry = self.history_list.get(sel[0])
        if " = " in entry:
            expr = entry.rsplit(" = ", 1)[0]
            self._set_current(expr)
            self.result_var.set(self._format(evaluate(preprocess(expr))))
            self._just_evaluated = True


def main() -> None:
    Calculator().mainloop()


if __name__ == "__main__":
    main()
