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


# ------------------------------------------------------------ window styles
def _hgrad(w, h, left, right):
    row = Image.new("RGB", (w, 1))
    a, b = _rgb(left), _rgb(right)
    row.putdata([_mix(a, b, x / max(1, w - 1)) for x in range(w)])
    return row.resize((w, h))


def _glow(size, box, r, color, blur, strength):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=r, fill=round(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGBA", size, _rgb(color) + (255,))
    layer.putalpha(m)
    return layer


@lru_cache(maxsize=6)
def scene(w, h, card, band_h, style, colors):
    """Window background for a window style.
    colors: (bg, bg2, card, border, accent, accent2, dark)."""
    bg, bg2, cardc, border, acc, acc2, dark = colors
    W, H = w * SS, h * SS
    x0, y0, x1, y1 = (v * SS for v in card)
    cw, ch, r = x1 - x0, y1 - y0, 16 * SS
    img = _vgrad(W, H, bg, bg2).convert("RGBA")
    if style == "aurora":
        bh = band_h * SS
        band = _hgrad(W, bh, acc, acc2).convert("RGBA")
        # soft light blooms for depth
        bloom = Image.new("L", (W, bh), 0)
        d = ImageDraw.Draw(bloom)
        d.ellipse((-W // 4, -bh, W // 2, bh), fill=70)
        d.ellipse((W // 2, -bh // 2, W + W // 3, bh + bh // 3), fill=45)
        bloom = bloom.filter(ImageFilter.GaussianBlur(28 * SS))
        band.paste(Image.new("RGBA", (W, bh), (255, 255, 255, 255)), (0, 0), bloom)
        img.paste(band, (0, 0))
        # thin highlight line under the band
        ImageDraw.Draw(img).line((0, bh, W, bh), fill=_rgb(shade(acc2, 0.35)) + (255,),
                                 width=SS)
        sh = _shadow(cw, ch, r, 14 * SS, 9 * SS, 6 * SS, 0.32 if dark else 0.22)
        img.paste(Image.new("RGBA", sh.size, (8, 20, 60, 255)), (x0 - 14 * SS, y0 - 14 * SS), sh)
        face = _panel(cw, ch, r, cardc, cardc, border=border)
        img.alpha_composite(face, (x0, y0))
    elif style == "neon":
        for (cx, cy, col, s) in ((0, H, acc, 0.35), (W, 0, acc2, 0.30)):
            g = Image.new("L", (W, H), 0)
            ImageDraw.Draw(g).ellipse((cx - W // 2, cy - H // 2, cx + W // 2, cy + H // 2),
                                      fill=round(255 * s))
            g = g.filter(ImageFilter.GaussianBlur(60 * SS))
            layer = Image.new("RGBA", (W, H), _rgb(col) + (255,))
            layer.putalpha(g)
            img.alpha_composite(layer)
        img.alpha_composite(_glow((W, H), (x0, y0, x1, y1), r, acc, 10 * SS,
                                  0.85 if dark else 0.55))
        face = _panel(cw, ch, r, cardc, cardc, border=None)
        img.alpha_composite(face, (x0, y0))
        edge = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        ImageDraw.Draw(edge).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=r,
                                               outline=_rgb(acc) + (255,), width=2 * SS)
        img.alpha_composite(edge, (x0, y0))
    else:                                                # glass
        tint = Image.new("L", (W, H), 0)
        ImageDraw.Draw(tint).ellipse((W // 3, -H // 2, W + W // 2, H // 2), fill=50)
        tint = tint.filter(ImageFilter.GaussianBlur(50 * SS))
        layer = Image.new("RGBA", (W, H), _rgb(acc) + (255,))
        layer.putalpha(tint)
        img.alpha_composite(layer)
        pad = 14 * SS
        sh = _shadow(cw, ch, r, pad, 7 * SS, 4 * SS, 0.30 if dark else 0.20)
        img.paste(Image.new("RGBA", sh.size, (20, 45, 90, 255)), (x0 - pad, y0 - pad), sh)
        face = _panel(cw, ch, r, cardc, shade(cardc, -0.015), border=border,
                      inner_light=0.0 if dark else 0.0)
        img.alpha_composite(face, (x0, y0))
    return img.convert("RGB").resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=12)
def fancy_button(w, h, style, acc, acc2, bg, state="normal", radius=None):
    """Main action button for a window style (on background colour bg)."""
    if style == "glass":
        return button(w, h, acc, bg, state, radius)
    W, H = w * SS, h * SS
    r = (radius if radius is not None else h // 2) * SS
    pad = 7 * SS
    bw, bh = W - 2 * pad, H - 2 * pad
    lift = {"normal": 0, "hover": -1, "pressed": 1}[state] * SS
    canvas = Image.new("RGBA", (W, H), _rgb(bg) + (255,))
    if style == "neon":
        canvas.alpha_composite(_glow((W, H), (pad, pad + lift, W - pad, H - pad + lift), r,
                                     acc, 5 * SS, {"normal": 0.7, "hover": 1.0,
                                                   "pressed": 0.45}[state]))
    else:
        sh = _shadow(bw, bh, r, pad, 4 * SS, 3 * SS, 0.45 if state != "pressed" else 0.25)
        canvas.paste(Image.new("RGBA", (W, H), _rgb(shade(acc, -0.5)) + (255,)), (0, 0), sh)
    a, b = (acc, acc2) if style == "aurora" else (acc, shade(acc, -0.12))
    if state == "hover":
        a, b = shade(a, 0.10), shade(b, 0.10)
    elif state == "pressed":
        a, b = shade(a, -0.12), shade(b, -0.12)
    face = _hgrad(bw, bh, a, b).convert("RGBA")
    g = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(g).rounded_rectangle((2 * SS, 2 * SS, bw - 2 * SS, bh // 2), radius=r,
                                        fill=55 if state != "pressed" else 20)
    g = g.filter(ImageFilter.GaussianBlur(2 * SS))
    face.paste(Image.new("RGBA", (bw, bh), (255, 255, 255, 255)), (0, 0), g)
    face.putalpha(_rmask(bw, bh, r))
    canvas.alpha_composite(face, (pad, pad + lift))
    return canvas.convert("RGB").resize((w, h), Image.LANCZOS)


@lru_cache(maxsize=16)
def tab_chip(w, h, color, alpha, bg_crop_key=None):
    """Rounded translucent highlight for a menu tab (RGBA)."""
    W, H = w * SS, h * SS
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2,
                                        fill=round(255 * alpha))
    out = Image.new("RGBA", (W, H), _rgb(color) + (255,))
    out.putalpha(m)
    return out.resize((w, h), Image.LANCZOS)
