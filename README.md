# Calculator

A modern Tkinter calculator with a Simple/Scientific toggle, calculation history, memory, keyboard support, and a clean iOS-inspired dark theme.

## Features

- **Simple mode** (default): essential arithmetic in a compact 4-column layout
- **Scientific mode**: sin, cos, tan, log, ln, sqrt, x², 1/x, π, e, parentheses, power
- **Top-right toggle** to switch modes instantly (or press `Ctrl+M`)
- **History panel** — click any entry to reload the expression
- **Memory**: MC, MR, M+, M−
- **Keyboard input** for digits, operators, Enter, Backspace, and Esc
- **Safe expression evaluation** via Python's `ast` module — no `eval()`
- **iOS-style** high-contrast theme with auto-picked text contrast per button

## Requirements

- Python 3.10+
- Tkinter (bundled with most Python installations; on Linux you may need `sudo apt install python3-tk`)

## Run

```bash
python3 main.py
```

## Keyboard Shortcuts

| Key                 | Action                  |
| ------------------- | ----------------------- |
| `0`–`9`, `.`        | Insert digit / decimal  |
| `+` `-` `*` `/` `%` | Operators               |
| `x` / `X`           | Multiply (`×`)          |
| `(` `)`             | Parentheses             |
| `Enter`             | Evaluate                |
| `Backspace`         | Delete last character   |
| `Esc`               | Clear all               |
| `Ctrl+M`            | Toggle Simple/Scientific |

## Project Structure

```
.
├── main.py                     # entry point
├── README.md
└── calculator/
    ├── __init__.py             # public API (lazy-loads Calculator)
    ├── evaluator.py            # pure: CalcError, evaluate, preprocess, format_result
    ├── theme.py                # Theme dataclass + presets (iOS / Catppuccin / Nord)
    ├── state.py                # ExpressionBuffer, Memory, History (UI-agnostic)
    ├── layouts.py              # ButtonSpec, Role, simple_layout, scientific_layout
    └── app.py                  # Calculator(tk.Tk) — wires state + theme + layout
```

### Module responsibilities

- **`evaluator`** — Pure math. No Tkinter dependency; safe to import in tests or
  scripts. `evaluate_expression(s)` is the one-stop high-level helper.
- **`theme`** — Color palette as a frozen dataclass. Add a new theme by
  instantiating `Theme(...)` and registering it in `THEMES`.
- **`state`** — Models for the current expression, memory register, and history
  list. Each notifies an `on_change` callback so the UI can subscribe.
- **`layouts`** — Data-driven button grids. Add a new mode by writing one
  factory function returning `list[list[ButtonSpec]]` and registering it in
  `LAYOUTS`.
- **`app`** — Thin Tk orchestrator: builds widgets, routes input, observes
  state models.

## How It Works

Expressions typed in the UI use display-friendly symbols (`×`, `÷`, `−`, `π`,
`²`). `preprocess()` converts them to standard Python operators, then
`evaluate()` parses the result with `ast.parse(..., mode="eval")` and walks
the AST, allowing only a whitelist of binary/unary operators and math
functions. This means user input can never execute arbitrary Python.
