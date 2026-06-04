"""UI-agnostic state models.

Each model owns its data and notifies an optional observer on change. The UI
layer subscribes to these notifications instead of polling, keeping the app
class free of state-management logic.
"""
from __future__ import annotations

from typing import Callable, Optional

__all__ = ["ExpressionBuffer", "Memory", "History"]


class ExpressionBuffer:
    """The current expression being typed.

    Holds a single string and exposes high-level edit operations. Every
    mutation runs through `set`, which fires `on_change` so listeners can
    refresh their views.
    """

    def __init__(self, on_change: Optional[Callable[[str], None]] = None) -> None:
        self._text = ""
        self._on_change = on_change

    @property
    def text(self) -> str:
        return self._text

    def set(self, value: str) -> None:
        self._text = value
        if self._on_change:
            self._on_change(self._text)

    def append(self, fragment: str) -> None:
        self.set(self._text + fragment)

    def backspace(self) -> None:
        self.set(self._text[:-1])

    def clear(self) -> None:
        self.set("")

    def is_empty(self) -> bool:
        return not self._text

    def ends_with_value(self) -> bool:
        """True if the trailing token represents a complete value (digit, ), π, e)."""
        if not self._text:
            return False
        last = self._text[-1]
        return last.isdigit() or last in ")πe"

    def toggle_sign(self) -> None:
        """Flip the sign of the trailing numeric token (or the whole buffer)."""
        cur = self._text
        if not cur:
            self.set("−")
            return
        i = len(cur)
        while i > 0 and (cur[i - 1].isdigit() or cur[i - 1] == "."):
            i -= 1
        if i == len(cur):
            if cur[0] in "−-":
                self.set(cur[1:])
            else:
                self.set("−" + cur)
            return
        head, num = cur[:i], cur[i:]
        if head.endswith("−") or head.endswith("-"):
            self.set(head[:-1] + num)
        else:
            self.set(head + "−" + num)


class Memory:
    """A single-slot memory register."""

    def __init__(self, on_change: Optional[Callable[[bool], None]] = None) -> None:
        self._value = 0.0
        self._on_change = on_change

    @property
    def value(self) -> float:
        return self._value

    @property
    def is_set(self) -> bool:
        return self._value != 0.0

    def _notify(self) -> None:
        if self._on_change:
            self._on_change(self.is_set)

    def clear(self) -> None:
        self._value = 0.0
        self._notify()

    def add(self, x: float) -> None:
        self._value += x
        self._notify()

    def subtract(self, x: float) -> None:
        self._value -= x
        self._notify()


class History:
    """An ordered list of `expr = result` entries."""

    def __init__(
        self,
        on_add: Optional[Callable[[str], None]] = None,
        on_clear: Optional[Callable[[], None]] = None,
    ) -> None:
        self._entries: list[str] = []
        self._on_add = on_add
        self._on_clear = on_clear

    @property
    def entries(self) -> list[str]:
        return list(self._entries)

    def add(self, expr: str, result: str) -> None:
        entry = f"{expr} = {result}"
        self._entries.append(entry)
        if self._on_add:
            self._on_add(entry)

    def clear(self) -> None:
        self._entries.clear()
        if self._on_clear:
            self._on_clear()

    @staticmethod
    def split_entry(entry: str) -> Optional[tuple[str, str]]:
        """Return `(expression, result)` for a stored entry, or None."""
        if " = " not in entry:
            return None
        expr, result = entry.rsplit(" = ", 1)
        return expr, result
