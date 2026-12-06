"""Draws the Store tile images (Assets/) and listing logo from the app's icon design."""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from icon_art import draw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def logo(px):
    return draw(px, CJK, LATIN)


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
