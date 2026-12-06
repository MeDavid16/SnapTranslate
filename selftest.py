"""Automated QA for SnapTranslate. Run:  SnapTranslate.exe --selftest <folder>
Writes report.txt and rendered before/after images into <folder>."""

import difflib
import gc
import os
import sys
import time
import traceback
import urllib.error

from PIL import Image

import core
import scenes


def rss_mb():
    try:
        if os.name == "nt":
            import ctypes
            import ctypes.wintypes as wt

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t),
                            ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t),
                            ("PeakPagefileUsage", ctypes.c_size_t)]
            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wt.HANDLE
            k32.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(PMC),
                                                    wt.DWORD]
            k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc),
                                        pmc.cb)
            return pmc.WorkingSetSize / 2 ** 20
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2 ** 20
    except Exception:
        return -1.0


class Report:
    def __init__(self, outdir):
        self.outdir = outdir
        self.lines = []
        self.fails = 0
        self.passes = 0

    def log(self, msg):
        self.lines.append(msg)
        print(msg, flush=True)
        try:                      # write as we go: a hang shows where it stopped
            with open(os.path.join(self.outdir, "report.txt"), "a",
                      encoding="utf-8") as f:
                f.write(msg + "\n")
        except Exception:
            pass

    def check(self, name, ok, detail=""):
        if ok:
            self.passes += 1
        else:
            self.fails += 1
        self.log(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
        return ok

    def write(self):
        self.log(f"\nSUMMARY: {self.passes} passed, {self.fails} failed")


def flat(s):
    return "".join(s.split())


# ---------------------------------------------------------------- headless
def engine_tests(R):
    R.log("== Engine")
    exe = core.Engine.locate()
    R.check("tesseract found", bool(exe), str(exe))
    langs = core.Engine.languages()
    need = {"eng", "spa", "chi_sim", "chi_tra", "kor", "jpn"}
    R.check("all 6 language models present", need <= langs, ", ".join(sorted(langs)))
    for sc in ("latin", "zh-CN", "zh-TW", "ja", "ko"):
        core.font_for(sc, 16)
        p = core._font_path.get(sc)
        R.check(f"font for {sc}", p is not None, str(p))


def ocr_tests(R):
    R.log("== OCR accuracy (synthetic screens)")
    allacc = []
    for lang in scenes.SAMPLES:
        accs, times = [], []
        for sc in scenes.SCENES:
            img, truth = scenes.make_scene(sc, lang)
            t = time.time()
            items = core.read_items(img, core.LANGUAGES[lang][0])
            times.append(time.time() - t)
            a = difflib.SequenceMatcher(None, flat("".join(i.text for i in items)),
                                        flat("".join(truth))).ratio()
            accs.append(a)
            if a < 0.8:
                R.log(f"     low: {lang}/{sc} {a:.2f} {[i.text for i in items]}")
        m = sum(accs) / len(accs)
        allacc += accs
        R.check(f"OCR {lang}", m >= 0.85,
                f"accuracy {m:.0%}, avg {sum(times) / len(times) * 1000:.0f} ms")
    R.check("OCR overall", sum(allacc) / len(allacc) >= 0.9,
            f"{sum(allacc) / len(allacc):.1%}")


def translate_tests(R):
    R.log("== Translation (live)")
    pairs = [(l, "English") for l in scenes.SAMPLES if l != "English"] + \
            [("English", l) for l in scenes.SAMPLES if l != "English"]
    for src, dst in pairs:
        S = scenes.SAMPLES[src]
        texts = [S["heading"]] + [m for m, _ in S["menu"]] + S["subtitle"]
        t = time.time()
        res, err = core.translate(texts, core.LANGUAGES[src][1], core.LANGUAGES[dst][1])
        dt = time.time() - t
        ok = err is None and all(r for r in res)
        R.check(f"translate {src} -> {dst}", ok,
                f"{dt * 1000:.0f} ms, '{texts[0]}' -> '{res[0]}'" if ok else str(err))
    for name, fn in (("Google", core._google_batch), ("Google alt host", lambda t, s, d: [core._gtx_alt(x, s, d) for x in t]),
                     ("MyMemory backup", lambda t, s, d: [core._mymemory(x, s, d) for x in t])):
        t = time.time()
        try:
            out = fn(["Hola mundo", "Abrir archivo"], "es", "en")
            R.check(f"provider {name}", len(out) == 2 and all(out),
                    f"{(time.time() - t) * 1000:.0f} ms {out}")
        except Exception as e:
            R.check(f"provider {name}", False, repr(e))
    t = time.time()
    core.translate([scenes.SAMPLES["Spanish"]["heading"]], "es", "en")
    R.check("translation cache", time.time() - t < 0.05,
            f"{(time.time() - t) * 1000:.1f} ms")


def feature_tests(R):
    """Auto-detect, mixed languages, AI engine (mocked), key storage."""
    R.log("== Auto-detect and mixed languages")
    want = {"English": "latin", "Spanish": "latin", "Korean": "ko", "Japanese": "ja",
            "Chinese (Simplified)": "zh-CN", "Chinese (Traditional)": "zh-TW"}
    for lang, code in want.items():
        hits, times = 0, []
        for sc in ("article", "menu", "table"):
            img, _ = scenes.make_scene(sc, lang)
            t = time.time()
            d = core.detect(img)
            times.append(time.time() - t)
            top = d["found"][0] if d["found"] else None
            hits += top == code or (code == "zh-TW" and top == "zh-CN")
        R.check(f"detects {lang}", hits >= 2,
                f"{hits}/3 correct, avg {sum(times) / len(times) * 1000:.0f} ms")
    a = scenes.make_scene("article", "Korean")[0]
    b = scenes.make_scene("menu", "English")[0]
    mixed = Image.new("RGB", (max(a.width, b.width), a.height + b.height), "white")
    mixed.paste(a, (0, 0))
    mixed.paste(b, (0, a.height))
    real_tr = core.translate
    calls = []

    def fake_tr(texts, src, dst):
        calls.append(src)
        return ["[" + dst + "] " + t for t in texts], None
    core.translate = fake_tr
    try:
        items, err = core.process(mixed, core.AUTO, "Japanese")
        langs = sorted({it.lang for it in items if not it.skip})
        R.check("mixed Korean + English screen", langs == ["auto", "ko"] and
                set(calls) == {"ko", "auto"}, f"{langs}, batches {calls}")
        calls.clear()
        items, err = core.process(scenes.make_scene("menu", "Korean")[0], core.AUTO,
                                  "Korean")
        ko = [it for it in items if core._HANGUL.search(it.text)]
        R.check("text already in the target language is left alone",
                ko and not any(it.translation for it in ko), f"{len(ko)} Korean items")

        # AI engine with a fake service
        R.log("== AI translation (simulated service)")
        seen = {}
        real_call = core._ai_call

        def fake_call(texts, src, dst, style, key, model, timeout):
            seen.update(texts=list(texts), style=style, dst=dst, src=src,
                        system=core._AI_SYSTEM.format(
                            target=core.LANG_NAMES[dst], style=core._STYLE_RULES[style]))
            return ["<" + style + "> " + t for t in texts]
        core._ai_call = fake_call
        core._cache.clear()
        img = scenes.make_scene("article", "Spanish")[0]
        for style in core.STYLES:
            items, err = core.process(img, "Spanish", "English", engine="claude",
                                      style=style, key="test-key")
            done = [it for it in items if it.translation]
            R.check(f"AI style {style}", err is None and done and all(
                it.translation.startswith("<" + style + ">") for it in done) and
                    style.capitalize() in seen.get("system", ""),
                    f"{len(done)} segments")
        R.check("AI gets the whole screen as one context",
                len(seen.get("texts", [])) >= 3, f"{len(seen.get('texts', []))} segments")
        sysmsg = seen.get("system", "")
        R.check("AI keeps names, terms and idioms (prompt)",
                all(w in sysmsg for w in ("names", "technical terms", "Idioms",
                                          "sarcasm", "context")))
        core._cache.clear()
        items, err = core.process(mixed, core.AUTO, "English", engine="claude",
                                  style="natural", key="k")
        R.check("AI handles a mixed-language screen in one request",
                err is None and seen.get("src") == "auto", seen.get("src"))

        def bad_key(*a, **k):
            raise urllib.error.HTTPError(core.AI_URL, 401, "unauthorized", {}, None)
        core._ai_call = bad_key
        core._cache.clear()
        items, err = core.process(img, "Spanish", "English", engine="claude",
                                  style="natural", key="bad")
        R.check("AI failure falls back to Google", err is not None and
                err.code == "ai_fallback" and any(it.translation for it in items),
                getattr(err, "code", None))

        def wrong_count(*a, **k):
            raise core.TranslateError("unexpected reply", "failed", name="AI reply")
        core._ai_call = wrong_count
        core._cache.clear()
        items, err = core.process(img, "Spanish", "English", engine="claude", key="k")
        R.check("malformed AI reply handled", any(it.translation for it in items))
        core._ai_call = real_call
    finally:
        core.translate = real_tr
        core._cache.clear()

    st = sys.modules.get("snaptranslate") or sys.modules.get("__main__")
    if st is not None and hasattr(st, "protect"):
        enc = st.protect("sk-ant-test-123")
        R.check("API key stored encrypted", "sk-ant" not in enc and
                st.unprotect(enc) == "sk-ant-test-123", enc.split(":")[0])


def render_tests(R, outdir):
    R.log("== Full pipeline renders (see renders folder)")
    d = os.path.join(outdir, "renders")
    os.makedirs(d, exist_ok=True)
    jobs = [(l, "English") for l in scenes.SAMPLES if l != "English"] + \
           [("English", "Spanish"), ("English", "Chinese (Simplified)"),
            ("English", "Japanese"), ("English", "Korean")]
    n_ok = 0
    for src, dst in jobs:
        for sc in ("article", "menu", "subtitle"):
            img, _ = scenes.make_scene(sc, src)
            items, err = core.process(img, src, dst)
            out, bx = core.render(img, items, (0, 0), core.LANGUAGES[dst][1])
            both = Image.new("RGB", (img.width, img.height * 2 + 6), (255, 0, 255))
            both.paste(img, (0, 0))
            both.paste(out, (0, img.height + 6))
            both.save(os.path.join(d, f"{src[:3]}{'T' if 'Trad' in src else ''}-"
                                      f"{dst[:3]}{'T' if 'Trad' in dst else ''}_{sc}.png"))
            n_ok += err is None and bx is not None
    total = len(jobs) * 3
    R.check("pipeline renders", n_ok >= total - 2, f"{n_ok}/{total} rendered")


# --------------------------------------------------------------------- GUI
def wait(cond, timeout=25.0):
    t = time.time()
    while not cond():
        if time.time() - t > timeout:
            return
        yield 50


def fake_monitor(scene_img, W=1600, H=900):
    canvas = Image.new("RGB", (W, H), (236, 239, 243))
    canvas.paste(scene_img, (200, 150))
    return {"left": 0, "top": 0, "width": W, "height": H}, canvas


def drag(sel, x0, y0, x1, y1):
    cv = sel.cv
    cv.event_generate("<ButtonPress-1>", x=x0, y=y0)
    for k in range(1, 6):
        cv.event_generate("<B1-Motion>", x=x0 + (x1 - x0) * k // 5,
                          y=y0 + (y1 - y0) * k // 5)
    cv.update()
    cv.event_generate("<ButtonRelease-1>", x=x1, y=y1)


def gui_tests(app, R, outdir):
    st = sys.modules[type(app).__module__]
    import i18n
    R.log("== GUI")
    root = app.root
    app.set_ui_lang("en")
    yield 300
    R.check("main window shown", root.state() == "normal")
    R.check("hotkeys registered", app.hotkeys_active and
            not (app.winkeys and app.winkeys.failed), app.v_status.get())
    labels = []
    for i in range(app.menubar.index("end") + 1):
        try:
            labels.append(app.menubar.entrycget(i, "label"))
        except Exception:
            pass
    R.check("menu bar has Donate", any("Donate" in l for l in labels), str(labels))
    k = getattr(app, "k", 1.0)
    R.check("window is compact", root.winfo_width() <= 500 * k and
            root.winfo_height() <= 360 * k,
            f"{root.winfo_width()}x{root.winfo_height()} at x{k:.2f}")
    app.v_src.set("Spanish")
    app.v_dst.set("English")
    app._langs_changed()

    scene, _ = scenes.make_scene("article", "Spanish")
    app.grab_monitor = lambda: fake_monitor(scene)

    def capture_cycle(scene_img, check=True):
        app.grab_monitor = lambda: fake_monitor(scene_img)
        app.capture()
        yield from wait(lambda: app.selector is not None, 5)
        sel = app.selector
        if sel is None:
            R.check("selector opened", False)
            return
        sel.win.update()
        drag(sel, 190, 140, 200 + scene_img.width + 10, 150 + scene_img.height + 10)
        yield from wait(lambda: not app.busy and app.overlays, 30)

    # 1. overlay flow
    yield from capture_cycle(scene)
    ok = bool(app.overlays) and isinstance(app.overlays[0], st.Overlay)
    R.check("capture -> overlay shown", ok, app.v_status.get())
    if ok:
        ov = app.overlays[0]
        ov.win.update()
        R.check("overlay positioned over the area",
                abs(ov.win.winfo_rootx() - 176) < 40 and abs(ov.win.winfo_rooty() - 126) < 40,
                f"at {ov.win.winfo_rootx()},{ov.win.winfo_rooty()}")
        R.check("toolbar shown", ov.bar is not None and ov.bar.winfo_ismapped())
        ov.job.rendered.save(os.path.join(outdir, "gui_overlay.png"))
        ov.toggle_original()
        R.check("toggle original", ov.showing_original and
                ov.btn_orig.cget("text") == "Translation")
        ov.toggle_original()
        ov.peek(True)
        ov.peek(False)
        ov.copy()
        yield 100
        try:
            clip = root.clipboard_get()
        except Exception:
            clip = ""
        R.check("copy translation", "appointment" in clip.lower() or len(clip) > 40,
                clip[:60].replace("\n", " "))
        before = app.s["scale"]
        ov.resize(1)
        yield 200
        R.check("A+ enlarges text", app.s["scale"] > before and len(app.overlays) == 1,
                f"{before} -> {app.s['scale']}")
        app.overlays[0].resize(-1)
        yield 200
        R.check("A- restores", app.s["scale"] == before)
        # magnifier
        ov = app.overlays[0]
        ov.toggle_magnifier()
        yield 150
        mag = ov.mag
        R.check("magnifier opens", mag is not None and mag.big is not None,
                f"zoom {mag.z if mag else '-'}")
        if mag:
            z0 = mag.z
            for x in range(40, 400, 60):
                ov.cv.event_generate("<Motion>", x=x, y=60)
                yield 20
            yield 60
            R.check("magnifier follows the mouse", mag.photo is not None and
                    mag.win.winfo_ismapped())
            mag.zoom_step(1)
            R.check("magnifier zooms in", mag.z > z0, f"{z0} -> {mag.z}")
            ok_sharp = mag.big.width >= ov.box[2] - ov.box[0]
            mag.big.crop((0, 0, min(mag.big.width, 1400), min(mag.big.height, 500))
                         ).save(os.path.join(outdir, "gui_magnifier.png"))
            R.check("magnified text rendered at full resolution", ok_sharp,
                    f"{mag.big.size}")
            mag.zoom_step(-1)
            ov.toggle_original()
            R.check("magnifier shows original too", mag.big is not None)
            ov.toggle_original()
            ov.toggle_magnifier()
            R.check("magnifier closes and frees memory", ov.mag is None and
                    mag.big is None)
        app.v_bold.set(True)
        app._style_changed()
        yield 200
        R.check("bold text option re-renders", len(app.overlays) == 1)
        app.overlays[0].job.rendered.save(os.path.join(outdir, "gui_bold.png"))
        app.v_bold.set(False)
        app._style_changed()
        app.v_style.set("contrast")
        app._style_changed()
        yield 200
        R.check("style change re-renders open overlay", len(app.overlays) == 1)
        app.overlays[0].job.rendered.save(os.path.join(outdir, "gui_contrast.png"))
        app.v_style.set("match")
        app._style_changed()
        app.escape()
        yield 100
        R.check("Esc closes overlay", not app.overlays)

    # 2. card mode
    app.v_display.set("card")
    app._display_changed()
    yield from capture_cycle(scenes.make_scene("menu", "Spanish")[0])
    ok = bool(app.overlays) and isinstance(app.overlays[0], st.Card)
    R.check("card mode shows text card", ok)
    if ok:
        c = app.overlays[0]
        txt = c.text.get("1.0", "end").strip()
        R.check("card has translation", len(txt) > 10 and "Abrir" not in txt, txt[:50])
        c.toggle()
        R.check("card shows original", "Abrir" in c.text.get("1.0", "end"))
        c.toggle()
        sz = c.size
        c.zoom(1)
        R.check("card text zoom", c.size > sz, f"{sz} -> {c.size}")
        c.copy()
        c.close()
    app.v_display.set("overlay")
    app._display_changed()

    # 2a. appearance: window styles, light/dark, palettes
    R.log("== Appearance")
    import theme
    base = len(root.winfo_children())
    for style in theme.WINDOW_STYLES:
        for mode in ("light", "dark"):
            app.v_wstyle.set(style)
            app.v_mode.set(mode)
            app.v_pal.set("purple" if mode == "dark" else "blue")
            app._appearance_changed()
            yield 60
            R.check(f"window style {style} ({mode})", app.T["dark"] == (mode == "dark")
                    and root.winfo_width() > 200 and app.btn.winfo_ismapped(),
                    f"{root.winfo_width()}x{root.winfo_height()}")
    app.v_pal.set("system")
    app.v_mode.set("system")
    app._appearance_changed()
    R.check("match Windows colors", app.T["accent"].startswith("#"),
            f"accent {app.T['accent']}, dark={app.T['dark']}")
    R.check("menu tabs open their menus", len(app._tabs) == 5 and
            all(callable(t[1]) or isinstance(t[1], st.tk.Menu) for t in app._tabs))
    R.check("restyling leaks no windows", len(root.winfo_children()) <= base,
            f"{base} -> {len(root.winfo_children())}")
    app.v_wstyle.set("aurora")
    app.v_pal.set("blue")
    app._appearance_changed()

    # 2b. display views
    R.log("== Display views")
    vscene = scenes.make_scene("menu", "Spanish")[0]
    yield from capture_cycle(vscene)
    if app.overlays:
        ov = app.overlays[0]
        region = (ov.win.winfo_rootx(), ov.win.winfo_rooty(),
                  ov.win.winfo_rootx() + ov.win.winfo_width(),
                  ov.win.winfo_rooty() + ov.win.winfo_height())
        R.check("View menu on toolbar", hasattr(ov, "btn_view"))
        for view in ("side", "stacked", "original", "card", "overlay"):
            app.after_idle_view(view)
            yield 250
            o = app.overlays[0] if app.overlays else None
            if view == "card":
                R.check("view: text card", isinstance(o, st.Card))
                continue
            ok = isinstance(o, st.Overlay) and o.view == view
            if ok and view in ("side", "stacked"):
                o.win.update()
                x0, y0 = o.win.winfo_rootx(), o.win.winfo_rooty()
                x1, y1 = x0 + o.win.winfo_width(), y0 + o.win.winfo_height()
                apart = x0 >= region[2] or x1 <= region[0] or y0 >= region[3] or \
                    y1 <= region[1]
                ok = apart
                o.job.rendered.crop(o.box).save(os.path.join(outdir, f"gui_view_{view}.png"))
            if ok and view == "original":
                ok = o.showing_original
            R.check(f"view: {view}", ok, f"{getattr(o, 'view', None)}")
        R.check("view choice remembered", app.s["display"] == "overlay")
        app.close_results()

    # 2c. auto-detect + style dropdown + AI engine (simulated)
    R.log("== Auto-detect, styles, AI engine")
    R.check("From list offers Auto-detect",
            app.cb_src.cget("values")[0] == i18n.lang_name(core.AUTO))
    R.check("Style dropdown has 5 styles", len(app.cb_tstyle.cget("values")) == 5)
    app.v_src.set(core.AUTO)
    app.v_dst.set("English")
    app._langs_changed()
    yield from capture_cycle(scenes.make_scene("article", "Japanese")[0])
    R.check("GUI Auto-detect (Japanese) -> English", bool(app.overlays),
            app.v_status.get())
    app.close_results()
    app.swap()
    R.check("swap is refused with Auto-detect", app.v_src.get() == core.AUTO)
    orig_ask = st.messagebox.askyesno
    st.messagebox.askyesno = lambda *a, **k: False
    app.cb_tstyle.current(core.STYLES.index("professional"))
    app._tstyle_changed()
    R.check("style needs AI: declining keeps Natural", app.s["tstyle"] == "natural")
    st.messagebox.askyesno = orig_ask
    dlg = st.AISettings(app)
    yield 100
    dlg.v_key.set("sk-ant-test")
    dlg.v_use.set(True)
    dlg.save()
    R.check("AI settings saved (encrypted)", app.s["engine"] == "claude" and
            "sk-ant" not in app.s["ai_key"] and app.ai_key() == "sk-ant-test")
    R.check("engine shown in the window", app.lbl_engine.cget("text") == "Claude AI")
    real_call = core._ai_call
    core._ai_call = lambda texts, *a, **k: ["AI: " + t for t in texts]
    core._cache.clear()
    app.cb_tstyle.current(core.STYLES.index("conversational"))
    app._tstyle_changed()
    R.check("style chosen with AI on", app.s["tstyle"] == "conversational")
    app.v_src.set("Spanish")
    app._langs_changed()
    yield from capture_cycle(scenes.make_scene("menu", "Spanish")[0])
    tr = [it.translation for it in app.last_job.items if it.translation] \
        if app.last_job else []
    R.check("capture uses AI engine", tr and all(t.startswith("AI: ") for t in tr),
            str(tr[:2]))
    app.close_results()
    core._ai_call = real_call
    core._cache.clear()
    app.s["engine"], app.s["ai_key"], app.s["tstyle"] = "google", "", "natural"
    app.v_engine.set("google")
    app._engine_text()
    app._sync_combos()
    app.v_src.set("Spanish")
    app._langs_changed()

    # 3. every language through the GUI
    for lang in scenes.SAMPLES:
        if lang == "English":
            continue
        app.v_src.set(lang)
        app.v_dst.set("English")
        app._langs_changed()
        yield from capture_cycle(scenes.make_scene("table", lang)[0])
        R.check(f"GUI {lang} -> English", bool(app.overlays), app.v_status.get())
        app.close_results()
    app.v_src.set("English")
    app.v_dst.set("Japanese")
    app._langs_changed()
    yield from capture_cycle(scenes.make_scene("subtitle", "English")[0])
    R.check("GUI English -> Japanese (subtitle)", bool(app.overlays), app.v_status.get())
    if app.overlays:
        app.overlays[0].job.rendered.save(os.path.join(outdir, "gui_subtitle_ja.png"))
    app.close_results()

    # 4. history / copy last / repeat
    R.check("history recorded", len(app.history) >= 6, f"{len(app.history)} entries")
    hw = st.HistoryWindow(app)
    yield 100
    R.check("history window lists entries", hw.lb.size() == len(app.history))
    hw.win.destroy()
    app.copy_last()
    try:
        clip = root.clipboard_get()
    except Exception:
        clip = ""
    R.check("copy last translation", len(clip) > 0)
    app.repeat()
    yield from wait(lambda: not app.busy, 30)
    R.check("repeat last area completes", not app.busy, app.v_status.get())
    app.close_results()

    # 5. cancel paths
    app.capture()
    yield from wait(lambda: app.selector is not None, 5)
    app.escape()
    yield 100
    R.check("Esc cancels selection", app.selector is None and not app.busy and
            root.state() == "normal")
    app.capture()
    yield from wait(lambda: app.selector is not None, 5)
    if app.selector:
        app.selector.win.update()
        drag(app.selector, 300, 300, 302, 302)
    yield 100
    R.check("tiny click cancels", not app.busy and not app.overlays)

    # 6. error paths
    app.v_src.set("Spanish")
    app.v_dst.set("English")
    app._langs_changed()
    blank = Image.new("RGB", (400, 200), (255, 255, 255))
    yield from capture_cycle(blank)
    yield from wait(lambda: not app.busy, 10)
    R.check("blank area -> friendly 'no text' message", not app.overlays and
            "No text" in app.v_status.get(), app.v_status.get())
    real, real_one = core._http_json, core._one

    def offline(*a, **k):
        raise urllib.error.URLError(OSError("offline"))
    core._http_json = offline
    if os.environ.get("SNAP_FAKE_NET"):
        core._one = lambda *a: (_ for _ in ()).throw(core._friendly(
            urllib.error.URLError(OSError("offline"))))
    core._cache.clear()
    yield from capture_cycle(scenes.make_scene("buttons", "Spanish")[0])
    yield from wait(lambda: not app.busy, 20)
    R.check("offline -> clear error, no crash", not app.overlays and
            "internet" in app.v_status.get().lower(), app.v_status.get())
    core._http_json, core._one = real, real_one
    app.v_src.set("English")
    app.v_dst.set("English")
    app._langs_changed()
    app.capture()
    R.check("same From/To blocked", not app.busy and app.selector is None)
    app.v_dst.set("Spanish")
    app._langs_changed()

    # 7. settings
    app.v_hotkey.set("F9")
    app._hotkey_changed()
    R.check("hotkey change re-registers", app.hotkeys_active and
            "F9" in app.btn.cget("text") and not (app.winkeys and app.winkeys.failed),
            app.v_status.get())
    app.v_hot_on.set(False)
    app._hotkey_changed()
    R.check("hotkeys can be turned off", not app.hotkeys_active)
    app.v_hot_on.set(True)
    app.v_hotkey.set("Ctrl + Alt + T")
    app._hotkey_changed()
    app.v_top.set(True)
    app._topmost_changed()
    R.check("always on top", bool(root.attributes("-topmost")))
    app.v_top.set(False)
    app._topmost_changed()

    # 8. interface languages
    R.log("== Interface languages")
    R.check("all interface strings translated", not i18n.check(), str(i18n.check()))
    base_children = len(root.winfo_children())
    for code, native in i18n.UI_LANGS:
        app.set_ui_lang(code)
        yield 80
        labels = []
        for i in range(app.menubar.index("end") + 1):
            try:
                labels.append(app.menubar.entrycget(i, "label"))
            except Exception:
                pass
        want = [_t for _t in (i18n._("menu.file"), i18n._("menu.settings"),
                              i18n._("menu.help"), i18n._("menu.language"))]
        order_ok = labels[:4] == want and labels[4] == i18n._("menu.donate")
        R.check(f"interface in {native}", order_ok and
                app.btn.cget("text").startswith(i18n._("body.translate")) and
                app.cb_src.get() == i18n.lang_name(app.v_src.get()),
                " | ".join(labels) + " | " + app.v_status.get()[:40])
    R.check("language switching leaks no windows",
            len(root.winfo_children()) <= base_children, f"{base_children} -> "
            f"{len(root.winfo_children())}")
    app.set_ui_lang("en")

    # 9. memory soak
    R.log("== Memory soak")
    app.v_src.set("Spanish")
    app.v_dst.set("English")
    app._langs_changed()
    soak = [scenes.make_scene(s, "Spanish")[0] for s in scenes.SCENES]
    base_children = len(root.winfo_children())
    marks = []
    N = 80
    for i in range(N):
        yield from capture_cycle(soak[i % len(soak)])
        if i % 10 == 5 and app.overlays and isinstance(app.overlays[0], st.Overlay):
            app.overlays[0].toggle_magnifier()          # include the magnifier
            yield 60
        app.close_results()
        yield 30
        if i % 10 == 9:
            R.log(f"   soak cycle {i + 1}: {rss_mb():.0f} MB, status: {app.v_status.get()}")
        if i in (9, 29, 49, N - 1):
            gc.collect()
            yield 200
            marks.append((i + 1, rss_mb()))
    R.log("   working set: " + ", ".join(f"{n} cycles {m:.0f} MB" for n, m in marks))
    growth = marks[-1][1] - marks[0][1]
    late = marks[-1][1] - marks[-2][1]
    R.check("no memory growth over repeated use", growth < 12 and late < 3,
            f"+{growth:.1f} MB from cycle 10 to {N}, +{late:.1f} MB over the last 30")
    R.check("no leaked windows", len(root.winfo_children()) <= base_children + 1,
            f"{base_children} -> {len(root.winfo_children())}")
    R.check("peak working set reasonable", max(m for _, m in marks) < 250,
            f"{max(m for _, m in marks):.0f} MB")


def _fake_network():
    """Development only: offline stand-in for Google (SNAP_FAKE_NET=1)."""
    m = {}
    for src in scenes.SAMPLES:
        S, E = scenes.SAMPLES[src], scenes.SAMPLES["English" if src != "English" else "Spanish"]
        m[S["heading"]] = E["heading"]
        for a, b in zip(S["para"], E["para"]):
            m[a] = b
        for (a, _), (b, _) in zip(S["menu"], E["menu"]):
            m[a] = b
        for ra, rb in zip(S["table"], E["table"]):
            for a, b in zip(ra, rb):
                m[a] = b
        for a, b in zip(S["subtitle"] + S["buttons"], E["subtitle"] + E["buttons"]):
            m[a] = b
    keys = list(m)

    def one(text, src, dst):
        out = []
        for line in text.split("\n"):
            best = max(keys, key=lambda k: difflib.SequenceMatcher(
                None, flat(k), flat(line)).ratio())
            out.append(m[best])
        time.sleep(0.15)
        return "\n".join(out)
    core._one = one


def run(App, outdir):
    if os.environ.get("SNAP_FAKE_NET"):
        _fake_network()
    outdir = os.path.abspath(outdir)
    os.makedirs(outdir, exist_ok=True)
    try:
        os.remove(os.path.join(outdir, "report.txt"))
    except OSError:
        pass
    R = Report(outdir)

    def watchdog():                       # never hang forever
        time.sleep(900)
        R.log("[FAIL] watchdog: self-test did not finish in 15 minutes")
        R.log("".join(traceback.format_stack(sys._current_frames()[main_id])))
        os._exit(3)
    import threading
    main_id = threading.get_ident()
    threading.Thread(target=watchdog, daemon=True).start()
    R.log(f"SnapTranslate self-test  {time.strftime('%Y-%m-%d %H:%M')}  "
          f"python {sys.version.split()[0]}")
    R.log(f"memory at start: {rss_mb():.0f} MB")
    for fn in (engine_tests, ocr_tests, translate_tests, feature_tests):
        try:
            fn(R)
        except Exception:
            R.check(fn.__name__, False, traceback.format_exc())
    try:
        render_tests(R, outdir)
    except Exception:
        R.check("render_tests", False, traceback.format_exc())
    try:
        app = App(test_mode=True)
    except Exception:
        R.check("app start", False, traceback.format_exc())
        R.write()
        return 1
    gen = gui_tests(app, R, outdir)

    def step():
        try:
            app.root.after(next(gen), step)
        except StopIteration:
            app.quit()
        except Exception:
            R.check("GUI test crashed", False, traceback.format_exc())
            app.quit()
    app.root.after(400, step)
    app.root.mainloop()
    R.write()
    return 0 if R.fails == 0 else 1
