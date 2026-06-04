"""Modern Tkinter calculator with safe expression evaluation.

`Calculator` is imported lazily so the pure-logic modules (`evaluator`,
`state`, `theme`, `layouts`) remain usable without Tkinter installed.
"""
from typing import TYPE_CHECKING, Any

from .theme import CATPPUCCIN_MOCHA, IOS, NORD, THEMES, Theme

if TYPE_CHECKING:
    from .app import Calculator

__all__ = ["Calculator", "Theme", "THEMES", "IOS", "CATPPUCCIN_MOCHA", "NORD"]


def __getattr__(name: str) -> Any:
    if name == "Calculator":
        from .app import Calculator as _Calculator
        return _Calculator
    raise AttributeError(f"module 'calculator' has no attribute {name!r}")
