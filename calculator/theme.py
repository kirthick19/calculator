"""Theme definitions and color helpers.

A `Theme` is an immutable dataclass holding every color the UI needs. Presets
are exposed as module-level constants and aggregated in `THEMES`. Adding a new
theme is a single dataclass instance.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "Theme",
    "IOS",
    "CATPPUCCIN_MOCHA",
    "NORD",
    "THEMES",
    "DEFAULT_THEME",
    "lighten",
    "text_color_for",
]


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    panel: str
    display_bg: str
    text: str
    subtle: str
    btn_num: str
    btn_op: str
    btn_func: str
    btn_eq: str
    btn_eq_hover: str
    btn_mem: str
    btn_del: str
    dark_text: str = "#000000"


IOS = Theme(
    name="iOS",
    bg="#000000",
    panel="#1c1c1e",
    display_bg="#000000",
    text="#ffffff",
    subtle="#86868b",
    btn_num="#333333",
    btn_op="#ff9500",
    btn_func="#a5a5a5",
    btn_eq="#ff9500",
    btn_eq_hover="#ffb04d",
    btn_mem="#5e5ce6",
    btn_del="#a5a5a5",
    dark_text="#000000",
)

CATPPUCCIN_MOCHA = Theme(
    name="Catppuccin Mocha",
    bg="#1e1e2e",
    panel="#181825",
    display_bg="#11111b",
    text="#cdd6f4",
    subtle="#7f849c",
    btn_num="#313244",
    btn_op="#45475a",
    btn_func="#89b4fa",
    btn_eq="#f9e2af",
    btn_eq_hover="#fcebbd",
    btn_mem="#cba6f7",
    btn_del="#f38ba8",
    dark_text="#1e1e2e",
)

NORD = Theme(
    name="Nord",
    bg="#2e3440",
    panel="#3b4252",
    display_bg="#242933",
    text="#eceff4",
    subtle="#7b8394",
    btn_num="#434c5e",
    btn_op="#4c566a",
    btn_func="#5e81ac",
    btn_eq="#88c0d0",
    btn_eq_hover="#a3d4e1",
    btn_mem="#b48ead",
    btn_del="#bf616a",
    dark_text="#2e3440",
)

THEMES: dict[str, Theme] = {t.name: t for t in (IOS, CATPPUCCIN_MOCHA, NORD)}
DEFAULT_THEME: Theme = IOS


def _parse_hex(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def lighten(hex_color: str, amount: float = 0.12) -> str:
    """Return `hex_color` blended toward white by `amount` (0..1)."""
    r, g, b = _parse_hex(hex_color)
    r = min(255, int(r + (255 - r) * amount))
    g = min(255, int(g + (255 - g) * amount))
    b = min(255, int(b + (255 - b) * amount))
    return f"#{r:02x}{g:02x}{b:02x}"


def text_color_for(bg_hex: str, light: str, dark: str) -> str:
    """Pick `light` or `dark` text for `bg_hex` based on luminance + saturation.

    Saturated colors (e.g. iOS orange) get `light` text even when their raw
    luminance is borderline, mirroring how vibrant brand colors read better
    with white on top.
    """
    r, g, b = _parse_hex(bg_hex)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    mx, mn = max(r, g, b), min(r, g, b)
    saturation = (mx - mn) / mx if mx > 0 else 0
    if saturation > 0.5 and luminance < 0.8:
        return light
    return dark if luminance > 0.6 else light
