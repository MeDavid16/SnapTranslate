"""Draws the Store tile images (Assets/) and listing logo from the app's icon design."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"


def logo(px):
    W = 1024
    k = W / 256
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8 * k, 8 * k, W - 8 * k, W - 8 * k), radius=52 * k, fill=(26, 115, 232))
    c, L, t = (255, 255, 255, 150), 44 * k, int(10 * k)
    for (x, y, dx, dy) in ((30, 30, 1, 1), (226, 30, -1, 1), (30, 226, 1, -1), (226, 226, -1, -1)):
        x, y = x * k, y * k
        d.line((x, y, x + dx * L, y), fill=c, width=t)
        d.line((x, y, x, y + dy * L), fill=c, width=t)
    d.text((70 * k, 128 * k), "文", font=ImageFont.truetype(CJK, int(108 * k), index=0), fill="white", anchor="mm")
    d.text((176 * k, 140 * k), "A", font=ImageFont.truetype(CJK, int(122 * k), index=0), fill=(255, 236, 120), anchor="mm")
    return img.resize((px, px), Image.LANCZOS)


def put(size, icon, name, folder="Assets"):
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    s = logo(icon)
    im.alpha_composite(s, ((w - icon) // 2, (h - icon) // 2))
    im.save(os.path.join(HERE, folder, name), optimize=True)


put((44, 44), 44, "Square44x44Logo.png")
put((150, 150), 120, "Square150x150Logo.png")
put((310, 150), 110, "Wide310x150Logo.png")
put((50, 50), 50, "StoreLogo.png")
put((300, 300), 300, "StoreLogo-300x300.png", "listing")
logo(1024).save(os.path.join(HERE, "listing", "AppIcon-1024.png"), optimize=True)
print("assets ok")
