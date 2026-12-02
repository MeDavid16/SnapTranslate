"""Synthetic test screens used by the self-test (and QA in development)."""

import random

from PIL import Image, ImageDraw, ImageFilter

import core

SAMPLES = {
    "English": dict(
        heading="Clinic visit instructions",
        para=["Please arrive fifteen minutes before your appointment so we can "
              "update your records and insurance information.",
              "Bring a list of every medication you take, including vitamins "
              "and supplements, and any recent test results."],
        menu=[("Open file", "Ctrl+O"), ("Save as", "Ctrl+S"), ("Print", "Ctrl+P"),
              ("Settings", ""), ("Sign out", "")],
        table=[("Name", "Dose", "Time"), ("Aspirin", "81 mg", "Morning"),
               ("Metformin", "500 mg", "Evening")],
        subtitle=["I never thought we'd make it this far.", "Neither did I."],
        buttons=["Cancel", "Continue", "Help"]),
    "Spanish": dict(
        heading="Instrucciones para su visita",
        para=["Por favor llegue quince minutos antes de su cita para que podamos "
              "actualizar su expediente y la información de su seguro.",
              "Traiga una lista de todos los medicamentos que toma, incluidas "
              "las vitaminas, y los resultados de sus análisis recientes."],
        menu=[("Abrir archivo", "Ctrl+O"), ("Guardar como", "Ctrl+S"),
              ("Imprimir", "Ctrl+P"), ("Configuración", ""), ("Cerrar sesión", "")],
        table=[("Nombre", "Dosis", "Hora"), ("Aspirina", "81 mg", "Mañana"),
               ("Metformina", "500 mg", "Noche")],
        subtitle=["Nunca pensé que llegaríamos tan lejos.", "Yo tampoco."],
        buttons=["Cancelar", "Continuar", "Ayuda"]),
    "Chinese (Simplified)": dict(
        heading="就诊须知",
        para=["请在预约时间前十五分钟到达，以便我们更新您的病历和保险信息。",
              "请携带您正在服用的所有药物清单，包括维生素和保健品，以及最近的检查结果。"],
        menu=[("打开文件", "Ctrl+O"), ("另存为", "Ctrl+S"), ("打印", "Ctrl+P"),
              ("设置", ""), ("退出登录", "")],
        table=[("名称", "剂量", "时间"), ("阿司匹林", "81 mg", "早上"),
               ("二甲双胍", "500 mg", "晚上")],
        subtitle=["我从没想过我们能走到这一步。", "我也没想到。"],
        buttons=["取消", "继续", "帮助"]),
    "Chinese (Traditional)": dict(
        heading="就診須知",
        para=["請在預約時間前十五分鐘到達，以便我們更新您的病歷和保險資料。",
              "請攜帶您正在服用的所有藥物清單，包括維生素和保健品，以及最近的檢查結果。"],
        menu=[("開啟檔案", "Ctrl+O"), ("另存新檔", "Ctrl+S"), ("列印", "Ctrl+P"),
              ("設定", ""), ("登出", "")],
        table=[("名稱", "劑量", "時間"), ("阿斯匹靈", "81 mg", "早上"),
               ("二甲雙胍", "500 mg", "晚上")],
        subtitle=["我從沒想過我們能走到這一步。", "我也沒想到。"],
        buttons=["取消", "繼續", "說明"]),
    "Japanese": dict(
        heading="ご来院の際のご案内",
        para=["カルテと保険情報を更新するため、予約時間の十五分前までにお越しください。",
              "ビタミンやサプリメントを含め、服用中のすべてのお薬のリストと最近の検査結果をお持ちください。"],
        menu=[("ファイルを開く", "Ctrl+O"), ("名前を付けて保存", "Ctrl+S"),
              ("印刷", "Ctrl+P"), ("設定", ""), ("ログアウト", "")],
        table=[("名前", "用量", "時間"), ("アスピリン", "81 mg", "朝"),
               ("メトホルミン", "500 mg", "夜")],
        subtitle=["ここまで来られるとは思わなかった。", "私もよ。"],
        buttons=["キャンセル", "続ける", "ヘルプ"]),
    "Korean": dict(
        heading="진료 방문 안내",
        para=["진료 기록과 보험 정보를 갱신할 수 있도록 예약 시간 15분 전까지 도착해 주세요.",
              "비타민과 영양제를 포함하여 복용 중인 모든 약의 목록과 최근 검사 결과를 가져오세요."],
        menu=[("파일 열기", "Ctrl+O"), ("다른 이름으로 저장", "Ctrl+S"),
              ("인쇄", "Ctrl+P"), ("설정", ""), ("로그아웃", "")],
        table=[("이름", "용량", "시간"), ("아스피린", "81 mg", "아침"),
               ("메트포르민", "500 mg", "저녁")],
        subtitle=["우리가 여기까지 올 줄은 몰랐어.", "나도 그래."],
        buttons=["취소", "계속", "도움말"]),
}


def _script(lang):
    g = core.LANGUAGES[lang][1]
    return g if g in ("zh-CN", "zh-TW", "ja", "ko") else "latin"


def _wrap_draw(d, text, font, x, y, width, fill, cjk, pitch):
    for i, line in enumerate(core.wrap(text, font.getlength, width, cjk)):
        d.text((x, y + i * pitch), line, font=font, fill=fill)
    return y + (i + 1) * pitch


def make_scene(name, lang, seed=1):
    """Return (RGB image, list of source strings that appear in it)."""
    s = SAMPLES[lang]
    sc = _script(lang)
    cjk = sc in ("zh-CN", "zh-TW", "ja")
    F = lambda px: core.font_for(sc, px)
    truth = []
    if name == "article":
        img = Image.new("RGB", (640, 330), (255, 255, 255))
        d = ImageDraw.Draw(img)
        d.text((24, 18), s["heading"], font=F(28), fill=(20, 40, 90))
        truth.append(s["heading"])
        y = 70
        for p in s["para"]:
            y = _wrap_draw(d, p, F(17), 24, y, 560, (40, 40, 40), cjk, 26) + 16
            truth.append(p)
    elif name == "menu":
        img = Image.new("RGB", (360, 230), (37, 37, 38))
        d = ImageDraw.Draw(img)
        for i, (a, b) in enumerate(s["menu"]):
            y = 16 + i * 40
            if i == 1:
                d.rectangle((6, y - 6, 354, y + 28), fill=(9, 71, 113))
            d.text((20, y), a, font=F(16), fill=(230, 230, 230))
            truth.append(a)
            if b:
                d.text((270, y), b, font=F(14), fill=(150, 150, 150))
                truth.append(b)
    elif name == "table":
        img = Image.new("RGB", (520, 160), (250, 250, 252))
        d = ImageDraw.Draw(img)
        for r, row in enumerate(s["table"]):
            y = 16 + r * 46
            if r == 0:
                d.rectangle((0, 0, 520, 50), fill=(225, 232, 245))
            for c, cell in enumerate(row):
                d.text((20 + c * 170, y), cell, font=F(18), fill=(30, 30, 30))
                truth.append(cell)
            d.line((0, y + 34, 520, y + 34), fill=(210, 210, 215))
    elif name == "subtitle":
        rnd = random.Random(seed)
        img = Image.new("RGB", (720, 200))
        px = img.load()
        for yy in range(200):
            for xx in range(720):
                px[xx, yy] = (40 + xx // 8 + rnd.randint(0, 40),
                              70 + yy // 3 + rnd.randint(0, 40),
                              90 + rnd.randint(0, 60))
        img = img.filter(ImageFilter.GaussianBlur(2))
        d = ImageDraw.Draw(img)
        for i, line in enumerate(s["subtitle"]):
            f = F(28)
            w = f.getlength(line)
            d.text(((720 - w) / 2, 70 + i * 44), line, font=f, fill=(255, 255, 255),
                   stroke_width=2, stroke_fill=(0, 0, 0))
            truth.append(line)
    elif name == "buttons":
        img = Image.new("RGB", (420, 70), (240, 240, 240))
        d = ImageDraw.Draw(img)
        for i, b in enumerate(s["buttons"]):
            x = 16 + i * 135
            d.rounded_rectangle((x, 16, x + 120, 52), radius=6, fill=(255, 255, 255),
                                outline=(170, 170, 170))
            f = F(13)
            d.text((x + 60 - f.getlength(b) / 2, 26), b, font=f, fill=(20, 20, 20))
            truth.append(b)
    else:
        raise ValueError(name)
    return img, truth


SCENES = ["article", "menu", "table", "subtitle", "buttons"]
