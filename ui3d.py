"""Rendered (Pillow) artwork for SnapTranslate's interface: soft shadows,
gradients and glossy buttons that plain Tk widgets can't draw.

Every image is drawn at 3x and scaled down for smooth edges, then flattened onto
the colour it will sit on (no reliance on Tk alpha support). Results are cached."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

SS = 3                                    # supersampling factor


def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, f):
    """Lighten (f > 0) or darken (f < 0) a colour."""
    a = _rgb(c)
    b = (255, 255, 255) if f > 0 else (0, 0, 0)
    return "#%02x%02x%02x" % _mix(a, b, abs(f))


def _vgrad(w, h, top, bottom):
    """Vertical gradient image (RGB)."""
    col = Image.new("RGB", (1, h))
    t, b = _rgb(top), _rgb(bottom)
    col.putdata([_mix(t, b, y / max(1, h - 1)) for y in range(h)])
    return col.resize((w, h))


def _rmask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


def _shadow(w, h, r, pad, blur, dy, strength):
    """Soft drop-shadow alpha for a w x h rounded shape, on a canvas padded by pad."""
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(m).rounded_rectangle((pad, pad + dy, pad + w - 1, pad + h - 1 + dy),
                                        radius=r, fill=round(255 * strength))
    return m.filter(ImageFilter.GaussianBlur(blur))


def _panel(w, h, r, top, bottom, border=None, gloss=0.0, inner_light=0.0):
    """Rounded gradient panel as RGBA (supersampled size)."""
    body = _vgrad(w, h, top, bottom).convert("RGBA")
    if gloss:
        g = Image.new("L", (w, h), 0)
        ImageDraw.Draw(g).rounded_rectangle((2 * SS, 2 * SS, w - 2 * SS, h // 2),
                                            radius=max(1, r - 2 * SS), fill=round(255 * gloss))
        g = g.filter(ImageFilter.GaussianBlur(SS * 2))
        body = Image.composite(Image.new("RGBA", (w, h), (255, 255, 255, 255)), body, g)
    if inner_light:                                   # bevel: light top edge
        e = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(e)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=round(255 * inner_light))
        d.rounded_rectangle((0, SS * 2, w - 1, h - 1), radius=r, fill=0)
        body = Image.composite(Image.new("RGBA", (w, h), (255, 255, 255, 255)), body, e)
    if border:
        d = ImageDraw.Draw(body)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, outline=border, width=SS)
    body.putalpha(_rmask(w, h, r))
    return body


def _finish(img, bg, size):
    base = Image.new("RGBA", img.size, _rgb(bg) + (255,))
    base.alpha_composite(img)
    return base.convert("RGB").resize(size, Image.LANCZOS)


@lru_cache(maxsize=24)
def button(w, h, color, bg, state="normal", radius=None):
    """Raised glossy button (w x h px) drawn on bg. state: normal/hover/pressed."""
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    pad = 5 * SS
    top, bottom = shade(color, 0.22), shade(color, -0.18)
    dy, strength, blur = 2 * SS, 0.42, 3 * SS
    if state == "hover":
        top, bottom = shade(color, 0.32), shade(color, -0.08)
        dy, strength = 3 * SS, 0.5
    elif state == "pressed":
        top, bottom = shade(color, -0.16), shade(color, 0.02)
        dy, strength, blur = 1 * SS, 0.3, 2 * SS
    bw, bh = W - 2 * pad, H - 2 * pad
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = _shadow(bw, bh, r, pad, blur, dy, strength)
    canvas.paste(Image.new("RGBA", (W, H), _rgb(shade(color, -0.55)) + (255,)), (0, 0), sh)
    face = _panel(bw, bh, r, top, bottom, border=shade(color, -0.28),
                  gloss=0.0 if state == "pressed" else 0.22,
                  inner_light=0.0 if state == "pressed" else 0.35)
    canvas.alpha_composite(face, (pad, pad + (SS if state == "pressed" else 0)))
    return _finish(canvas, bg, (w, h))


@lru_cache(maxsize=12)
def round_button(d, color, bg, state="normal"):
    """Round, raised button (d x d px) drawn on bg."""
    return button(d, d, color, bg, state, radius=d // 2)


@lru_cache(maxsize=6)
def window_bg(w, h, card, top="#f3f7fd", bottom="#dce7f6", card_color="#ffffff",
              radius=14):
    """Window background: soft gradient + a raised white card at `card` (x0, y0, x1, y1)."""
    W, H = w * SS, h * SS
    img = _vgrad(W, H, top, bottom).convert("RGBA")
    x0, y0, x1, y1 = (v * SS for v in card)
    cw, ch, r = x1 - x0, y1 - y0, radius * SS
    pad = 14 * SS
    sh = _shadow(cw, ch, r, pad, 7 * SS, 4 * SS, 0.20)
    img.paste(Image.new("RGBA", sh.size, (20, 45, 90, 255)), (x0 - pad, y0 - pad), sh)
    face = _panel(cw, ch, r, card_color, shade(card_color, -0.015), border="#d3deeb")
    img.alpha_composite(face, (x0, y0))
    return img.convert("RGB").resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=8)
def pill(w, h, top="#3b4049", bottom="#1d2025", key="#010101", radius=None, border="#4c525c"):
    """Dark glossy toolbar / toast shape on a transparent-key colour."""
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    face = _panel(W, H, r, top, bottom, border=border, gloss=0.10, inner_light=0.18)
    return _finish(face, key, (w, h))


@lru_cache(maxsize=8)
def chip(w, h, color, bg, radius=None):
    """Flat rounded highlight (hover state of toolbar buttons)."""
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    face = _panel(W, H, r, shade(color, 0.08), shade(color, -0.05))
    return _finish(face, bg, (w, h))


def pill_rgba(w, h, top="#3b4049", bottom="#1d2025", radius=None, border="#4c525c"):
    """Dark glossy pill as RGBA (to composite onto any image)."""
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    face = _panel(W, H, r, top, bottom, border=border, gloss=0.10, inner_light=0.18)
    return face.resize((w, h), Image.LANCZOS)


def chip_rgba(w, h, color, radius=None):
    """Rounded highlight as RGBA (to composite onto a toolbar image)."""
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    face = _panel(W, H, r, shade(color, 0.10), shade(color, -0.06), gloss=0.12)
    return face.resize((w, h), Image.LANCZOS)


def logo(src, px):
    """App icon (from the .ico/.png) at px size, flattened on transparent RGBA."""
    try:
        im = Image.open(src)
        if getattr(im, "n_frames", 1) > 1 or im.format == "ICO":
            sizes = sorted(im.info.get("sizes", []) or [im.size])
            im.size = max(sizes)
        im = im.convert("RGBA")
        return im.resize((px, px), Image.LANCZOS)
    except Exception:
        return None


def on_bg(img, bg_img, xy):
    """Composite RGBA img onto a crop of bg_img (so it sits on a gradient)."""
    x, y = xy
    crop = bg_img.crop((x, y, x + img.width, y + img.height)).convert("RGBA")
    crop.alpha_composite(img)
    return crop.convert("RGB")


__all__ = ["button", "round_button", "window_bg", "pill", "chip", "logo", "on_bg",
           "shade", "chip_rgba", "pill_rgba"]
