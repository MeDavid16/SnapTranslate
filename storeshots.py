"""Makes the Microsoft Store screenshots with the real app on the real screen.

Run:  SnapTranslate.exe --storeshots <folder>

A full-HD "stage" (sample pages + a caption) is shown on screen; SnapTranslate
then translates parts of it through its normal capture flow (real text
recognition, real online translation, real overlay windows), and each finished
scene is captured from the screen at full resolution as a PNG."""

import os
import sys
import time
import tkinter as tk
import traceback

from PIL import Image, ImageDraw, ImageFilter, ImageTk

import core

FULL = (1920, 1080)

SCENES = [
    {
        "file": "1-translate-in-place.png",
        "caption": "Translate anything on your screen in a snap",
        "sub": "Japanese → English, drawn right over the original",
        "src": "Japanese", "dst": "English", "script": "ja",
        "title": "京都の朝ごはん散歩",
        "subtitle": "地元の人が通う、静かな名店めぐり",
        "paras": [
            "朝の京都は観光客が少なく、ゆっくりと街を歩くことができます。錦市場の近くには、"
            "地元の人に愛される小さな食堂がいくつもあります。",
            "おすすめは、炊きたてのご飯と季節の野菜を使った定食です。多くの店は午前七時に"
            "開店し、売り切れ次第閉店します。",
            "お店に入る前に、入口の食券機で注文してください。現金のみの店も多いので、"
            "小銭を用意しておくと便利です。",
        ],
    },
    {
        "file": "2-drag-a-box.png",
        "caption": "Press Ctrl+Alt+T and drag a box around any text",
        "sub": "Works in games, images, PDFs, videos and apps that won't let you copy",
        "src": "Spanish", "dst": "English", "script": "latin", "selecting": True,
        "title": "Menú del día",
        "subtitle": "Lunes a viernes, de 13:00 a 16:00",
        "menu": [
            ("Sopa de lentejas con chorizo", "6,50 €"),
            ("Ensalada de tomate y queso fresco", "7,00 €"),
            ("Pollo asado con patatas al horno", "11,50 €"),
            ("Merluza a la plancha con verduras", "13,00 €"),
            ("Tarta de queso casera", "4,50 €"),
            ("Café o infusión incluidos", ""),
        ],
    },
    {
        "file": "3-menus-and-tables.png",
        "caption": "Menus and tables keep their layout",
        "sub": "Spanish → English",
        "src": "Spanish", "dst": "English", "script": "latin",
        "title": "Menú del día",
        "subtitle": "Lunes a viernes, de 13:00 a 16:00",
        "menu": [
            ("Sopa de lentejas con chorizo", "6,50 €"),
            ("Ensalada de tomate y queso fresco", "7,00 €"),
            ("Pollo asado con patatas al horno", "11,50 €"),
            ("Merluza a la plancha con verduras", "13,00 €"),
            ("Tarta de queso casera", "4,50 €"),
            ("Café o infusión incluidos", ""),
        ],
    },
    {
        "file": "4-side-by-side.png",
        "caption": "See both at once: side by side or stacked",
        "sub": "The original stays visible next to its translation",
        "src": "Japanese", "dst": "English", "script": "ja", "view": "side",
        "narrow": True,
        "title": "第三章　森の約束",
        "subtitle": "リナとカイの会話",
        "paras": [
            "リナ「本当にこの道で合ってるの？」",
            "カイ「たぶんね。地図は雨でにじんで読めないけど。」",
            "リナ「たぶんって…。暗くなる前に村に着かないと。」",
        ],
    },
    {
        "file": "5-auto-detect.png",
        "caption": "Detects the language for you, even on mixed screens",
        "sub": "Auto-detect: Korean is translated, English is left as it is",
        "src": "Auto", "dst": "English", "script": "ko",
        "title": "이번 주 업데이트",
        "subtitle": "Patch notes · version 2.4",
        "paras": [
            "새로운 지역 '얼음 계곡'이 추가되었습니다.",
            ("Fixed a crash when opening the inventory.", "latin"),
            "보스 몬스터의 체력이 10% 감소했습니다.",
            ("Improved loading times on older PCs.", "latin"),
            "주말 동안 경험치 두 배 이벤트가 진행됩니다.",
        ],
    },
    {
        "file": "6-any-direction.png",
        "caption": "Five languages, in any direction",
        "sub": "English → Chinese (Simplified)",
        "src": "English", "dst": "Chinese (Simplified)", "script": "latin",
        "title": "Getting Started with Home Gardening",
        "subtitle": "Simple steps for your first vegetable garden",
        "paras": [
            "Choose a sunny spot that gets at least six hours of light each day. Most "
            "vegetables grow best in loose soil that drains well after rain.",
            "Start with easy plants such as lettuce, beans and tomatoes. Water them early "
            "in the morning so the leaves can dry before evening.",
            "Add a thin layer of compost every few weeks to keep the soil healthy.",
        ],
    },
    {
        "file": "7-magnifier.png",
        "caption": "Magnify small text, crisp at every zoom",
        "sub": "Korean → English with the built-in magnifier",
        "src": "Korean", "dst": "English", "script": "ko", "magnify": True,
        "title": "도서관 이용 안내",
        "subtitle": "방문 전에 꼭 확인해 주세요",
        "small": True,
        "paras": [
            "평일에는 오전 9시부터 오후 9시까지, 주말에는 오후 6시까지 운영합니다.",
            "책은 한 번에 다섯 권까지 빌릴 수 있으며, 대출 기간은 2주입니다.",
            "열람실에서는 휴대전화를 무음으로 설정하고 음식물 섭취를 삼가 주세요.",
            "분실한 책은 같은 책으로 교체하거나 정가로 변상해야 합니다.",
        ],
    },
    {
        "file": "8-text-card-and-languages.png",
        "caption": "Prefer plain text? Open it as a card",
        "sub": "Chinese → English · interface shown in 简体中文 (6 interface languages)",
        "sub_script": "zh-CN",
        "src": "Chinese (Simplified)", "dst": "English", "script": "zh-CN", "card": True,
        "ui": "zh-CN",
        "title": "智能保温杯使用说明",
        "subtitle": "首次使用前请仔细阅读",
        "paras": [
            "首次使用前，请用温水清洗杯身和杯盖，不要使用洗碗机。",
            "长按杯盖上的按钮三秒即可开机，屏幕会显示当前水温。",
            "本产品可保温十二小时，请勿装入碳酸饮料或放入微波炉加热。",
        ],
    },
]


# --------------------------------------------------------------- drawing
def _grad(w, h, top, bottom):
    col = Image.new("RGB", (1, h))
    col.putdata([tuple(round(top[i] + (bottom[i] - top[i]) * y / max(1, h - 1))
                       for i in range(3)) for y in range(h)])
    return col.resize((w, h))


def _wrap(text, font, width, cjk):
    words = list(text) if cjk else text.split(" ")
    lines, cur = [], ""
    for w in words:
        cand = cur + w if cjk else (cur + " " + w).strip()
        if font.getlength(cand) <= width or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _win11_frame(d, img, box, rad, p, sc):
    """Window frame in the Windows 11 style: light title bar with an icon and
    title on the left, minimize / maximize / close on the right."""
    x0, y0, x1, y1 = box
    bar = p(44)
    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=(255, 255, 255),
                        outline=(205, 208, 214), width=1)
    d.rounded_rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + bar), radius=rad, fill=(243, 243, 243))
    d.rectangle((x0 + 1, y0 + rad, x1 - 1, y0 + bar), fill=(243, 243, 243))
    d.line((x0 + 1, y0 + bar, x1 - 1, y0 + bar), fill=(229, 229, 229), width=1)
    # small document icon
    ix, iy, s = x0 + p(16), y0 + (bar - p(18)) // 2, p(18)
    d.rounded_rectangle((ix, iy, ix + s * 3 // 4, iy + s), radius=p(2), fill=(0, 103, 192))
    for k in range(3):
        yy = iy + p(5) + k * p(4)
        d.line((ix + p(3), yy, ix + s * 3 // 4 - p(3), yy), fill=(255, 255, 255), width=1)
    title = sc.get("window", sc["title"])
    tscript = "latin" if title.isascii() else sc["script"]
    tf = core.font_for(tscript, p(14))
    d.text((x0 + p(44), y0 + bar // 2), title, font=tf, fill=(28, 28, 28), anchor="lm")
    # caption buttons, 46 px each
    bw, cy, gc = p(46), y0 + bar // 2, (28, 28, 28)
    cx = x1 - bw // 2                                           # close
    a = p(5)
    d.line((cx - a, cy - a, cx + a, cy + a), fill=gc, width=max(1, p(1)))
    d.line((cx - a, cy + a, cx + a, cy - a), fill=gc, width=max(1, p(1)))
    cx -= bw                                                    # maximize
    d.rectangle((cx - a, cy - a, cx + a, cy + a), outline=gc, width=max(1, p(1)))
    cx -= bw                                                    # minimize
    d.line((cx - a, cy, cx + a, cy), fill=gc, width=max(1, p(1)))


def compose(sc, W, H, chrome="win"):
    """Stage image and the box (x0, y0, x1, y1) to translate, in stage pixels."""
    S = W / FULL[0]
    p = lambda v: round(v * S)
    img = _grad(W, H, (24, 44, 92), (61, 34, 108)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # soft light blobs for depth
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((p(-200), p(500), p(900), p(1400)), fill=70)
    gd.ellipse((p(1300), p(-300), p(2300), p(600)), fill=55)
    glow = glow.filter(ImageFilter.GaussianBlur(p(120)))
    img.paste(Image.new("RGBA", (W, H), (90, 150, 255, 255)), (0, 0), glow)
    d = ImageDraw.Draw(img)
    cap = core.font_for("latin/b", p(50))
    sub = core.font_for(sc.get("sub_script", "latin"), p(25))
    d.text((p(120), p(56)), sc["caption"], font=cap, fill=(255, 255, 255))
    d.text((p(122), p(126)), sc["sub"], font=sub, fill=(196, 212, 255))

    # page window with a shadow (a Windows 11 style window)
    x0, y0, x1, y1 = p(120), p(200), p(820 if sc.get("narrow") else 1160), p(1010)
    rad = p(18) if chrome == "mac" else p(9)
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + p(14), x1, y1 + p(14)), radius=rad,
                                         fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(p(22)))
    img.paste(Image.new("RGBA", (W, H), (5, 10, 30, 255)), (0, 0), sh)
    d = ImageDraw.Draw(img)
    if chrome == "mac":            # (older screenshots; kept to update them)
        d.rounded_rectangle((x0, y0, x1, y1), radius=rad, fill=(255, 255, 255))
        d.rounded_rectangle((x0, y0, x1, y0 + p(58)), radius=rad, fill=(238, 241, 246))
        d.rectangle((x0, y0 + p(40), x1, y0 + p(58)), fill=(238, 241, 246))
        for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
            cx = x0 + p(30) + i * p(26)
            d.ellipse((cx - p(8), y0 + p(21), cx + p(8), y0 + p(37)), fill=c)
        d.rounded_rectangle((x0 + p(130), y0 + p(14), x1 - p(30), y0 + p(44)),
                            radius=p(15), fill=(255, 255, 255), outline=(214, 220, 230))
    else:
        _win11_frame(d, img, (x0, y0, x1, y1), rad, p, sc)

    script = sc["script"]
    cjk = script in ("ja", "zh-CN", "zh-TW")
    small = sc.get("small")
    tf = core.font_for(script + "/b", p(44 if not small else 38))
    sf = core.font_for(script, p(25 if not small else 22))
    bf = core.font_for(script, p(27 if not small else 17))
    tx, ty = x0 + p(70), y0 + p(105)
    box_top = ty - p(26)
    d.text((tx, ty), sc["title"], font=tf, fill=(24, 46, 96))
    ty += p(70 if not small else 62)
    if sc["subtitle"].isascii():
        sf = core.font_for("latin", sf.size)
    d.text((tx, ty), sc["subtitle"], font=sf, fill=(110, 120, 135))
    ty += p(62)
    d.line((tx, ty, x1 - p(70), ty), fill=(226, 230, 236), width=p(2))
    ty += p(34)
    width = x1 - x0 - p(140)
    if "menu" in sc:
        for name, price in sc["menu"]:
            d.text((tx, ty), name, font=bf, fill=(35, 40, 48))
            if price:
                pw = bf.getlength(price)
                d.text((x1 - p(70) - pw, ty), price, font=bf, fill=(26, 115, 232))
            ty += p(66)
            d.line((tx, ty - p(18), x1 - p(70), ty - p(18)), fill=(238, 241, 245), width=1)
    else:
        lh = p(46 if not small else 30)
        for para in sc["paras"]:
            pscript = script
            if isinstance(para, tuple):
                para, pscript = para
            pf = bf if pscript == script else core.font_for(pscript, bf.size)
            pcjk = pscript in ("ja", "zh-CN", "zh-TW")
            for line in _wrap(para, pf, width, pcjk):
                d.text((tx, ty), line, font=pf, fill=(40, 44, 52))
                ty += lh
            ty += p(22 if not small else 16)
    box = (tx - p(30), box_top, x1 - p(40), min(y1 - p(12), ty + p(10)))
    return img.convert("RGB"), box


# ------------------------------------------------------------------ run
def _grab(rect):
    with core_mss() as sct:
        shot = sct.grab({"left": rect[0], "top": rect[1], "width": rect[2],
                         "height": rect[3]})
        return Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")


def core_mss():
    import mss
    return mss.MSS() if hasattr(mss, "MSS") else mss.mss()


def run(App, outdir):
    import i18n
    import selftest
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)
    log_path = os.path.join(outdir, "storeshots_log.txt")

    def log(msg):
        print(msg, flush=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    open(log_path, "w").close()
    for f in os.listdir(outdir):                  # drop shots from older versions
        if f.lower().endswith(".png"):
            try:
                os.remove(os.path.join(outdir, f))
            except OSError:
                pass
    log(f"storeshots {time.strftime('%Y-%m-%d %H:%M')}")

    app = App(test_mode=True)
    root = app.root
    with core_mss() as sct:
        mon = dict(sct.monitors[1])
    W, H = FULL
    if mon["width"] < W or mon["height"] < H:
        W, H = 1366, 768
    sx = mon["left"] + (mon["width"] - W) // 2
    sy = mon["top"] + (mon["height"] - H) // 2
    log(f"monitor {mon}, stage {W}x{H} at {sx},{sy}, dpi x{app.k:.2f}")
    stage = tk.Toplevel(root)
    stage.overrideredirect(True)
    stage.attributes("-topmost", True)
    stage.geometry(f"{W}x{H}+{sx}+{sy}")
    scv = tk.Canvas(stage, width=W, height=H, highlightthickness=0, bd=0)
    scv.pack()
    sid = scv.create_image(0, 0, anchor="nw")
    S = W / FULL[0]

    def place():
        """Main window to the right of the sample page (re-applied: some window
        managers reset the position after the window is rebuilt)."""
        root.update_idletasks()
        rw, rh = root.winfo_width(), root.winfo_height()
        x = sx + W - rw - round(40 * S)
        y = sy + H - rh - round(60 * S)
        for _ in range(2):
            root.geometry(f"+{x}+{y}")
            root.update()

    def restack():
        """Page at the bottom, translation windows above it, main window on top."""
        wins = [stage]
        for o in app.overlays:
            wins += [w for w in (getattr(o, "win", None), getattr(o, "bar", None)) if w]
        for w in wins + [root]:
            try:
                w.attributes("-topmost", False)
            except tk.TclError:
                pass
        for w in wins + [root]:
            try:
                w.lift()
                w.update()
            except tk.TclError:
                pass

    def gen():
        for sc in SCENES:
            try:
                app.close_results()
                app.set_ui_lang(sc.get("ui", "en"))
                app.v_display.set("card" if sc.get("card") else sc.get("view", "overlay"))
                app._display_changed()
                app.v_src.set(sc["src"])
                app.v_dst.set(sc["dst"])
                app._langs_changed()
                img, box = compose(sc, W, H)
                stage._img = ImageTk.PhotoImage(img)
                scv.itemconfigure(sid, image=stage._img)
                stage.attributes("-topmost", True)
                stage.lift()
                root.attributes("-topmost", True)
                root.lift()
                app._update_status()
                place()
                yield 700
                place()
                fake = ({"left": sx, "top": sy, "width": W, "height": H}, img)
                app.grab_monitor = lambda fake=fake: fake
                app.capture()
                yield from selftest.wait(lambda: app.selector is not None, 6)
                sel = app.selector
                if sel is None:
                    log(f"[FAIL] {sc['file']}: selector did not open")
                    continue
                sel.win.update()
                cv = sel.cv
                x0, y0, x1, y1 = box
                cv.event_generate("<ButtonPress-1>", x=x0, y=y0)
                steps = 8
                stop = 0.72 if sc.get("selecting") else 1.0
                for i in range(1, steps + 1):
                    t = stop * i / steps
                    cv.event_generate("<B1-Motion>", x=round(x0 + (x1 - x0) * t),
                                      y=round(y0 + (y1 - y0) * t))
                    cv.update()
                if sc.get("selecting"):
                    yield 500
                    _grab((sx, sy, W, H)).save(os.path.join(outdir, sc["file"]))
                    log(f"[OK] {sc['file']}")
                    sel.cancel()
                    yield 400
                    continue
                cv.event_generate("<ButtonRelease-1>", x=x1, y=y1)
                yield from selftest.wait(lambda: not app.busy and app.overlays, 45)
                if not app.overlays:
                    log(f"[FAIL] {sc['file']}: no result - {app.v_status.get()}")
                    continue
                place()
                restack()
                yield 900
                ov = app.overlays[0]
                if sc.get("magnify") and hasattr(ov, "toggle_magnifier"):
                    for w in (ov.win, ov.bar):
                        w.attributes("-topmost", True)
                    ov.toggle_magnifier()
                    yield 300
                    if ov.mag:
                        ov.win.update()
                        tx = sx + x0 + round((x1 - x0) * 0.40) - ov.win.winfo_rootx()
                        ty = sy + y0 + round((y1 - y0) * 0.80) - ov.win.winfo_rooty()
                        ov.mag.move(tx, ty)
                    yield 600
                _grab((sx, sy, W, H)).save(os.path.join(outdir, sc["file"]))
                log(f"[OK] {sc['file']}  status: {app.v_status.get()}")
            except Exception:
                log(f"[FAIL] {sc['file']}: {traceback.format_exc()}")
        app.close_results()

    g = gen()

    def step():
        try:
            root.after(next(g), step)
        except StopIteration:
            log("done")
            app.quit()
        except Exception:
            log(traceback.format_exc())
            app.quit()
    root.after(600, step)
    root.mainloop()
    return 0


def run_styles(App, outdir):
    """Capture the main window in every window style, light and dark."""
    import theme
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)
    app = App(test_mode=True)
    root = app.root

    def gen():
        yield 600
        for style in theme.WINDOW_STYLES:
            for mode, pal in (("light", "blue"), ("dark", "purple")):
                app.s.update(ui_style=style, mode=mode, palette=pal)
                app._restyle()
                root.lift()
                yield 700
                root.update()
                x, y = root.winfo_rootx(), root.winfo_rooty()
                w, h = root.winfo_width(), root.winfo_height()
                _grab((x, y, w, h)).save(os.path.join(outdir, f"style-{style}-{mode}.png"))
        app.quit()

    g = gen()

    def step():
        try:
            root.after(next(g), step)
        except StopIteration:
            pass
    root.after(300, step)
    root.mainloop()
    return 0
