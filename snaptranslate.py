"""SnapTranslate - box any text on screen and read it in your language.

Pick the From/To languages, press the hotkey (Ctrl+Alt+T by default), drag a
box around some text, and the translation is drawn right over the original.
"""

import ctypes
import gc
import json
import os
import queue
import sys
import threading
import time
import traceback
import webbrowser
from collections import deque

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"

if IS_WIN:                      # real pixels everywhere (must precede Tk)
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

import tkinter as tk
import tkinter.font
from tkinter import ttk, messagebox

from PIL import Image, ImageTk
import mss
from pynput import keyboard

import core
import ui3d
import theme
import i18n
from i18n import _, lang_name

APP = "SnapTranslate"
VERSION = "2.3.0"
AUTHOR = "David Wu, M.D."
CONTACT = "medavid16@hotmail.com"
DONATE_URL = "https://paypal.me/medavid16"

CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"),
                          APP) if IS_WIN else os.path.join(
    os.path.expanduser("~"), ".config", APP)
SETTINGS_PATH = os.path.join(CONFIG_DIR, "settings.json")


def _package_family():
    """Package family name when running as a Microsoft Store (MSIX) app, else ""."""
    if not IS_WIN:
        return ""
    try:
        import ctypes
        n = ctypes.c_uint32(256)
        buf = ctypes.create_unicode_buffer(256)
        if ctypes.windll.kernel32.GetCurrentPackageFamilyName(ctypes.byref(n), buf) == 0:
            return buf.value
    except Exception:
        pass
    return ""


PACKAGE_FAMILY = _package_family()
IS_STORE = bool(PACKAGE_FAMILY)


def _visible_config_dir():
    """The settings folder as File Explorer sees it.

    A Store app's AppData writes are redirected to the package's own folder, so
    Explorer (which runs outside the package) needs that real path."""
    if IS_STORE:
        real = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Packages",
                            PACKAGE_FAMILY, "LocalCache", "Roaming", APP)
        if os.path.isdir(real):
            return real
    return CONFIG_DIR
LOG_PATH = os.path.join(CONFIG_DIR, "error_log.txt")

BG = "#eaf3fd"
CARD = "#ffffff"
ACCENT = "#1a73e8"
ACCENT_DARK = "#155ab6"
FG_MUTED = "#4a5a6a"
UI_FONT = "Segoe UI" if IS_WIN else ("Helvetica Neue" if IS_MAC else "DejaVu Sans")
_CJK_UI_FONTS = {"zh-CN": "Microsoft YaHei UI", "zh-TW": "Microsoft JhengHei UI",
                 "ja": "Yu Gothic UI", "ko": "Malgun Gothic"}


def uif():
    """Interface font for the current interface language."""
    if IS_WIN:
        return _CJK_UI_FONTS.get(i18n.language(), "Segoe UI")
    return UI_FONT

# label -> (pynput combo, Windows modifiers, Windows virtual-key)
MOD_ALT, MOD_CTRL, MOD_SHIFT, MOD_NOREPEAT = 1, 2, 4, 0x4000
HOTKEYS = {
    "Ctrl + Alt + T": ("<ctrl>+<alt>+t", MOD_CTRL | MOD_ALT, ord("T")),
    "Ctrl + Shift + T": ("<ctrl>+<shift>+t", MOD_CTRL | MOD_SHIFT, ord("T")),
    "Ctrl + Shift + X": ("<ctrl>+<shift>+x", MOD_CTRL | MOD_SHIFT, ord("X")),
    "Alt + Q": ("<alt>+q", MOD_ALT, ord("Q")),
    "F8": ("<f8>", 0, 0x77),
    "F9": ("<f9>", 0, 0x78),
}
REPEAT_HOTKEYS = {
    "Ctrl + Alt + R": ("<ctrl>+<alt>+r", MOD_CTRL | MOD_ALT, ord("R")),
    "Ctrl + Shift + R": ("<ctrl>+<shift>+r", MOD_CTRL | MOD_SHIFT, ord("R")),
    "Alt + W": ("<alt>+w", MOD_ALT, ord("W")),
    "F10": ("<f10>", 0, 0x79),
    "Off": None,
}
SIZES = [("size.small", 0.85), ("size.normal", 1.0), ("size.large", 1.2),
         ("size.xlarge", 1.45)]
ZOOMS = [1.5, 2, 3, 4]
DEFAULTS = {
    "src": "Spanish", "dst": "English",
    "hotkey": "Ctrl + Alt + T", "repeat_hotkey": "Ctrl + Alt + R",
    "hotkeys_on": True, "display": "overlay", "style": "match", "scale": 1.0,
    "topmost": False, "autostart": False, "geometry": None, "v": 2,
    "ui_lang": None, "bold": False, "zoom": 2,
    "tstyle": "natural", "engine": "google", "ai_key": "",
    "ui_style": "aurora", "mode": "system", "palette": "blue",
}
DISPLAYS = ("overlay", "side", "stacked", "original", "card")


def _mss():
    return (getattr(mss, "MSS", None) or mss.mss)()


def log_error(text):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text.rstrip() + "\n\n")
    except Exception:
        pass


def geo(x, y, w=None, h=None):
    """Tk geometry string. Negative positions must be written '+-N': a plain
    '-N' means 'N pixels from the right/bottom edge' (monitors left of or
    above the primary have negative coordinates)."""
    size = f"{int(w)}x{int(h)}" if w is not None else ""
    return f"{size}+{int(x)}+{int(y)}"


def err_text(e):
    """Interface-language text for a translation error (or a plain string)."""
    if isinstance(e, core.TranslateError):
        return _("err." + e.code, **e.fmt)
    return str(e)


def protect(text):
    """Encrypt a secret for the settings file (Windows: tied to this Windows
    account with DPAPI; elsewhere only obscured)."""
    import base64
    if not text:
        return ""
    data = text.encode("utf-8")
    if IS_WIN:
        try:
            from ctypes import wintypes

            class BLOB(ctypes.Structure):
                _fields_ = [("cbData", wintypes.DWORD),
                            ("pbData", ctypes.POINTER(ctypes.c_char))]
            buf = ctypes.create_string_buffer(data, len(data))
            inp, out = BLOB(len(data), buf), BLOB()
            if ctypes.windll.crypt32.CryptProtectData(
                    ctypes.byref(inp), None, None, None, None, 0x1, ctypes.byref(out)):
                enc = ctypes.string_at(out.pbData, out.cbData)
                ctypes.windll.kernel32.LocalFree(out.pbData)
                return "dpapi:" + base64.b64encode(enc).decode()
        except Exception:
            pass
    return "b64:" + base64.b64encode(data).decode()


def unprotect(value):
    import base64
    if not value:
        return ""
    try:
        kind, b = value.split(":", 1)
        raw = base64.b64decode(b)
        if kind == "b64":
            return raw.decode("utf-8")
        if kind == "dpapi" and IS_WIN:
            from ctypes import wintypes

            class BLOB(ctypes.Structure):
                _fields_ = [("cbData", wintypes.DWORD),
                            ("pbData", ctypes.POINTER(ctypes.c_char))]
            buf = ctypes.create_string_buffer(raw, len(raw))
            inp, out = BLOB(len(raw), buf), BLOB()
            if ctypes.windll.crypt32.CryptUnprotectData(
                    ctypes.byref(inp), None, None, None, None, 0x1, ctypes.byref(out)):
                dec = ctypes.string_at(out.pbData, out.cbData)
                ctypes.windll.kernel32.LocalFree(out.pbData)
                return dec.decode("utf-8")
    except Exception:
        pass
    return ""


def release_memory():
    """Free the big screenshot buffers promptly after each capture."""
    gc.collect()
    if sys.platform.startswith("linux"):
        try:
            ctypes.CDLL("libc.so.6").malloc_trim(0)
        except Exception:
            pass


def resource(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


# =========================================================================== #
# Small widgets
# =========================================================================== #
class Toast:
    """Short message in a rounded bubble near a point; disappears on its own or on click."""
    KEY = "#010101"

    def __init__(self, root, msg, x, y, ms=2600, kind="info", mon=None):
        self.root, self.kind = root, kind
        self.t = t = tk.Toplevel(root)
        t.overrideredirect(True)
        t.attributes("-topmost", True)
        self.bg = {"info": "#2a2e34", "error": "#a8261d", "ok": "#1d6a35"}[kind]
        try:
            t.attributes("-transparentcolor", self.KEY)
            t.configure(bg=self.KEY)
            self.round = True
        except tk.TclError:
            self.round = False
        self.cv = tk.Canvas(t, highlightthickness=0, bd=0,
                            bg=self.KEY if self.round else self.bg)
        self.cv.pack()
        self.txt = self.cv.create_text(0, 0, text=msg, fill="white", anchor="nw",
                                       width=460, font=(uif(), 10))
        self.bgi = self.cv.create_image(0, 0, anchor="nw")
        self.cv.tag_lower(self.bgi)
        self._layout()
        t.update_idletasks()
        if mon and IS_WIN:                 # keep it on the monitor it belongs to
            x = min(max(mon["left"], x), mon["left"] + mon["width"] - t.winfo_reqwidth())
            y = min(max(mon["top"], y), mon["top"] + mon["height"] - t.winfo_reqheight())
        elif not IS_WIN:
            x, y = max(0, x), max(0, y)
        t.geometry(geo(x, y))
        self.cv.bind("<Button-1>", lambda e: self.close())
        self._job = t.after(ms, self.close) if ms else None

    def _layout(self):
        x0, y0, x1, y1 = self.cv.bbox(self.txt)
        px, py = 14, 8
        w, h = x1 - x0 + 2 * px, y1 - y0 + 2 * py
        self.cv.coords(self.txt, px, py)
        self.cv.configure(width=w, height=h)
        if self.round:
            top = ui3d.shade(self.bg, 0.14)
            self._img = ImageTk.PhotoImage(ui3d.pill(
                w, h, top, ui3d.shade(self.bg, -0.12), self.KEY,
                radius=min(h // 2, 14), border=ui3d.shade(self.bg, 0.25)))
            self.cv.itemconfigure(self.bgi, image=self._img)

    def set(self, msg):
        try:
            self.cv.itemconfigure(self.txt, text=msg)
            self._layout()
        except tk.TclError:
            pass

    def close(self):
        try:
            self.t.destroy()
        except tk.TclError:
            pass


class BarButton:
    """Text button drawn on the overlay's toolbar canvas (hover chip, click)."""

    def __init__(self, bar, text, command):
        self.bar, self._cmd = bar, command
        self.hover = self.active = False
        cv = bar.cv
        self.img_id = cv.create_image(0, 0, anchor="nw")
        self.text_id = cv.create_text(0, 0, text=text, fill="white", anchor="w",
                                      font=(uif(), 9))
        for i in (self.text_id, self.img_id):
            cv.tag_bind(i, "<Enter>", lambda e: self._hover(True))
            cv.tag_bind(i, "<Leave>", lambda e: self._hover(False))
            cv.tag_bind(i, "<Button-1>", lambda e: self._cmd())
        self.imgs = {}

    def width(self):
        x0, _y0, x1, _y1 = self.bar.cv.bbox(self.text_id)
        return x1 - x0

    def place(self, x, y, w, h, bg_img):
        cv = self.bar.cv
        cv.coords(self.text_id, x + (w - self.width()) / 2, y + h / 2)
        cv.coords(self.img_id, x, y)
        plain = bg_img.crop((x, y, x + w, y + h))
        self.imgs = {"plain": ImageTk.PhotoImage(plain)}
        for name, color in (("hover", "#646b79"), ("active", ACCENT)):
            chip = ui3d.chip_rgba(w, h, color)
            self.imgs[name] = ImageTk.PhotoImage(ui3d.on_bg(chip, bg_img, (x, y)))
        self._paint()

    def _paint(self):
        state = "active" if self.active else ("hover" if self.hover else "plain")
        try:
            self.bar.cv.itemconfigure(self.img_id, image=self.imgs[state])
        except (tk.TclError, KeyError):
            pass

    def _hover(self, on):
        self.hover = on
        self._paint()
        try:
            self.bar.cv.configure(cursor="hand2" if on else "")
        except tk.TclError:
            pass

    def set_active(self, on):
        self.active = on
        self._paint()

    def cget(self, key):
        return self.bar.cv.itemcget(self.text_id, key)

    def configure(self, text):
        self.bar.cv.itemconfigure(self.text_id, text=text)
        self.bar.layout()


class Toolbar:
    """Rounded, glossy toolbar shown next to an overlay."""
    KEY = "#010101"

    def __init__(self, root, on_escape):
        self.win = b = tk.Toplevel(root)
        b.overrideredirect(True)
        b.attributes("-topmost", True)
        b.bind("<Escape>", lambda e: on_escape())
        self.top, self.bot = "#41464f", "#1c1f23"
        try:
            b.attributes("-transparentcolor", self.KEY)
            b.configure(bg=self.KEY)
            bg = self.KEY
        except tk.TclError:
            bg = "#2e3238"
        self.key = bg
        self.cv = tk.Canvas(b, highlightthickness=0, bd=0, bg=bg)
        self.cv.pack()
        self.bg_id = self.cv.create_image(0, 0, anchor="nw")
        self.buttons = []

    def add(self, text, command):
        btn = BarButton(self, text, command)
        self.buttons.append(btn)
        return btn

    def layout(self):
        k = max(1.0, self.win.winfo_fpixels("1i") / 96.0)
        h, pad, gap, bpad = round(34 * k), round(5 * k), round(2 * k), round(10 * k)
        widths = [b.width() + 2 * bpad for b in self.buttons]
        w = sum(widths) + gap * (len(widths) - 1) + 2 * pad + round(4 * k)
        img = ui3d.pill(w, h, self.top, self.bot, self.key, radius=h // 2)
        x = pad + round(2 * k)
        for b, bw in zip(self.buttons, widths):
            b.place(x, pad, bw, h - 2 * pad, img)
            x += bw + gap
        self._img = ImageTk.PhotoImage(img)
        self.cv.itemconfigure(self.bg_id, image=self._img)
        self.cv.tag_lower(self.bg_id)
        self.cv.configure(width=w, height=h)

    # Toplevel-like helpers used by Overlay
    def __getattr__(self, name):
        return getattr(self.win, name)


# =========================================================================== #
# Region selector
# =========================================================================== #
class Selector:
    """Frozen, dimmed screenshot of one monitor; drag a box to choose text."""

    def __init__(self, app, img, mon):
        self.app, self.img, self.mon = app, img, mon
        root = app.root
        if IS_WIN:
            tw, th = mon["width"], mon["height"]
        else:
            tw, th = root.winfo_screenwidth(), root.winfo_screenheight()
        self.scale = img.width / tw
        self.disp = img if abs(self.scale - 1) < 0.01 else img.resize((tw, th))
        dim = self.disp.point(lambda v: int(v * 0.5))
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.geometry(geo(mon["left"] if IS_WIN else 0, mon["top"] if IS_WIN else 0,
                       tw, th))
        if IS_MAC:
            w.attributes("-fullscreen", True)
        cv = self.cv = tk.Canvas(w, width=tw, height=th, highlightthickness=0,
                                 cursor="crosshair", bd=0)
        cv.pack()
        self._dim = ImageTk.PhotoImage(dim)
        cv.create_image(0, 0, image=self._dim, anchor="nw")
        msg = _("selector.hint")
        tid = cv.create_text(tw // 2, 34, text=msg, fill="white",
                             font=(uif(), 13, "bold"))
        bx = cv.bbox(tid)
        pw, ph = bx[2] - bx[0] + 44, bx[3] - bx[1] + 20
        px0, py0 = tw // 2 - pw // 2, 34 - ph // 2
        self._hint = ImageTk.PhotoImage(ui3d.on_bg(
            ui3d.pill_rgba(pw, ph, "#3d434c", "#1b1e22", border="#5a616c"),
            dim, (px0, py0)))
        cv.create_image(px0, py0, image=self._hint, anchor="nw")
        cv.tag_raise(tid)
        del dim
        self.start = self.cur = None
        self._crop = None
        self._pending = False
        cv.bind("<ButtonPress-1>", self._down)
        cv.bind("<B1-Motion>", self._move)
        cv.bind("<ButtonRelease-1>", self._up)
        cv.bind("<Button-3>", lambda e: self.cancel())
        w.bind("<Escape>", lambda e: self.cancel())
        w.after(20, self._focus)

    def _focus(self):
        try:
            self.win.lift()
            self.win.focus_force()
        except tk.TclError:
            pass

    def _rect(self):
        (x0, y0), (x1, y1) = self.start, self.cur
        return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)

    def _down(self, e):
        self.start = self.cur = (e.x, e.y)

    def _move(self, e):
        if not self.start:
            return
        self.cur = (e.x, e.y)
        if not self._pending:                      # coalesce motion events
            self._pending = True
            self.win.after(12, self._draw)

    def _draw(self):
        self._pending = False
        if not self.start:
            return
        cv = self.cv
        x0, y0, x1, y1 = self._rect()
        cv.delete("sel")
        if x1 - x0 > 1 and y1 - y0 > 1:
            self._crop = ImageTk.PhotoImage(self.disp.crop((x0, y0, x1, y1)))
            cv.create_image(x0, y0, image=self._crop, anchor="nw", tags="sel")
        cv.create_rectangle(x0, y0, x1, y1, outline=ACCENT, width=2, tags="sel")
        L = min(18, (x1 - x0) // 3, (y1 - y0) // 3)
        if L >= 6:                                     # corner brackets
            for (cx, cy, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1),
                                     (x0, y1, 1, -1), (x1, y1, -1, -1)):
                cv.create_line(cx, cy, cx + dx * L, cy, fill="white", width=4,
                               capstyle="round", tags="sel")
                cv.create_line(cx, cy, cx, cy + dy * L, fill="white", width=4,
                               capstyle="round", tags="sel")
        label = f"{int((x1 - x0) * self.scale)} × {int((y1 - y0) * self.scale)}"
        ty = y1 + 14 if y1 + 28 < int(cv["height"]) else y0 - 14
        t = cv.create_text(x0 + 4, ty, text=label, anchor="w", fill="white",
                           font=(uif(), 9), tags="sel")
        b = cv.bbox(t)
        r = cv.create_rectangle(b[0] - 4, b[1] - 2, b[2] + 4, b[3] + 2,
                                fill=ACCENT, outline="", tags="sel")
        cv.tag_raise(t, r)

    def _up(self, e):
        if not self.start:
            return
        self.cur = (e.x, e.y)
        x0, y0, x1, y1 = self._rect()
        s = self.scale
        img, mon = self.img, self.mon
        self.close()
        if x1 - x0 < 6 or y1 - y0 < 6:
            self.app.capture_done(cancelled=True)
            return
        box = (int(x0 * s), int(y0 * s), int(x1 * s), int(y1 * s))
        self.app.region_chosen(img, mon, box, s)

    def cancel(self):
        self.close()
        self.app.capture_done(cancelled=True)

    def close(self):
        try:
            self.cv.delete("all")
            self.win.destroy()
        except tk.TclError:
            pass
        self._dim = self._crop = None          # free the big images now
        self.img = self.disp = None
        if self.app.selector is self:
            self.app.selector = None


# =========================================================================== #
# Results
# =========================================================================== #
class Job:
    """One capture: the area, the OCR/translation result and render state."""

    def __init__(self, ext, off, region_size, mon, ext_origin, scale, src, dst):
        self.ext = ext                    # RGB image around the region
        self.off = off                    # region position inside ext
        self.region_size = region_size
        self.mon = mon
        self.ext_origin = ext_origin      # absolute physical position of ext
        self.scale = scale                # physical px per Tk px
        self.src, self.dst = src, dst
        self.items, self.error = [], None
        self.rendered = None
        self.rendered_region = None
        self.bbox = None
        self.t0 = time.time()
        self.elapsed = 0.0

    @property
    def dst_code(self):
        return core.LANGUAGES[self.dst][1]

    def translated_count(self):
        return sum(1 for i in self.items if i.translation and not i.skip)


class Overlay:
    """Translation drawn over the original, plus a small toolbar."""

    def __init__(self, app, job, view=None):
        self.app, self.job = app, job
        self.view = view or app.s["display"]
        if self.view not in ("overlay", "side", "stacked", "original"):
            self.view = "overlay"
        self.showing_original = self.view == "original"
        self.win = self.bar = None
        self._img = self._orig = None
        self.mag = None
        self._build()

    def _window_box(self):
        j = self.job
        ox, oy = j.off
        rw, rh = j.region_size
        x0, y0, x1, y1 = ox, oy, ox + rw, oy + rh
        if j.bbox:
            bx = j.bbox
            x0, y0 = min(x0, bx[0]), min(y0, bx[1])
            x1, y1 = max(x1, bx[2]), max(y1, bx[3])
        return (max(0, x0), max(0, y0), min(j.ext.width, x1), min(j.ext.height, y1))

    def _photo(self, img, box):
        crop = img.crop(box)
        s = self.job.scale
        if abs(s - 1) > 0.01:
            crop = crop.resize((max(1, round(crop.width / s)),
                                max(1, round(crop.height / s))), Image.LANCZOS)
        return ImageTk.PhotoImage(crop)

    def _place(self, X, Y, W, H, CW=None, CH=None):
        """Window position for the current view. Side-by-side and stacked put the
        translated copy next to the original (which stays visible)."""
        if self.view not in ("side", "stacked"):
            return X, Y, 0
        j, s, gap, b = self.job, self.job.scale, 10, 2
        m = j.mon
        if IS_WIN:
            L, T = m["left"] / s, m["top"] / s
            R, B = L + m["width"] / s, T + m["height"] / s
        else:
            L, T, R, B = 0, 0, m["width"] / s, m["height"] / s
        # W x H: the original area; CW x CH: the translated copy
        CW, CH = CW or W, CH or H
        WW, HH = CW + 2 * b, CH + 2 * b
        if self.view == "side":
            if X + W + gap + WW <= R:
                nx = X + W + gap
            elif X - gap - WW >= L:
                nx = X - gap - WW
            else:
                return None
            ny = min(max(T, Y - b), B - HH)
        else:
            if Y + H + gap + HH <= B:
                ny = Y + H + gap
            elif Y - gap - HH >= T:
                ny = Y - gap - HH
            else:
                return None
            nx = min(max(L, X - b), R - WW)
        return round(nx), round(ny), b

    def _source(self):
        """(image, crop box, box in ext coordinates) for the current view.
        Side-by-side and stacked copies keep the translation inside the
        area's own size, so the copy matches the original block for block."""
        j = self.job
        if self.view in ("side", "stacked"):
            ox, oy = j.off
            rw, rh = j.region_size
            img = self.app.region_render(j)
            return img, (0, 0, img.width, img.height), (ox, oy, ox + rw, oy + rh)
        box = self._window_box()
        return j.rendered, box, box

    def _build(self):
        j, root = self.job, self.app.root
        s = j.scale
        img, crop, box = self._source()
        X = round((j.ext_origin[0] + box[0]) / s)
        Y = round((j.ext_origin[1] + box[1]) / s)
        pos = self._place(X, Y, round((box[2] - box[0]) / s), round((box[3] - box[1]) / s),
                          round((crop[2] - crop[0]) / s), round((crop[3] - crop[1]) / s))
        if pos is None:                       # no room on this screen
            Toast(root, _("toast.view_nofit"), X, Y - 36, ms=2600, mon=j.mon)
            self.view = "overlay"
            img, crop, box = self._source()
            X = round((j.ext_origin[0] + box[0]) / s)
            Y = round((j.ext_origin[1] + box[1]) / s)
            pos = (X, Y, 0)
        self.box = box
        w = self.win = tk.Toplevel(root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        self._img = self._photo(img, crop)
        W, H = self._img.width(), self._img.height()
        X, Y, b = pos
        w.configure(bg=ACCENT)
        w.geometry(geo(X, Y, W + 2 * b, H + 2 * b))
        cv = self.cv = tk.Canvas(w, width=W, height=H, highlightthickness=0, bd=0,
                                 cursor="hand2")
        cv.pack(padx=b, pady=b)
        if self.showing_original:
            self._orig = self._photo(j.ext, box)
        self.item = cv.create_image(0, 0, anchor="nw",
                                    image=self._orig if self.showing_original
                                    else self._img)
        cv.bind("<Button-1>", lambda e: self.close())
        cv.bind("<ButtonPress-3>", lambda e: self.peek(True))
        cv.bind("<ButtonRelease-3>", lambda e: self.peek(False))
        cv.bind("<Control-MouseWheel>",
                lambda e: self.resize(1 if e.delta > 0 else -1))
        cv.bind("<MouseWheel>", self._wheel)
        cv.bind("<Motion>", lambda e: self.mag and self.mag.move(e.x, e.y))
        w.bind("<Escape>", lambda e: self.close())
        for k in ("m", "M"):
            w.bind(k, lambda e: self.toggle_magnifier())
        w.bind("<Control-c>", lambda e: self.copy())
        w.bind("<Control-plus>", lambda e: self.resize(1))
        w.bind("<Control-equal>", lambda e: self.resize(1))
        w.bind("<Control-minus>", lambda e: self.resize(-1))
        self._toolbar(X, Y, W + 2 * b, H + 2 * b)
        w.after(30, lambda: self._safe(w.focus_force))

    def _toolbar(self, X, Y, W, H):
        tb = Toolbar(self.app.root, self.close)
        b = self.bar = tb.win
        self.toolbar = tb
        tb.add("A−", lambda: self.resize(-1))
        tb.add("A+", lambda: self.resize(1))
        self.btn_mag = tb.add(_("bar.magnify"), self.toggle_magnifier)
        self.btn_orig = tb.add(_("bar.translation") if self.showing_original
                               else _("bar.original"), self.toggle_original)
        self.btn_view = tb.add(_("bar.view") + " ▾", self.view_menu)
        tb.add(_("bar.copy"), self.copy)
        tb.add("✕", self.close)
        tb.layout()
        for k in ("m", "M"):
            b.bind(k, lambda e: self.toggle_magnifier())
        b.update_idletasks()
        bw, bh = b.winfo_reqwidth(), b.winfo_reqheight()
        mon = self.job.mon
        s = self.job.scale
        top_limit = round(mon["top"] / s) if IS_WIN else 0
        by = Y - bh - 4 if Y - bh - 4 >= top_limit else Y + H + 4
        bx = max(round(mon["left"] / s) if IS_WIN else 0, X + W - bw)
        b.geometry(geo(bx, by))

    def _safe(self, fn):
        try:
            fn()
        except tk.TclError:
            pass

    def view_menu(self):
        """Pick how the translation is shown (remembered for next time)."""
        m = tk.Menu(self.app.root, tearoff=0)
        v = tk.StringVar(value=self.view)
        for key in DISPLAYS:
            m.add_radiobutton(label=_("show." + key), variable=v, value=key,
                              command=lambda k=key: self.app.after_idle_view(k))
        try:
            x0, y0, x1, y1 = self.toolbar.cv.bbox(self.btn_view.text_id)
            m.tk_popup(self.bar.winfo_rootx() + x0, self.bar.winfo_rooty() + y1 + 6)
        finally:
            m.grab_release()

    def peek(self, on):
        if self.showing_original:
            return
        self._show(on)

    def _show(self, original):
        if original and self._orig is None:
            self._orig = self._photo(self.job.ext, self.box)
        self.cv.itemconfigure(self.item, image=self._orig if original else self._img)

    def toggle_original(self):
        self.showing_original = not self.showing_original
        self._show(self.showing_original)
        self.btn_orig.configure(text=_("bar.translation") if self.showing_original
                                else _("bar.original"))
        if self.mag:
            self.mag.refresh()

    def resize(self, step):
        a = self.app
        idx = min(range(len(SIZES)), key=lambda i: abs(SIZES[i][1] - a.s["scale"]))
        idx = max(0, min(len(SIZES) - 1, idx + step))
        if SIZES[idx][1] == a.s["scale"]:
            return
        a.set_scale(SIZES[idx][1])
        a.rerender(self.job)
        self.close(keep_job=True)
        a.show_job(self.job)

    def copy(self):
        self.app.copy_text(core.plain_text(self.job.items))
        if self.win:
            Toast(self.app.root, _("toast.copied_tr"), self.win.winfo_rootx(),
                  self.win.winfo_rooty() - 34, ms=1100, kind="ok", mon=self.job.mon)

    def toggle_magnifier(self):
        if self.mag:
            self.mag.close()
        elif self.win:
            self.mag = Magnifier(self)
        try:
            self.btn_mag.set_active(bool(self.mag))
        except tk.TclError:
            pass

    def _wheel(self, e):
        if self.mag:
            self.mag.zoom_step(1 if e.delta > 0 else -1)

    def close(self, keep_job=False):
        if self.mag:
            self.mag.close()
        for w in (self.bar, self.win):
            if w is not None:
                try:
                    w.destroy()
                except tk.TclError:
                    pass
        self.bar = self.win = None
        self._img = self._orig = None
        if self in self.app.overlays:
            self.app.overlays.remove(self)
        if not keep_job:
            self.job.rendered = self.job.rendered_region = None


class Magnifier:
    """Lens that follows the mouse over a translation. The text inside is
    re-drawn at the magnified size, so it stays sharp (not a blurry zoom)."""
    W, H = 460, 180
    MAX_PIXELS = 12_000_000            # memory cap for the magnified render

    def __init__(self, ov):
        self.ov, self.app = ov, ov.app
        self.big = self.photo = None
        self.pos = None
        self._pending = False
        bx = ov.box
        area = max(1, (bx[2] - bx[0]) * (bx[3] - bx[1]))
        self.levels = [z for z in ZOOMS if area * z * z <= self.MAX_PIXELS] or [1.5]
        want = self.app.s.get("zoom", 2)
        self.z = min(self.levels, key=lambda z: abs(z - want))
        w = self.win = tk.Toplevel(self.app.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        frame = tk.Frame(w, bg=ACCENT, padx=2, pady=2)
        frame.pack()
        self.cv = tk.Canvas(frame, width=self.W, height=self.H, highlightthickness=0,
                            bd=0, bg="black")
        self.cv.pack()
        self.label = tk.Label(frame, bg=ACCENT, fg="white", font=(uif(), 9),
                              wraplength=self.W)
        self.label.pack(fill="x")
        self.item = self.cv.create_image(0, 0, anchor="nw")
        self.refresh()
        ov.cv.update_idletasks()
        self.move(ov.cv.winfo_width() // 2, ov.cv.winfo_height() // 2)

    def refresh(self):
        """(Re)draw the magnified image for the current zoom / view."""
        j, s = self.ov.job, self.app.s
        self.big = None
        bx = self.ov.box
        if self.ov.showing_original:
            self.big = j.ext.crop(bx).resize(
                (round((bx[2] - bx[0]) * self.z), round((bx[3] - bx[1]) * self.z)),
                Image.BICUBIC)
        else:
            self.big = core.render_zoom(j.ext, j.items, j.off, j.dst_code, s["style"],
                                        s["scale"], s["bold"], self.z, bx)
        self.label.configure(text=_("mag.hint", z=f"{self.z:g}"))
        if self.pos:
            self._draw()

    def zoom_step(self, step):
        i = self.levels.index(self.z) if self.z in self.levels else 0
        i = max(0, min(len(self.levels) - 1, i + step))
        if self.levels[i] != self.z:
            self.z = self.levels[i]
            self.app.s["zoom"] = self.z
            self.app.save()
            self.refresh()

    def move(self, x, y):
        self.pos = (x, y)
        if not self._pending:                 # at most ~60 updates a second
            self._pending = True
            self.win.after(15, self._draw)

    def _draw(self):
        self._pending = False
        if self.big is None or self.pos is None:
            return
        ov, j = self.ov, self.ov.job
        s = j.scale
        x, y = self.pos
        z = self.z
        # Lens fits the content: never taller/wider than the magnified image,
        # so a single line shows no empty filler.
        lw_px = min(round(self.W * s), self.big.width)
        lh_px = min(round(self.H * s), self.big.height)
        vw, vh = max(1, round(lw_px / s)), max(1, round(lh_px / s))
        if (vw, vh) != (int(self.cv["width"]), int(self.cv["height"])):
            self.cv.configure(width=vw, height=vh)
        cx, cy = x * s * z, y * s * z
        left = int(min(max(0, cx - lw_px / 2), max(0, self.big.width - lw_px)))
        top = int(min(max(0, cy - lh_px / 2), max(0, self.big.height - lh_px)))
        crop = self.big.crop((left, top, left + lw_px, top + lh_px))
        if abs(s - 1) > 0.01:
            crop = crop.resize((vw, vh), Image.LANCZOS)
        self.photo = ImageTk.PhotoImage(crop)
        self.cv.itemconfigure(self.item, image=self.photo)
        # place the lens above the pointer (below if no room), on its monitor
        mx, my = ov.win.winfo_rootx() + x, ov.win.winfo_rooty() + y
        self.win.update_idletasks()
        lw, lh = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        mon = j.mon
        if IS_WIN:
            ml, mt = mon["left"] / s, mon["top"] / s
            mr, mb = ml + mon["width"] / s, mt + mon["height"] / s
        else:
            ml, mt, mr, mb = 0, 0, self.win.winfo_screenwidth(), \
                self.win.winfo_screenheight()
        lx = min(max(ml, mx - lw / 2), mr - lw)
        ly = my - lh - 28
        if ly < mt:
            ly = min(my + 28, mb - lh)
        self.win.geometry(geo(lx, ly))

    def close(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        self.big = self.photo = None
        if self.ov.mag is self:
            self.ov.mag = None


class Card:
    """Translation shown as clean, selectable text in a small window."""

    def __init__(self, app, job):
        self.app, self.job = app, job
        self.showing_original = False
        root = app.root
        w = self.win = tk.Toplevel(root)
        w.title(f"{lang_name(job.src)} → {lang_name(job.dst)}")
        w.attributes("-topmost", True)
        if IS_WIN:
            w.attributes("-toolwindow", True)
        w.configure(bg=CARD)
        size = self.size = max(10, round(11 * app.s["scale"]))
        fam = {"zh-CN": "Microsoft YaHei UI", "zh-TW": "Microsoft JhengHei UI",
               "ja": "Yu Gothic UI", "ko": "Malgun Gothic"}.get(job.dst_code, UI_FONT) \
            if IS_WIN else UI_FONT
        self.text = tk.Text(w, wrap="word", font=(fam, size), bd=0, padx=14, pady=12,
                            bg=CARD, fg=app.T["text"], insertbackground=app.T["text"],
                            selectbackground=ACCENT, relief="flat", height=1,
                            highlightthickness=0, insertwidth=0)
        bar = tk.Frame(w, bg=BG)
        bar.pack(side="bottom", fill="x")
        self.text.pack(fill="both", expand=True)
        self.btn_orig = ttk.Button(bar, text=_("card.show_original"),
                                   command=self.toggle)
        for t, c in ((_("card.close"), self.close), (_("bar.copy"), self.copy)):
            ttk.Button(bar, text=t, command=c).pack(side="right", padx=4, pady=6)
        self.btn_orig.pack(side="left", padx=8, pady=6)
        for t, st in (("A−", -1), ("A+", 1)):
            ttk.Button(bar, text=t, width=3,
                       command=lambda st=st: self.zoom(st)).pack(side="left", padx=2)
        self.text.bind("<Control-MouseWheel>",
                       lambda e: self.zoom(1 if e.delta > 0 else -1))
        self._fill()
        s = job.scale
        rw = job.region_size[0] / s
        width = int(max(340, min(680, rw)))
        self.text.configure(width=1)
        w.update_idletasks()
        lines = self._lines(width)
        height = min(460, max(90, lines * (size * 2 + 2) + 30))
        mon = job.mon
        ax = (job.ext_origin[0] + job.off[0]) / s
        ay = (job.ext_origin[1] + job.off[1] + job.region_size[1]) / s
        if IS_WIN:
            mon_top, mon_bottom = mon["top"] / s, (mon["top"] + mon["height"]) / s
            mon_left, mon_right = mon["left"] / s, (mon["left"] + mon["width"]) / s
        else:
            mon_top, mon_bottom = 0, root.winfo_screenheight()
            mon_left, mon_right = 0, root.winfo_screenwidth()
        y = ay + 8
        if y + height + 60 > mon_bottom:
            y = max(mon_top, (job.ext_origin[1] + job.off[1]) / s - height - 50)
        ax = min(max(mon_left, ax), mon_right - width)
        w.geometry(geo(ax, y, width, height + 44))
        w.bind("<Escape>", lambda e: self.close())
        w.protocol("WM_DELETE_WINDOW", self.close)
        w.after(30, lambda: w.focus_force())

    def _lines(self, width):
        f = tk.font.Font(font=self.text["font"])
        n = 0
        avail = width - 30
        for para in self.text.get("1.0", "end").split("\n"):
            n += max(1, int(f.measure(para) / max(1, avail)) + 1)
        return n

    def _fill(self):
        t = core.plain_text(self.job.items, use_translation=not self.showing_original)
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", t)
        self.text.configure(state="disabled")

    def toggle(self):
        self.showing_original = not self.showing_original
        self.btn_orig.configure(text=_("card.show_translation") if self.showing_original
                                else _("card.show_original"))
        self._fill()

    def zoom(self, step):
        """Bigger / smaller text in the card (10 - 40 pt)."""
        self.size = max(10, min(40, self.size + 2 * step))
        f = tkinter.font.Font(font=self.text["font"])
        self.text.configure(font=(f.actual("family"), self.size))

    def copy(self):
        self.app.copy_text(core.plain_text(
            self.job.items, use_translation=not self.showing_original))
        Toast(self.app.root, _("toast.copied"), self.win.winfo_rootx() + 10,
              self.win.winfo_rooty() - 34, ms=1000, kind="ok", mon=self.job.mon)

    def close(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        if self in self.app.overlays:
            self.app.overlays.remove(self)
        self.job.rendered = self.job.rendered_region = None


class AISettings:
    """Set up Claude AI translation: the user's API key (stored encrypted),
    a test, and the on/off switch."""
    KEY_URL = "https://console.anthropic.com/settings/keys"

    def __init__(self, app, after=None):
        self.app, self.after_cb = app, after
        prev = getattr(app, "_ai_dlg", None)
        if prev is not None:
            try:
                prev.t.lift()
                return
            except tk.TclError:
                pass
        app._ai_dlg = self
        t = self.t = tk.Toplevel(app.root)
        t.title(f"{APP} – {_('ai.title')}")
        t.configure(bg=BG)
        t.resizable(False, False)
        t.transient(app.root)
        try:
            t.iconbitmap(resource("snaptranslate.ico"))
        except tk.TclError:
            pass
        k = app.k
        f = ttk.Frame(t, padding=round(16 * k))
        f.pack(fill="both")
        ttk.Label(f, text=_("ai.title"), font=(uif(), 13, "bold")).pack(anchor="w")
        ttk.Label(f, text=_("ai.intro"), wraplength=round(430 * k), justify="left",
                  foreground="#3c4a5c").pack(anchor="w", pady=(round(6 * k), round(12 * k)))
        ttk.Label(f, text=_("ai.key"), style="Cap.TLabel").pack(anchor="w")
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(round(2 * k), 0))
        self.v_key = tk.StringVar(value=app.ai_key())
        self.entry = ttk.Entry(row, textvariable=self.v_key, show="•", width=44)
        self.entry.pack(side="left", fill="x", expand=True)
        self.v_show = tk.BooleanVar(value=False)
        ttk.Checkbutton(row, text=_("ai.show"), variable=self.v_show,
                        command=lambda: self.entry.configure(
                            show="" if self.v_show.get() else "•")).pack(
            side="left", padx=(round(8 * k), 0))
        links = ttk.Frame(f)
        links.pack(fill="x", pady=(round(6 * k), 0))
        get = tk.Label(links, text=_("ai.get"), fg=ACCENT, bg=BG, cursor="hand2",
                       font=(uif(), 9, "underline"))
        get.pack(side="left")
        get.bind("<Button-1>", lambda e: webbrowser.open(self.KEY_URL))
        ttk.Button(links, text=_("ai.test"), command=self.test).pack(side="right")
        self.v_msg = tk.StringVar()
        self.msg = ttk.Label(f, textvariable=self.v_msg, style="Muted.TLabel",
                             wraplength=round(430 * k))
        self.msg.pack(anchor="w", pady=(round(6 * k), 0))
        self.v_use = tk.BooleanVar(value=app.s["engine"] == "claude")
        ttk.Checkbutton(f, text=_("ai.use"), variable=self.v_use).pack(
            anchor="w", pady=(round(10 * k), 0))
        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(round(14 * k), 0))
        ttk.Button(btns, text=_("btn.cancel"), command=self.cancel).pack(side="right")
        ttk.Button(btns, text=_("btn.save"), command=self.save).pack(
            side="right", padx=(0, round(8 * k)))
        t.protocol("WM_DELETE_WINDOW", self.cancel)
        t.bind("<Escape>", lambda e: self.cancel())
        t.bind("<Return>", lambda e: self.save())
        t.update_idletasks()
        r = app.root
        t.geometry(geo(r.winfo_rootx() + 20, r.winfo_rooty() + 20))
        self.entry.focus_set()
        self._result = None

    def test(self):
        key = self.v_key.get().strip()
        if not key:
            self.v_msg.set(_("ai.need_key"))
            return
        self.v_msg.set(_("ai.testing"))
        self.msg.configure(foreground=FG_MUTED)

        def run():
            res, err = core.ai_translate(["Hello, world!"], "en", "es", "natural", key,
                                         timeout=20)
            self._result = err if err else (res[0] or "?")
        threading.Thread(target=run, daemon=True).start()
        self._poll_test()

    def _poll_test(self):
        if self._result is None:
            self.t.after(150, self._poll_test)
            return
        r, self._result = self._result, None
        try:
            if isinstance(r, Exception):
                self.v_msg.set(_("ai.bad", e=err_text(r)))
                self.msg.configure(foreground="#b3261e")
            else:
                self.v_msg.set(_("ai.ok") + f"  “Hello, world!” → “{r}”")
                self.msg.configure(foreground="#1d6a35")
        except tk.TclError:
            pass

    def save(self):
        a = self.app
        key = self.v_key.get().strip()
        use = self.v_use.get()
        if use and not key:
            self.v_msg.set(_("ai.need_key"))
            self.msg.configure(foreground="#b3261e")
            return
        a.s["ai_key"] = protect(key)
        a.s["engine"] = "claude" if use and key else "google"
        a.v_engine.set(a.s["engine"])
        a.save()
        a._engine_text()
        a._update_status()
        self._close(a.s["engine"] == "claude")

    def cancel(self):
        self._close(self.app._ai_ready())

    def _close(self, ok):
        self.app._ai_dlg = None
        try:
            self.t.destroy()
        except tk.TclError:
            pass
        if self.after_cb:
            self.after_cb(ok)


class HistoryWindow:
    def __init__(self, app):
        self.app = app
        w = self.win = tk.Toplevel(app.root)
        w.title(f"{APP} – {_('hist.title')}")
        w.geometry("620x400")
        w.configure(bg=BG)
        top = tk.Frame(w, bg=BG)
        top.pack(fill="both", expand=True, padx=10, pady=(10, 4))
        self.lb = tk.Listbox(top, width=28, activestyle="none", bd=0,
                             highlightthickness=1, font=(uif(), 9),
                             selectbackground=ACCENT)
        self.lb.pack(side="left", fill="y")
        self.text = tk.Text(top, wrap="word", font=(uif(), 10), bd=0, padx=10,
                            pady=8, highlightthickness=1)
        self.text.pack(side="left", fill="both", expand=True, padx=(8, 0))
        bar = tk.Frame(w, bg=BG)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(bar, text=_("hist.copy"), command=self.copy).pack(side="left")
        ttk.Button(bar, text=_("hist.clear"), command=self.clear).pack(side="left",
                                                                    padx=6)
        ttk.Button(bar, text=_("card.close"), command=w.destroy).pack(side="right")
        self.lb.bind("<<ListboxSelect>>", lambda e: self.show())
        w.bind("<Escape>", lambda e: w.destroy())
        self.refresh()

    def refresh(self):
        self.lb.delete(0, "end")
        for h in reversed(self.app.history):
            first = h["translation"].strip().split("\n")[0][:34]
            self.lb.insert("end", f"{h['time']}  {first}")
        if self.app.history:
            self.lb.selection_set(0)
            self.show()
        else:
            self._set(_("hist.empty"))

    def _entry(self):
        sel = self.lb.curselection()
        if not sel:
            return None
        return list(reversed(self.app.history))[sel[0]]

    def _set(self, t):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", t)
        self.text.configure(state="disabled")

    def show(self):
        h = self._entry()
        if h:
            self._set(f"{lang_name(h['src'])} → {lang_name(h['dst'])}\n\n"
                      f"{h['translation']}\n\n{_('hist.original')}\n{h['original']}")

    def copy(self):
        h = self._entry()
        if h:
            self.app.copy_text(h["translation"])

    def clear(self):
        self.app.history.clear()
        self.refresh()


# =========================================================================== #
# Global hotkeys
# =========================================================================== #
class WinHotkeys(threading.Thread):
    """Real Windows hotkeys (RegisterHotKey): the key press goes to us only,
    so e.g. the browser doesn't also act on it. Esc is registered only while
    something of ours is on screen (set_esc), so it never steals Esc otherwise."""
    ESC_ID, WM_ESC_ON, WM_ESC_OFF = 3, 0x8001, 0x8002

    def __init__(self, bindings, on_hotkey):
        super().__init__(daemon=True)
        self.bindings = bindings          # {id: (mods, vk)}
        self.on_hotkey = on_hotkey
        self.failed = []
        self.ready = threading.Event()
        self.tid = None

    def run(self):
        import ctypes.wintypes as wt
        u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
        self.tid = k32.GetCurrentThreadId()
        msg = wt.MSG()
        u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)   # create the queue
        ok = []
        for hid, (mods, vk) in self.bindings.items():
            if u32.RegisterHotKey(None, hid, mods | MOD_NOREPEAT, vk):
                ok.append(hid)
            else:
                self.failed.append(hid)
        self.ready.set()
        esc = False
        while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == 0x0312:                 # WM_HOTKEY
                self.on_hotkey(msg.wParam)
            elif msg.message == self.WM_ESC_ON and not esc:
                esc = bool(u32.RegisterHotKey(None, self.ESC_ID, 0, 0x1B))
            elif msg.message == self.WM_ESC_OFF and esc:
                u32.UnregisterHotKey(None, self.ESC_ID)
                esc = False
        for hid in ok + ([self.ESC_ID] if esc else []):
            u32.UnregisterHotKey(None, hid)

    def set_esc(self, on):
        if self.tid:
            ctypes.windll.user32.PostThreadMessageW(
                self.tid, self.WM_ESC_ON if on else self.WM_ESC_OFF, 0, 0)

    def stop(self):
        if self.tid:
            ctypes.windll.user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)  # WM_QUIT


# =========================================================================== #
# Application
# =========================================================================== #
class App:
    def __init__(self, test_mode=False):
        self.test_mode = test_mode
        self.s = self._load()
        self.events = queue.Queue()
        self.overlays = []
        self.history = deque(maxlen=40)
        self.selector = None
        self.busy = False
        self.listener = None
        self.winkeys = None
        self.last = None             # (mon, box) of the last capture
        self.last_job = None
        self.progress = None

        root = self.root = tk.Tk()
        root.withdraw()
        root.title(APP)
        root.report_callback_exception = self._tk_error
        try:
            root.iconbitmap(resource("snaptranslate.ico"))
        except Exception:
            pass
        self.engine = core.Engine.locate()
        self.ocr_langs = core.Engine.languages() if self.engine else set()
        self._style()
        self._menu()
        self._body()
        root.resizable(False, False)
        root.attributes("-topmost", self.s["topmost"])
        root.protocol("WM_DELETE_WINDOW", self.quit)
        if self.s.get("geometry"):
            try:
                root.geometry(self.s["geometry"])
            except tk.TclError:
                pass
        root.deiconify()
        self._register_hotkeys()
        self._update_status()
        root.after(40, self._poll)
        root.after(5000, self._watch_system_theme)
        if not self.engine:
            root.after(300, lambda: messagebox.showerror(
                APP, _("status.engine_missing")))

    # ------------------------------------------------------------ settings
    def _load(self):
        s = dict(DEFAULTS)
        try:
            with open(SETTINGS_PATH, encoding="utf-8") as f:
                s.update(json.load(f))
        except Exception:
            pass
        if s.get("v", 1) < 2:       # v1 default Ctrl+Shift+T clashed with browsers
            s["hotkey"], s["repeat_hotkey"] = DEFAULTS["hotkey"], DEFAULTS["repeat_hotkey"]
            s["v"] = 2
        if s.get("ui_lang") not in [c for c, _n in i18n.UI_LANGS]:
            s["ui_lang"] = i18n.detect_language()
        i18n.set_language(s["ui_lang"])
        s["bold"] = bool(s.get("bold"))
        if s.get("zoom") not in ZOOMS:
            s["zoom"] = 2
        if s["src"] not in core.LANGUAGES:
            s["src"] = DEFAULTS["src"]
        if s["dst"] not in core.LANGUAGES:
            s["dst"] = DEFAULTS["dst"]
        if s["hotkey"] not in HOTKEYS:
            s["hotkey"] = DEFAULTS["hotkey"]
        if s["repeat_hotkey"] not in REPEAT_HOTKEYS:
            s["repeat_hotkey"] = DEFAULTS["repeat_hotkey"]
        if s["display"] not in DISPLAYS:
            s["display"] = "overlay"
        if s["ui_style"] not in theme.WINDOW_STYLES:
            s["ui_style"] = "aurora"
        if s["mode"] not in theme.MODES:
            s["mode"] = "system"
        if s["palette"] not in theme.PALETTES:
            s["palette"] = "blue"
        if s["tstyle"] not in core.STYLES:
            s["tstyle"] = "natural"
        if s["engine"] not in ("google", "claude"):
            s["engine"] = "google"
        if s["src"] not in core.SOURCES:
            s["src"] = DEFAULTS["src"]
        if s["dst"] not in core.LANGUAGES:
            s["dst"] = DEFAULTS["dst"]
        if s["style"] not in ("match", "contrast"):
            s["style"] = "match"
        if not isinstance(s["scale"], (int, float)) or not 0.5 < s["scale"] < 2:
            s["scale"] = 1.0
        return s

    def save(self):
        if self.test_mode:
            return
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            tmp = SETTINGS_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.s, f, indent=1)
            os.replace(tmp, SETTINGS_PATH)
        except Exception as e:
            log_error(f"save settings: {e}")

    # ------------------------------------------------------------------ UI
    def _style(self):
        global BG, CARD, ACCENT, ACCENT_DARK, FG_MUTED
        T = self.T = theme.resolve(self.s["mode"], self.s["palette"])
        self._theme_sig = theme.system_signature()
        BG, CARD, ACCENT, FG_MUTED = T["bg"], T["card"], T["accent"], T["muted"]
        ACCENT_DARK = ui3d.shade(ACCENT, -0.2)
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass
        self.k = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
        f = uif()
        self.root.configure(bg=BG)
        r = self.root
        r.option_add("*TCombobox*Listbox.font", (f, 10))
        r.option_add("*TCombobox*Listbox.background", T["field"])
        r.option_add("*TCombobox*Listbox.foreground", T["text"])
        r.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        r.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        st.configure(".", background=BG, foreground=T["text"], font=(f, 10))
        st.configure("TLabel", background=BG, foreground=T["text"])
        st.configure("TFrame", background=BG)
        st.configure("Muted.TLabel", foreground=FG_MUTED, font=(f, 9))
        st.configure("Cap.TLabel", foreground=FG_MUTED, font=(f, 8))
        st.configure("Card.TFrame", background=CARD)
        st.configure("CardCap.TLabel", background=CARD, foreground=T["cap"],
                     font=(f, 8, "bold"))
        st.configure("CardMuted.TLabel", background=CARD, foreground=FG_MUTED,
                     font=(f, 9))
        st.configure("TCombobox", padding=(8, 5), arrowsize=13, arrowcolor=ACCENT,
                     bordercolor=T["field_border"], lightcolor=T["field"],
                     darkcolor=T["field"], fieldbackground=T["field"],
                     background=T["face"], foreground=T["text"])
        st.map("TCombobox",
               bordercolor=[("focus", ACCENT), ("hover", ACCENT)],
               fieldbackground=[("readonly", T["field"])],
               background=[("active", T["hover"]), ("readonly", T["face"])],
               foreground=[("readonly", T["text"])],
               selectbackground=[("readonly", T["field"])],
               selectforeground=[("readonly", T["text"])])
        st.configure("TButton", padding=(10, 5), background=T["face"],
                     lightcolor=T["card"], darkcolor=T["border"],
                     bordercolor=T["field_border"], foreground=T["text"],
                     focuscolor=T["face"], relief="raised")
        st.map("TButton",
               background=[("pressed", T["border"]), ("active", T["hover"])],
               bordercolor=[("active", ACCENT)])
        st.configure("TEntry", fieldbackground=T["field"], foreground=T["text"],
                     bordercolor=T["field_border"], insertcolor=T["text"])
        st.configure("TCheckbutton", background=BG, foreground=T["text"],
                     indicatorbackground=T["field"], indicatorforeground=ACCENT)
        st.map("TCheckbutton", background=[("active", BG)])

    def _menu(self):
        r = self.root
        old = getattr(self, "menubar", None)
        m = tk.Menu(r, tearoff=0)
        if not hasattr(self, "v_hotkey"):
            self.v_hotkey = tk.StringVar(value=self.s["hotkey"])
            self.v_repeat = tk.StringVar(value=self.s["repeat_hotkey"])
            self.v_display = tk.StringVar(value=self.s["display"])
            self.v_style = tk.StringVar(value=self.s["style"])
            self.v_bold = tk.BooleanVar(value=self.s["bold"])
            self.v_scale = tk.DoubleVar(value=self.s["scale"])
            self.v_top = tk.BooleanVar(value=self.s["topmost"])
            self.v_hot_on = tk.BooleanVar(value=self.s["hotkeys_on"])
            self.v_auto = tk.BooleanVar(value=self._autostart_enabled())
            self.v_ui = tk.StringVar(value=i18n.language())
            self.v_engine = tk.StringVar(value=self.s["engine"])
            self.v_wstyle = tk.StringVar(value=self.s["ui_style"])
            self.v_mode = tk.StringVar(value=self.s["mode"])
            self.v_pal = tk.StringVar(value=self.s["palette"])

        fm = tk.Menu(m, tearoff=0)
        fm.add_command(label=_("file.translate"), command=self.capture,
                       accelerator=self.s["hotkey"].replace(" ", ""))
        fm.add_command(label=_("file.repeat"), command=self.repeat)
        fm.add_command(label=_("file.copy_last"), command=self.copy_last)
        fm.add_command(label=_("file.history"), command=lambda: HistoryWindow(self))
        fm.add_separator()
        fm.add_command(label=_("file.exit"), command=self.quit)
        self.file_menu = fm
        m.add_cascade(label=_("menu.file"), menu=fm)

        sm = tk.Menu(m, tearoff=0)
        hk = tk.Menu(sm, tearoff=0)
        for k in HOTKEYS:
            hk.add_radiobutton(label=k, variable=self.v_hotkey, value=k,
                               command=self._hotkey_changed)
        rk = tk.Menu(sm, tearoff=0)
        for k in REPEAT_HOTKEYS:
            rk.add_radiobutton(label=_("hotkey.off") if k == "Off" else k,
                               variable=self.v_repeat, value=k,
                               command=self._hotkey_changed)
        sm.add_cascade(label=_("set.hotkey"), menu=hk)
        sm.add_cascade(label=_("set.repeat_hotkey"), menu=rk)
        sm.add_checkbutton(label=_("set.hotkeys_on"), variable=self.v_hot_on,
                           command=self._hotkey_changed)
        sm.add_separator()
        dm = tk.Menu(sm, tearoff=0)
        for key in DISPLAYS:
            dm.add_radiobutton(label=_("show." + key), variable=self.v_display,
                               value=key, command=self._display_changed)
        sm.add_cascade(label=_("set.show"), menu=dm)
        em = tk.Menu(sm, tearoff=0)
        em.add_radiobutton(label=_("engine.google"), variable=self.v_engine,
                           value="google", command=self._engine_changed)
        em.add_radiobutton(label=_("engine.claude"), variable=self.v_engine,
                           value="claude", command=self._engine_changed)
        em.add_separator()
        em.add_command(label=_("set.ai"), command=self.ai_settings)
        sm.add_cascade(label=_("set.engine"), menu=em)
        am = tk.Menu(sm, tearoff=0)
        am.add_command(label=_("appear.window"), state="disabled")
        for key in theme.WINDOW_STYLES:
            am.add_radiobutton(label="   " + _("wstyle." + key), variable=self.v_wstyle,
                               value=key, command=self._appearance_changed)
        am.add_separator()
        am.add_command(label=_("appear.theme"), state="disabled")
        for key in theme.MODES:
            am.add_radiobutton(label="   " + _("mode." + key), variable=self.v_mode,
                               value=key, command=self._appearance_changed)
        am.add_separator()
        am.add_command(label=_("appear.color"), state="disabled")
        for key in theme.PALETTES:
            am.add_radiobutton(label="   " + _("pal." + key), variable=self.v_pal,
                               value=key, command=self._appearance_changed)
        sm.add_cascade(label=_("set.appearance"), menu=am)
        stm = tk.Menu(sm, tearoff=0)
        stm.add_radiobutton(label=_("style.match"), variable=self.v_style,
                            value="match", command=self._style_changed)
        stm.add_radiobutton(label=_("style.contrast"), variable=self.v_style,
                            value="contrast", command=self._style_changed)
        stm.add_separator()
        stm.add_checkbutton(label=_("style.bold"), variable=self.v_bold,
                            command=self._style_changed)
        sm.add_cascade(label=_("set.style"), menu=stm)
        zm = tk.Menu(sm, tearoff=0)
        for key, val in SIZES:
            zm.add_radiobutton(label=_(key), variable=self.v_scale, value=val,
                               command=lambda: self.set_scale(self.v_scale.get(), True))
        sm.add_cascade(label=_("set.size"), menu=zm)
        sm.add_separator()
        sm.add_checkbutton(label=_("set.topmost"), variable=self.v_top,
                           command=self._topmost_changed)
        if IS_STORE:
            # Store apps can't use the Run key; Windows' Startup apps page controls it.
            sm.add_command(label=_("set.autostart") + "…", command=self._open_startup_apps)
        elif IS_WIN:
            sm.add_checkbutton(label=_("set.autostart"), variable=self.v_auto,
                               command=self._autostart_changed)
        m.add_cascade(label=_("menu.settings"), menu=sm)

        hm = tk.Menu(m, tearoff=0)
        hm.add_command(label=_("help.howto"), command=self.help)
        hm.add_command(label=_("help.log"), command=self.open_log_folder)
        hm.add_separator()
        hm.add_command(label=_("help.about", app=APP), command=self.about)
        m.add_cascade(label=_("menu.help"), menu=hm)

        lm = tk.Menu(m, tearoff=0)                 # right after Help
        for code, native in i18n.UI_LANGS:
            lm.add_radiobutton(label=native, variable=self.v_ui, value=code,
                               command=lambda: self.set_ui_lang(self.v_ui.get()))
        m.add_cascade(label=_("menu.language"), menu=lm)
        m.add_command(label=_("menu.donate"), command=self.donate)
        # The menus open from tabs drawn in the window (so they match the
        # theme); `m` keeps them in order.
        self.menu_tabs = [(_("menu.file"), fm), (_("menu.settings"), sm),
                          (_("menu.help"), hm), (_("menu.language"), lm),
                          (_("menu.donate"), self.donate)]
        T = self.T
        for menu in (fm, sm, hk, rk, dm, stm, zm, em, am, hm, lm):
            try:
                menu.configure(bg=T["card"], fg=T["text"], activebackground=ACCENT,
                               activeforeground="#ffffff", selectcolor=ACCENT,
                               disabledforeground=T["muted"], relief="flat", bd=1,
                               activeborderwidth=0, font=(uif(), 10))
            except tk.TclError:
                pass
        r.config(menu="")
        self.menubar = m
        if old is not None:
            try:
                old.destroy()
            except tk.TclError:
                pass

    def _body(self):
        """Main window in the chosen window style (aurora / glass / neon):
        menu tabs, header, and a raised card with the controls."""
        old = getattr(self, "body", None)
        k, T, style = self.k, self.T, self.s["ui_style"]
        px = lambda v: round(v * k)
        cv = self.body = tk.Canvas(self.root, highlightthickness=0, bd=0, bg=BG)
        bg_id = cv.create_image(0, 0, anchor="nw")
        on_band = style == "aurora"
        head_fg = "#ffffff" if on_band else (ACCENT if style == "neon" else T["text"])
        sub_fg = "#e8eeff" if on_band else FG_MUTED
        tab_fg = "#ffffff" if on_band else T["text"]

        # menu tabs
        self._tabs = []
        x = px(10)
        for label, target in self.menu_tabs:
            tid = cv.create_text(x + px(10), px(17), anchor="w", text=label, fill=tab_fg,
                                 font=(uif(), 9))
            x0, _y0, x1, _y1 = cv.bbox(tid)
            self._tabs.append([tid, target, (x0 - px(10), px(5), x1 + px(10), px(29))])
            x = x1 + px(6)
        tabs_w = x + px(4)
        # header
        top = px(34)
        logo = ui3d.logo(resource("snaptranslate.ico"), px(34))
        self._logo_id = cv.create_image(px(16), top + px(6), anchor="nw")
        title = cv.create_text(px(58), top + px(4), anchor="nw", text=APP, fill=head_fg,
                               font=(uif(), 15, "bold"))
        cv.create_text(px(58), top, anchor="nw", text=_("app.tagline"),
                       fill=sub_fg, font=(uif(), 8), tags="tag")
        cv.update_idletasks()
        tb = cv.bbox(title)
        cv.coords("tag", px(59), tb[3] - px(3))
        head_h = max(top + px(54), cv.bbox("tag")[3] + px(12))

        # card content
        f = ttk.Frame(cv, style="Card.TFrame", padding=(px(8), px(6), px(8), px(4)))
        self.src_names = list(core.SOURCES)
        self.names = list(core.LANGUAGES)
        shown = [lang_name(n) for n in self.names]
        ttk.Label(f, text=_("body.from"), style="CardCap.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, px(3)))
        ttk.Label(f, text=_("body.to"), style="CardCap.TLabel").grid(
            row=0, column=2, sticky="w", pady=(0, px(3)))
        if not hasattr(self, "v_src"):
            self.v_src = tk.StringVar(value=self.s["src"])   # internal names
            self.v_dst = tk.StringVar(value=self.s["dst"])
        self.cb_src = ttk.Combobox(f, values=[lang_name(n) for n in self.src_names],
                                   state="readonly", width=18)
        self.cb_dst = ttk.Combobox(f, values=shown, state="readonly", width=18)
        self.cb_src.grid(row=1, column=0)
        self.cb_dst.grid(row=1, column=2)
        d = px(34)
        sw = self.btn_swap = tk.Label(f, text="⇄" if IS_WIN else "<>", compound="center",
                                      fg=ui3d.shade(ACCENT, 0.45) if T["dark"] else ACCENT,
                                      bg=CARD, bd=0, cursor="hand2",
                                      font=(uif(), 12, "bold"))
        self._img_swap = {st: ImageTk.PhotoImage(ui3d.round_button(d, T["face"], CARD, st))
                          for st in ("normal", "hover", "pressed")}
        self._press_button(sw, self._img_swap, self.swap)
        sw.grid(row=1, column=1, padx=px(8))
        for c in (self.cb_src, self.cb_dst):
            c.bind("<<ComboboxSelected>>", lambda e: self._combo_changed())
        # translation style + engine
        sr = tk.Frame(f, bg=CARD)
        sr.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(px(10), 0))
        ttk.Label(sr, text=_("body.style"), style="CardCap.TLabel").pack(side="left")
        self.cb_tstyle = ttk.Combobox(sr, state="readonly", width=16,
                                      values=[_("tstyle." + k) for k in core.STYLES])
        self.cb_tstyle.pack(side="left", padx=(px(8), 0))
        self.cb_tstyle.bind("<<ComboboxSelected>>", lambda e: self._tstyle_changed())
        self.lbl_engine = tk.Label(sr, bg=CARD, fg=ACCENT, cursor="hand2",
                                   font=(uif(), 8, "underline"))
        self.lbl_engine.pack(side="right")
        self.lbl_engine.bind("<Button-1>", lambda e: self.ai_settings())
        self._engine_text()
        self.btn = tk.Label(f, compound="center", fg="white", bg=CARD, bd=0,
                            cursor="hand2", font=(uif(), 11, "bold"), takefocus=1)
        self.btn.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(px(10), px(6)))
        if not hasattr(self, "v_status"):
            self.v_status = tk.StringVar()
        # two lines reserved so longer messages never resize the window
        self.status = tk.Label(f, textvariable=self.v_status, bg=CARD, fg=FG_MUTED,
                               font=(uif(), 9), justify="left", anchor="nw", height=2)
        self.status.grid(row=4, column=0, columnspan=3, sticky="w")
        f.update_idletasks()
        row_w = (self.cb_src.winfo_reqwidth() + self.cb_dst.winfo_reqwidth()
                 + d + px(16))
        bw, bh = row_w, px(48)
        self._img_btn = {st: ImageTk.PhotoImage(ui3d.fancy_button(
            bw, bh, style, ACCENT, T["accent2"], CARD, st, radius=px(13)))
            for st in ("normal", "hover", "pressed")}
        self._press_button(self.btn, self._img_btn, self.capture)
        self.btn.bind("<Return>", lambda e: self.capture())
        self.btn.bind("<space>", lambda e: self.capture())
        self.status.configure(wraplength=row_w)
        self._btn_text()
        f.update_idletasks()

        # lay out: card below the header, background drawn to fit
        m, e = px(16), px(7)
        fw, fh = f.winfo_reqwidth(), f.winfo_reqheight()
        card_top = head_h - (px(10) if on_band else 0)
        card = (m, card_top, m + fw + 2 * e, card_top + fh + 2 * e)
        W, H = max(card[2] + m, tabs_w), card[3] + m + px(2)
        if card[2] + m < W:                                   # centre the card
            dx = (W - card[2] - m) // 2
            card = (card[0] + dx, card[1], card[2] + dx, card[3])
        band_h = card_top + px(46) if on_band else 0
        colors = (T["bg"], T["bg2"], CARD, T["border"], ACCENT, T["accent2"], T["dark"])
        bg = ui3d.scene(W, H, card, band_h, style, colors)
        self._bg_pil = bg
        self._img_bg = ImageTk.PhotoImage(bg)
        cv.itemconfigure(bg_id, image=self._img_bg)
        if logo is not None:
            self._img_logo = ImageTk.PhotoImage(ui3d.on_bg(logo, bg, (px(16), top + px(6))))
            cv.itemconfigure(self._logo_id, image=self._img_logo)
        self._tab_setup(cv, bg, tab_fg)
        cv.create_window(card[0] + e, card[1] + e, window=f, anchor="nw")
        cv.configure(width=W, height=H)
        if old is not None:
            old.destroy()
        cv.pack(fill="both")
        self._sync_combos()

    def _tab_setup(self, cv, bg, fg):
        """Hover highlight and click for the menu tabs drawn on the window."""
        hl = "#ffffff" if self.s["ui_style"] == "aurora" else ACCENT
        for tab in self._tabs:
            tid, target, (x0, y0, x1, y1) = tab
            chip = ui3d.tab_chip(x1 - x0, y1 - y0, hl,
                                 0.22 if self.s["ui_style"] == "aurora" else 0.14)
            on = ImageTk.PhotoImage(ui3d.on_bg(chip, bg, (x0, y0)))
            off = ImageTk.PhotoImage(bg.crop((x0, y0, x1, y1)))
            iid = cv.create_image(x0, y0, anchor="nw", image=off)
            cv.tag_lower(iid, tid)
            cv.tag_raise(tid)
            tab.extend([iid, on, off])
            for item in (tid, iid):
                cv.tag_bind(item, "<Enter>", lambda e, t=tab: self._tab_hover(t, True))
                cv.tag_bind(item, "<Leave>", lambda e, t=tab: self._tab_hover(t, False))
                cv.tag_bind(item, "<Button-1>", lambda e, t=tab: self._tab_open(t))

    def _tab_hover(self, tab, on):
        try:
            self.body.itemconfigure(tab[3], image=tab[4] if on else tab[5])
            self.body.configure(cursor="hand2" if on else "")
        except tk.TclError:
            pass

    def _tab_open(self, tab):
        target = tab[1]
        if callable(target):
            target()
            return
        x0, _y0, _x1, y1 = tab[2]
        try:
            target.tk_popup(self.body.winfo_rootx() + x0, self.body.winfo_rooty() + y1 + 2)
        finally:
            target.grab_release()

    def _appearance_changed(self):
        self.s["ui_style"] = self.v_wstyle.get()
        self.s["mode"] = self.v_mode.get()
        self.s["palette"] = self.v_pal.get()
        self.save()
        self._restyle()

    def _restyle(self):
        self._style()
        self._menu()
        self._body()
        self._update_status()

    def _watch_system_theme(self):
        """Follow Windows light/dark and accent changes (checked every 5 s)."""
        if self.s["mode"] == "system" or self.s["palette"] == "system":
            sig = theme.system_signature()
            if sig != getattr(self, "_theme_sig", sig):
                self._restyle()
        self.root.after(5000, self._watch_system_theme)

    def _press_button(self, lbl, imgs, command):
        """Give an image label raised / hover / pressed states."""
        state = {"in": False}
        lbl.configure(image=imgs["normal"])

        def set_(name):
            try:
                lbl.configure(image=imgs[name])
            except tk.TclError:
                pass

        def enter(e):
            state["in"] = True
            set_("hover")

        def leave(e):
            state["in"] = False
            set_("normal")

        def release(e):
            set_("hover" if state["in"] else "normal")
            if state["in"]:
                command()
        lbl.bind("<Enter>", enter)
        lbl.bind("<Leave>", leave)
        lbl.bind("<ButtonPress-1>", lambda e: set_("pressed"))
        lbl.bind("<ButtonRelease-1>", release)

    def _sync_combos(self):
        self.cb_src.current(self.src_names.index(self.v_src.get()))
        self.cb_dst.current(self.names.index(self.v_dst.get()))
        self.cb_tstyle.current(core.STYLES.index(self.s["tstyle"]))

    def _combo_changed(self):
        self.v_src.set(self.src_names[self.cb_src.current()])
        self.v_dst.set(self.names[self.cb_dst.current()])
        for cb in (self.cb_src, self.cb_dst, self.cb_tstyle):  # no text highlight
            cb.selection_clear()
        self.btn.focus_set()
        self._langs_changed()

    def _tstyle_changed(self):
        style = core.STYLES[self.cb_tstyle.current()]
        self.cb_tstyle.selection_clear()
        self.btn.focus_set()
        if style != "natural" and not self._ai_ready():
            if messagebox.askyesno(APP, _("ask.style_needs_ai"), parent=self.root):
                self.ai_settings(after=lambda ok: self._set_tstyle(style if ok else
                                                                   "natural"))
            else:
                self._set_tstyle("natural")
            return
        self._set_tstyle(style)

    def _set_tstyle(self, style):
        self.s["tstyle"] = style
        self.save()
        try:
            self.cb_tstyle.current(core.STYLES.index(style))
        except tk.TclError:
            pass
        self._update_status()

    def set_ui_lang(self, code):
        """Switch the interface language immediately (no restart)."""
        i18n.set_language(code)
        self.s["ui_lang"] = i18n.language()
        self.v_ui.set(i18n.language())
        self.save()
        self._style()
        self._menu()
        self._body()
        self._update_status()

    def _engine_text(self):
        try:
            self.lbl_engine.configure(text="Claude AI" if self.s["engine"] == "claude"
                                      else "Google Translate")
        except (tk.TclError, AttributeError):
            pass

    def _btn_text(self):
        hk = self.s["hotkey"].replace(" ", "") if self.s["hotkeys_on"] else ""
        self.btn.configure(text=_("body.translate") + (f"   ({hk})" if hk else ""))
        try:
            self.file_menu.entryconfigure(0, accelerator=hk)
        except (tk.TclError, AttributeError):
            pass

    def _update_status(self, msg=None, kind="info"):
        if msg:
            self.v_status.set(msg)
            self.status.configure(foreground=self.T["error"] if kind == "error"
                                  else FG_MUTED)
            return
        self.status.configure(foreground=FG_MUTED)
        tess = core.LANGUAGES.get(self.s["src"], ("eng",))[0]
        if self.ocr_langs and tess not in self.ocr_langs:
            self.v_status.set(_("status.not_available", lang=lang_name(self.s["src"])))
        elif not self.s["hotkeys_on"]:
            self.v_status.set(_("status.hotkeys_off"))
        else:
            self.v_status.set(_("status.ready", hk=self.s["hotkey"].replace(" ", "")))

    # ------------------------------------------------------- setting changes
    def swap(self):
        a, b = self.v_src.get(), self.v_dst.get()
        if a == core.AUTO:
            self._update_status(_("status.swap_auto"))
            return
        self.v_src.set(b)
        self.v_dst.set(a)
        self._langs_changed()

    def _langs_changed(self):
        self.s["src"], self.s["dst"] = self.v_src.get(), self.v_dst.get()
        self._sync_combos()
        self.save()
        if self.s["src"] == self.s["dst"]:
            self._update_status(_("status.same_lang"), "error")
        else:
            self._update_status()

    def _hotkey_changed(self):
        if self.v_repeat.get() != "Off" and \
                HOTKEYS[self.v_hotkey.get()][1:] == REPEAT_HOTKEYS[self.v_repeat.get()][1:]:
            self.v_repeat.set("Off")
        self.s["hotkey"] = self.v_hotkey.get()
        self.s["repeat_hotkey"] = self.v_repeat.get()
        self.s["hotkeys_on"] = self.v_hot_on.get()
        self.save()
        self._register_hotkeys()
        self._btn_text()
        self._update_status()

    def _display_changed(self):
        self.s["display"] = self.v_display.get()
        self.save()
        if self.last_job and self.overlays:          # apply to what's showing
            job = self.last_job
            for o in list(self.overlays):
                o.close(keep_job=True) if isinstance(o, Overlay) else o.close()
            if job.rendered is None and self.s["display"] != "card":
                self.rerender(job)
            self.show_job(job)

    def after_idle_view(self, key):
        self.root.after_idle(lambda: (self.v_display.set(key), self._display_changed()))

    # ---------------------------------------------------------- AI engine
    def ai_key(self):
        return unprotect(self.s.get("ai_key", ""))

    def _ai_ready(self):
        return self.s["engine"] == "claude" and bool(self.ai_key())

    def _engine_changed(self):
        want = self.v_engine.get()
        if want == "claude" and not self.ai_key():
            self.v_engine.set(self.s["engine"])
            self.ai_settings()
            return
        self.s["engine"] = want
        self.save()
        self._engine_text()
        self._update_status()

    def ai_settings(self, after=None):
        AISettings(self, after)

    def _style_changed(self):
        self.s["style"] = self.v_style.get()
        self.s["bold"] = self.v_bold.get()
        self.save()
        self._refresh_open()

    def set_scale(self, v, refresh=False):
        self.s["scale"] = v
        self.v_scale.set(v)
        self.save()
        if refresh:
            self._refresh_open()

    def _refresh_open(self):
        for o in list(self.overlays):
            if isinstance(o, Overlay):
                job = o.job
                self.rerender(job)
                o.close(keep_job=True)
                self.show_job(job)

    def _topmost_changed(self):
        self.s["topmost"] = self.v_top.get()
        self.root.attributes("-topmost", self.s["topmost"])
        self.save()

    def _open_startup_apps(self):
        try:
            os.startfile("ms-settings:startupapps")
            self._update_status(_("status.autostart_store"))
        except Exception as e:
            self._update_status(_("status.autostart_fail", e=e), "error")

    def _autostart_enabled(self):
        if not IS_WIN or IS_STORE:
            return False
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
                winreg.QueryValueEx(k, APP)
                return True
        except Exception:
            return False

    def _autostart_changed(self):
        on = self.v_auto.get()
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Run",
                                0, winreg.KEY_SET_VALUE) as k:
                if on:
                    if not getattr(sys, "frozen", False):
                        raise RuntimeError("only available in the installed app")
                    winreg.SetValueEx(k, APP, 0, winreg.REG_SZ,
                                      f'"{sys.executable}" --minimized')
                else:
                    try:
                        winreg.DeleteValue(k, APP)
                    except FileNotFoundError:
                        pass
            self._update_status(_("status.autostart_on") if on else
                                _("status.autostart_off"))
        except Exception as e:
            self.v_auto.set(not on)
            self._update_status(_("status.autostart_fail", e=e), "error")

    # ------------------------------------------------------------- hotkeys
    def _stop_hotkeys(self):
        for h in (self.listener, self.winkeys):
            if h is not None:
                try:
                    h.stop()
                except Exception:
                    pass
        self.listener = self.winkeys = None
        self._hk_on = False

    def _register_hotkeys(self):
        self._stop_hotkeys()
        main = HOTKEYS[self.s["hotkey"]]
        rep = REPEAT_HOTKEYS.get(self.s["repeat_hotkey"])
        on = self.s["hotkeys_on"]
        if IS_WIN:
            binds = {}
            if on:
                binds[1] = main[1:]
                if rep:
                    binds[2] = rep[1:]
            self.winkeys = WinHotkeys(binds, lambda hid: self.events.put(
                {1: ("capture",), 2: ("repeat",)}.get(hid, ("esc",))))
            self.winkeys.start()
            self.winkeys.ready.wait(2)
            self._hk_on = on and 1 not in self.winkeys.failed
            if self.winkeys.failed:
                names = [self.s["hotkey"] if h == 1 else self.s["repeat_hotkey"]
                         for h in self.winkeys.failed]
                self._update_status(_("status.hotkey_taken", keys=" + ".join(names)),
                                    "error")
            self._sync_esc()
            return
        keys = {"<esc>": lambda: self.events.put(("esc",))}
        if on:
            keys[main[0]] = lambda: self.events.put(("capture",))
            if rep:
                keys[rep[0]] = lambda: self.events.put(("repeat",))
        try:
            self.listener = keyboard.GlobalHotKeys(keys)
            self.listener.daemon = True
            self.listener.start()
            self._hk_on = on
        except Exception as e:
            self.listener = None
            log_error(f"hotkeys: {e}")
            self._update_status(_("status.hotkey_fail"), "error")

    def _sync_esc(self):
        """Global Esc only while a selection or translation is showing."""
        if self.winkeys is not None:
            self.winkeys.set_esc(bool(self.selector or self.overlays))

    @property
    def hotkeys_active(self):
        return bool(getattr(self, "_hk_on", False))

    def _poll(self):
        showing = bool(self.selector or self.overlays)
        if showing != getattr(self, "_esc_state", False):
            self._esc_state = showing
            self._sync_esc()
        try:
            for _i in range(50):
                ev = self.events.get_nowait()
                kind = ev[0]
                if kind == "capture":
                    self.capture()
                elif kind == "repeat":
                    self.repeat()
                elif kind == "esc":
                    self.escape()
                elif kind == "progress":
                    if self.progress:
                        self.progress.set(_("toast." + ev[1]))
                elif kind == "done":
                    self._job_done(ev[1])
        except queue.Empty:
            pass
        # idle: wake rarely (hotkeys still answer within ~0.1 s); busy: stay snappy
        self.root.after(40 if (self.busy or showing) else 100, self._poll)

    def escape(self):
        if self.selector:
            self.selector.cancel()
        elif self.overlays:
            for o in list(self.overlays):
                o.close()

    # ------------------------------------------------------------- capture
    def _hide_for_capture(self):
        self.close_results()
        self.was_shown = self.root.state() == "normal"
        if self.was_shown:
            self.root.withdraw()

    def close_results(self):
        for o in list(self.overlays):
            o.close()

    def capture(self):
        if self.busy or not self.engine:
            return
        if self.s["src"] == self.s["dst"]:
            self._update_status(_("status.pick_two"), "error")
            return
        self.busy = True
        self._hide_for_capture()
        self.root.after(160 if self.was_shown else 60, self._open_selector)

    def _open_selector(self):
        try:
            mon, img = self.grab_monitor()
        except Exception as e:
            log_error(traceback.format_exc())
            self.capture_done(cancelled=True)
            self._update_status(_("status.capture_fail", e=e), "error")
            return
        self.selector = Selector(self, img, mon)

    def grab_monitor(self):
        """(monitor dict, RGB image) of the monitor under the mouse."""
        with _mss() as sct:
            mons = sct.monitors[1:]
            mon = mons[0]
            if IS_WIN and len(mons) > 1:
                import ctypes.wintypes
                pt = ctypes.wintypes.POINT()
                ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
                for m in mons:
                    if (m["left"] <= pt.x < m["left"] + m["width"] and
                            m["top"] <= pt.y < m["top"] + m["height"]):
                        mon = m
                        break
            shot = sct.grab(mon)
            img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
            del shot
        return dict(mon), img

    def grab_box(self, mon, box):
        with _mss() as sct:
            area = {"left": mon["left"] + box[0], "top": mon["top"] + box[1],
                    "width": box[2] - box[0], "height": box[3] - box[1]}
            shot = sct.grab(area)
            return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

    def capture_done(self, cancelled=False):
        self.busy = False
        if getattr(self, "was_shown", False) and self.root.state() != "normal":
            self.root.deiconify()
        if cancelled:
            self._update_status()
        release_memory()

    @staticmethod
    def ext_box(mon_w, mon_h, box):
        """Area around the region kept for drawing (room for longer text)."""
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        return (max(0, x0 - 24), max(0, y0 - 24),
                min(mon_w, x1 + max(260, w // 2)), min(mon_h, y1 + max(160, h)))

    def region_chosen(self, img, mon, box, scale):
        """Called by the selector with the monitor screenshot and the box."""
        eb = self.ext_box(img.width, img.height, box)
        ext = img.crop(eb)
        del img
        self.last = (mon, box, scale)
        self._start_job(ext, eb, box, mon, scale)

    def repeat(self):
        if self.busy or not self.engine:
            return
        if not self.last:
            self._update_status(_("status.nothing_repeat"))
            return
        self.busy = True
        self._hide_for_capture()
        self.root.after(160 if self.was_shown else 80, self._repeat_grab)

    def _repeat_grab(self):
        mon, box, scale = self.last
        try:
            eb = self.ext_box(mon["width"], mon["height"], box)
            ext = self.grab_box(mon, eb)
        except Exception as e:
            log_error(traceback.format_exc())
            self.capture_done(cancelled=True)
            self._update_status(_("status.capture_fail", e=e), "error")
            return
        self._start_job(ext, eb, box, mon, scale)

    def _start_job(self, ext, eb, box, mon, scale):
        self.capture_done()
        self.busy = True
        off = (box[0] - eb[0], box[1] - eb[1])
        size = (box[2] - box[0], box[3] - box[1])
        origin = (mon["left"] + eb[0], mon["top"] + eb[1]) if IS_WIN else \
            (eb[0], eb[1])
        job = Job(ext, off, size, mon, origin, scale, self.s["src"], self.s["dst"])
        job.engine = "claude" if self._ai_ready() else "google"
        job.tstyle = self.s["tstyle"]
        job.key = self.ai_key() if job.engine == "claude" else ""
        self.progress = Toast(self.root, _("toast.reading"),
                              round((origin[0] + off[0]) / scale),
                              round((origin[1] + off[1]) / scale) - 36, ms=0,
                              mon=mon)
        threading.Thread(target=self._work, args=(job,), daemon=True).start()

    def _work(self, job):
        try:
            region = job.ext.crop((job.off[0], job.off[1],
                                   job.off[0] + job.region_size[0],
                                   job.off[1] + job.region_size[1]))
            job.items, job.error = core.process(
                region, job.src, job.dst,
                progress=lambda m: self.events.put(("progress", m)),
                engine=job.engine, style=job.tstyle, key=job.key)
            job.key = ""
            del region
            if job.translated_count():
                self.rerender(job)
        except Exception as e:
            log_error(traceback.format_exc())
            job.error = _("err.generic", e=e)
        job.elapsed = time.time() - job.t0
        self.events.put(("done", job))

    def rerender(self, job):
        job.rendered, bbox = core.render(job.ext, job.items, job.off, job.dst_code,
                                         self.s["style"], self.s["scale"],
                                         self.s["bold"])
        job.bbox = bbox
        job.rendered_region = None

    def region_render(self, job):
        """Translation drawn as a copy of the selected area (side-by-side and
        stacked views). The copy may grow a little past the area, like the
        in-place view, so longer translations don't get squeezed."""
        if getattr(job, "rendered_region", None) is None:
            ox, oy = job.off
            rw, rh = job.region_size
            base = job.ext.crop((ox, oy, ox + rw, oy + rh))
            edge = base.crop((0, 0, rw, 1)).getcolors(rw) or [(1, (255, 255, 255))]
            fill = max(edge)[1]
            canvas = Image.new("RGB", (rw + rw * 2 // 5, rh + rh // 4), fill)
            canvas.paste(base, (0, 0))
            del base
            img, bb = core.render(canvas, job.items, (0, 0), job.dst_code,
                                  self.s["style"], self.s["scale"], self.s["bold"])
            w = max(rw, bb[2] if bb else 0)
            h = max(rh, bb[3] if bb else 0)
            job.rendered_region = img.crop((0, 0, min(w + 6, img.width),
                                            min(h + 6, img.height)))
        return job.rendered_region

    def _job_done(self, job):
        self.busy = False
        if self.progress:
            self.progress.close()
            self.progress = None
        s = job.scale
        ax = round((job.ext_origin[0] + job.off[0]) / s)
        ay = round((job.ext_origin[1] + job.off[1]) / s) - 40
        n = job.translated_count()
        auto = job.src == core.AUTO
        if not job.items:
            Toast(self.root, _("toast.no_text_any") if auto else
                  _("toast.no_text", lang=lang_name(job.src)), ax, ay,
                  kind="error", mon=job.mon)
            self._update_status(_("status.no_text_area"))
            return
        if n == 0 and job.error:
            msg = err_text(job.error)
            Toast(self.root, msg, ax, ay, ms=4000, kind="error", mon=job.mon)
            self._update_status(msg, "error")
            return
        if n == 0:
            Toast(self.root, _("toast.nothing_any") if auto else
                  _("toast.nothing", lang=lang_name(job.src)), ax, ay,
                  mon=job.mon)
            self._update_status(_("status.nothing_to_translate"))
            return
        self.last_job = job
        self.history.append({
            "time": time.strftime("%H:%M"), "src": job.src, "dst": job.dst,
            "original": core.plain_text(job.items, False),
            "translation": core.plain_text(job.items)})
        self.show_job(job)
        msg = (_("status.translated", n=n, t=f"{job.elapsed:.1f}") if n != 1
               else _("status.translated_one", t=f"{job.elapsed:.1f}"))
        if job.error and getattr(job.error, "code", "") == "ai_fallback":
            msg += "  " + err_text(job.error)
        elif job.error:
            msg += "  " + _("status.some_failed", e=err_text(job.error))
        self._update_status(msg, "error" if job.error else "info")

    def show_job(self, job):
        if self.s["display"] == "card" or job.rendered is None:
            self.overlays.append(Card(self, job))
        else:
            self.overlays.append(Overlay(self, job))

    # --------------------------------------------------------------- misc
    def copy_text(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update_idletasks()

    def copy_last(self):
        if self.last_job:
            self.copy_text(core.plain_text(self.last_job.items))
            self._update_status(_("status.copied_last"))
        else:
            self._update_status(_("status.nothing_yet"))

    def donate(self):
        webbrowser.open(DONATE_URL)

    def open_log_folder(self):
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if IS_WIN:
            os.startfile(_visible_config_dir())
        else:
            webbrowser.open("file://" + CONFIG_DIR)

    def help(self):
        hk = self.s["hotkey"].replace(" ", "")
        rk = self.s["repeat_hotkey"]
        rk = _("file.repeat") if rk == "Off" else rk.replace(" ", "")
        messagebox.showinfo(f"{APP} – {_('help.howto')}", _("help.text", hk=hk, rk=rk),
                            parent=self.root)

    def about(self):
        messagebox.showinfo(_("help.about", app=APP), _(
            "about.text", app=APP, ver=VERSION, author=AUTHOR, contact=CONTACT),
            parent=self.root)

    def _tk_error(self, exc, val, tb):
        log_error("".join(traceback.format_exception(exc, val, tb)))
        self.busy = False
        if self.selector:
            self.selector.close()
        if self.root.state() == "withdrawn":
            self.root.deiconify()
        self._update_status(_("status.error", e=val), "error")

    def quit(self):
        try:
            if self.root.state() == "normal":
                self.s["geometry"] = "+%d+%d" % (self.root.winfo_x(),
                                                 self.root.winfo_y())
        except tk.TclError:
            pass
        self.save()
        self._stop_hotkeys()
        self.close_results()
        self.root.destroy()


# =========================================================================== #
def single_instance():
    """Only one copy may run (two would fight over the hotkey)."""
    if not IS_WIN:
        return True
    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    single_instance.handle = k32.CreateMutexW(None, False, "SnapTranslate.Mutex.1")
    if k32.GetLastError() == 183:                  # ERROR_ALREADY_EXISTS
        hwnd = ctypes.windll.user32.FindWindowW(None, APP)
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 9)
            ctypes.windll.user32.SetForegroundWindow(hwnd)
        return False
    return True


def main():
    if "--selftest" in sys.argv:
        import selftest
        out = sys.argv[sys.argv.index("--selftest") + 1] if \
            len(sys.argv) > sys.argv.index("--selftest") + 1 else "selftest_out"
        sys.exit(selftest.run(App, out))
    if "--styles" in sys.argv:
        import storeshots
        i = sys.argv.index("--styles")
        sys.exit(storeshots.run_styles(App, sys.argv[i + 1] if len(sys.argv) > i + 1
                                       else "styles"))
    if "--storeshots" in sys.argv:
        import storeshots
        i = sys.argv.index("--storeshots")
        out = sys.argv[i + 1] if len(sys.argv) > i + 1 else "storeshots"
        sys.exit(storeshots.run(App, out))
    if not single_instance():
        return
    try:
        app = App()
        if "--minimized" in sys.argv:
            app.root.iconify()
        app.root.mainloop()
    except Exception:
        log_error(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
