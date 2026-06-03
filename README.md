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
├── main.py     # Calculator app (UI + safe evaluator)
└── README.md
```

## How It Works

Expressions typed in the UI use display-friendly symbols (`×`, `÷`, `−`, `π`, `²`).
The `preprocess()` function converts them to standard Python operators, then
`evaluate()` parses the result with `ast.parse(..., mode="eval")` and walks the
AST, allowing only a whitelist of binary/unary operators and math functions.
This means user input can never execute arbitrary Python.
