"""SnapTranslate's icon artwork (shared by make_icon.py and store/make_assets.py)."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _grad(w, h, top, bottom):
    col = Image.new("RGB", (1, h))
    col.putdata([tuple(round(top[i] + (bottom[i] - top[i]) * y / (h - 1)) for i in range(3))
                 for y in range(h)])
    return col.resize((w, h))


def draw(px, cjk_font, latin_font, cjk_index=0):
    """Glossy 3D icon, px x px RGBA. Fonts are file paths."""
    W = 1024
    k = W / 256
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    box = (int(14 * k), int(10 * k), int(242 * k), int(238 * k))
    r = int(50 * k)
    # drop shadow
    sh = Image.new("L", (W, W), 0)
    ImageDraw.Draw(sh).rounded_rectangle((box[0], box[1] + int(6 * k), box[2], box[3] + int(6 * k)),
                                         radius=r, fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(7 * k))
    img.paste(Image.new("RGBA", (W, W), (10, 40, 100, 255)), (0, 0), sh)
    # body with gradient
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=r, fill=255)
    body = _grad(W, W, (70, 150, 255), (18, 86, 200)).convert("RGBA")
    img.paste(body, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # bevel: light rim on top, darker rim on bottom
    d.rounded_rectangle(box, radius=r, outline=(255, 255, 255, 70), width=int(2 * k))
    # gloss on the upper half
    g = Image.new("L", (W, W), 0)
    ImageDraw.Draw(g).rounded_rectangle((box[0] + int(6 * k), box[1] + int(5 * k),
                                         box[2] - int(6 * k), int(118 * k)),
                                        radius=int(44 * k), fill=60)
    g = g.filter(ImageFilter.GaussianBlur(4 * k))
    gl = Image.new("RGBA", (W, W), (255, 255, 255, 255))
    gl.putalpha(g)
    img.alpha_composite(Image.composite(gl, Image.new("RGBA", (W, W), (0, 0, 0, 0)), mask))
    d = ImageDraw.Draw(img)
    # selection-box corners
    c, L, t = (255, 255, 255, 170), 40 * k, int(10 * k)
    for (x, y, dx, dy) in ((36, 32, 1, 1), (220, 32, -1, 1), (36, 216, 1, -1), (220, 216, -1, -1)):
        x, y = x * k, y * k
        d.line((x, y, x + dx * L, y), fill=c, width=t)
        d.line((x, y, x, y + dy * L), fill=c, width=t)
    # glyphs with a soft shadow
    glyph = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glyph)
    fc = ImageFont.truetype(cjk_font, int(108 * k), index=cjk_index)
    fl = ImageFont.truetype(latin_font, int(118 * k))
    gd.text((76 * k, 124 * k), "文", font=fc, fill=(255, 255, 255, 255), anchor="mm")
    gd.text((178 * k, 136 * k), "A", font=fl, fill=(255, 226, 92, 255), anchor="mm")
    shadow = Image.new("RGBA", (W, W), (0, 20, 70, 0))
    shadow.putalpha(glyph.getchannel("A").point(lambda v: v * 0.45).filter(
        ImageFilter.GaussianBlur(4 * k)))
    img.alpha_composite(shadow, (0, int(5 * k)))
    img.alpha_composite(glyph)
    return img.resize((px, px), Image.LANCZOS)
