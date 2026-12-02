"""Draws snaptranslate.ico (build step)."""
import os
from PIL import Image, ImageDraw, ImageFont

W = 256
F = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def font(names, size):
    for n in names:
        p = os.path.join(F, n)
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((8, 8, W - 8, W - 8), radius=52, fill=(26, 115, 232))
# selection-box corners
c, L, t = (255, 255, 255, 150), 44, 10
for (x, y, dx, dy) in ((30, 30, 1, 1), (W - 30, 30, -1, 1),
                       (30, W - 30, 1, -1), (W - 30, W - 30, -1, -1)):
    d.line((x, y, x + dx * L, y), fill=c, width=t)
    d.line((x, y, x, y + dy * L), fill=c, width=t)
d.text((70, 128), "文", font=font(["msyhbd.ttc", "msyh.ttc"], 112), fill="white",
       anchor="mm")
d.text((176, 140), "A", font=font(["segoeuib.ttf", "arialbd.ttf"], 118),
       fill=(255, 236, 120), anchor="mm")
img.save("snaptranslate.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                                     (64, 64), (128, 128), (256, 256)])
img.save("snaptranslate_icon.png")
print("icon ok")
