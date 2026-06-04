"""Button-grid layout definitions.

A layout is a 2-D list of `ButtonSpec` rows. Each spec carries its display
label, a semantic role (used to pick theme colors), and the callback to run
when pressed. Adding a new mode means writing one factory function and
registering it in `LAYOUTS`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .app import Calculator

__all__ = ["Role", "ButtonSpec", "simple_layout", "scientific_layout", "LAYOUTS"]


class Role:
    """Semantic categories that map to theme colors."""

    NUM = "num"
    OP = "op"
    FUNC = "func"
    EQ = "eq"
    MEM = "mem"
    DEL = "del"


@dataclass(frozen=True)
class ButtonSpec:
    label: str
    role: str
    command: Callable[[], None]


def _digit(c: "Calculator", d: str) -> ButtonSpec:
    return ButtonSpec(d, Role.NUM, lambda: c.insert(d))


def _op(c: "Calculator", label: str, token: str | None = None) -> ButtonSpec:
    return ButtonSpec(label, Role.OP, lambda: c.insert(token if token is not None else label))


def simple_layout(c: "Calculator") -> list[list[ButtonSpec]]:
    return [
        [
            ButtonSpec("C", Role.DEL, c.clear_all),
            ButtonSpec("⌫", Role.DEL, c.backspace),
            _op(c, "%"),
            _op(c, "÷"),
        ],
        [_digit(c, "7"), _digit(c, "8"), _digit(c, "9"), _op(c, "×")],
        [_digit(c, "4"), _digit(c, "5"), _digit(c, "6"), _op(c, "−")],
        [_digit(c, "1"), _digit(c, "2"), _digit(c, "3"), _op(c, "+")],
        [
            ButtonSpec("±", Role.FUNC, c.toggle_sign),
            _digit(c, "0"),
            ButtonSpec(".", Role.NUM, lambda: c.insert(".")),
            ButtonSpec("=", Role.EQ, c.equals),
        ],
    ]


def scientific_layout(c: "Calculator") -> list[list[ButtonSpec]]:
    return [
        [
            ButtonSpec("MC", Role.MEM, c.mem_clear),
            ButtonSpec("MR", Role.MEM, c.mem_recall),
            ButtonSpec("M+", Role.MEM, c.mem_add),
            ButtonSpec("M−", Role.MEM, c.mem_sub),
            ButtonSpec("sin", Role.FUNC, lambda: c.apply_sci("sin(")),
            ButtonSpec("cos", Role.FUNC, lambda: c.apply_sci("cos(")),
        ],
        [
            ButtonSpec("√", Role.FUNC, c.sqrt_current),
            ButtonSpec("x²", Role.FUNC, lambda: c.insert("²")),
            ButtonSpec("π", Role.FUNC, lambda: c.insert("π")),
            ButtonSpec("e", Role.FUNC, lambda: c.insert("e")),
            ButtonSpec("tan", Role.FUNC, lambda: c.apply_sci("tan(")),
            ButtonSpec("log", Role.FUNC, lambda: c.apply_sci("log(")),
        ],
        [
            ButtonSpec("C", Role.DEL, c.clear_all),
            ButtonSpec("⌫", Role.DEL, c.backspace),
            _op(c, "("),
            _op(c, ")"),
            _op(c, "^"),
            _op(c, "%"),
        ],
        [
            _digit(c, "7"), _digit(c, "8"), _digit(c, "9"),
            _op(c, "÷"), _op(c, "×"),
            ButtonSpec("±", Role.FUNC, c.toggle_sign),
        ],
        [
            _digit(c, "4"), _digit(c, "5"), _digit(c, "6"),
            _op(c, "−"), _op(c, "+"),
            ButtonSpec("1/x", Role.FUNC, c.reciprocal),
        ],
        [
            _digit(c, "1"), _digit(c, "2"), _digit(c, "3"),
            _digit(c, "0"),
            ButtonSpec(".", Role.NUM, lambda: c.insert(".")),
            ButtonSpec("=", Role.EQ, c.equals),
        ],
    ]


LAYOUTS: dict[str, Callable[["Calculator"], list[list[ButtonSpec]]]] = {
    "simple": simple_layout,
    "scientific": scientific_layout,
}
