"""Colour themes for SnapTranslate: light / dark / follow Windows, and accent
palettes (including the Windows accent colour)."""

import os
from collections import OrderedDict

IS_WIN = os.name == "nt"

# palette key -> (accent, second accent used in gradients)
PALETTES = OrderedDict([
    ("system", None),                      # Windows accent colour
    ("blue", ("#1a73e8", "#6a5cff")),
    ("purple", ("#7c4dff", "#d946ef")),
    ("teal", ("#00897b", "#06b6d4")),
    ("emerald", ("#16a34a", "#84cc16")),
    ("sunset", ("#f4511e", "#f59e0b")),
    ("rose", ("#e11d48", "#fb7185")),
    ("graphite", ("#475569", "#94a3b8")),
])
MODES = ("system", "light", "dark")
WINDOW_STYLES = ("aurora", "glass", "neon")


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    a, b = _hex(a), _hex(b)
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _lum(c):
    r, g, b = (v / 255 for v in _hex(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _reg_dword(path, name):
    if not IS_WIN:
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValueEx(k, name)[0]
    except Exception:
        return None


def system_dark():
    """True when Windows apps are set to dark mode."""
    v = _reg_dword(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                   "AppsUseLightTheme")
    return v == 0


def system_accent():
    """Windows accent colour as #rrggbb (None if unavailable)."""
    v = _reg_dword(r"Software\Microsoft\Windows\DWM", "AccentColor")
    if v is None:
        v = _reg_dword(r"Software\Microsoft\Windows\DWM", "ColorizationColor")
        if v is None:
            return None
        r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255       # ARGB
    else:
        r, g, b = v & 255, (v >> 8) & 255, (v >> 16) & 255      # ABGR
    return "#%02x%02x%02x" % (r, g, b)


def system_signature():
    """Changes whenever the Windows theme or accent changes."""
    return (system_dark(), system_accent())


def resolve(mode="system", palette="blue"):
    """All colours the interface needs, as a dict."""
    dark = system_dark() if mode == "system" else mode == "dark"
    pal = PALETTES.get(palette)
    if pal is None:                                   # follow Windows
        acc = system_accent() or "#1a73e8"
        # keep the accent readable with white text
        if _lum(acc) > 0.55:
            acc = _mix(acc, "#000000", 0.35)
        pal = (acc, _mix(acc, "#ffffff", 0.35) if _lum(acc) < 0.3 else _mix(acc, "#000000", 0.25))
    accent, accent2 = pal
    if dark:
        T = dict(bg=_mix("#141821", accent, 0.06), bg2="#0d1016", card="#1f2430",
                 card2="#1a1f29", text="#e8ecf3", muted="#9aa6b6", cap="#b9c3d1",
                 border="#323a49", field="#262c38", field_border="#3a4354",
                 face=_mix("#2a3140", accent, 0.15), hover=_mix("#262c38", accent, 0.25))
    else:
        T = dict(bg=_mix("#f4f7fc", accent, 0.04), bg2=_mix("#e2e9f5", accent, 0.12),
                 card="#ffffff", card2="#fbfcfe", text="#1f2d3d", muted="#5d6b7c",
                 cap="#5b6b7f", border="#d3deeb", field="#ffffff",
                 field_border="#c3d0e0", face=_mix("#f2f6fc", accent, 0.06),
                 hover=_mix("#ffffff", accent, 0.12))
    T.update(accent=accent, accent2=accent2, dark=dark,
             accent_soft=_mix(T["card"], accent, 0.16 if dark else 0.10),
             error="#ff6b5e" if dark else "#b3261e", ok="#4cc38a" if dark else "#1d6a35")
    return T
