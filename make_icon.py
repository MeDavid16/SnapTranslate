"""Draws snaptranslate.ico and snaptranslate_icon.png (build step)."""
import os

from icon_art import draw

F = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def pick(names):
    for n in names:
        p = os.path.join(F, n)
        if os.path.isfile(p):
            return p
    raise SystemExit("icon fonts not found: " + ", ".join(names))


img = draw(256, pick(["msyhbd.ttc", "msyh.ttc"]), pick(["segoeuib.ttf", "arialbd.ttf"]))
img.save("snaptranslate.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                                     (64, 64), (128, 128), (256, 256)])
img.save("snaptranslate_icon.png")
print("icon ok")
