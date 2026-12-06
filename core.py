"""SnapTranslate engine: read text from a screen image, translate it, and
render the translation back over the original. No GUI code in this module, so
every step can be tested headlessly."""

import json
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont, ImageOps

IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"

# name -> (tesseract code, Google code)
LANGUAGES = OrderedDict([
    ("English", ("eng", "en")),
    ("Chinese (Simplified)", ("chi_sim", "zh-CN")),
    ("Chinese (Traditional)", ("chi_tra", "zh-TW")),
    ("Spanish", ("spa", "es")),
    ("Korean", ("kor", "ko")),
    ("Japanese", ("jpn", "ja")),
])
NO_SPACE = {"chi_sim", "chi_tra", "jpn", "zh-CN", "zh-TW", "ja"}
AUTO = "Auto"                      # source "language": detect it from the screen
SOURCES = [AUTO] + list(LANGUAGES)
CJK_TESS = ("chi_sim", "chi_tra", "jpn", "kor")
_HANGUL = re.compile(r"[\uac00-\ud7af\u1100-\u11ff\u3130-\u318f]")
_KANA = re.compile(r"[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f]")
_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")
_LATIN = re.compile(r"[A-Za-z\u00c0-\u024f]")
# characters that exist only in one of the two Chinese scripts (common ones)
_SIMP_ONLY = frozenset("这个们说会对来时为国学过还与发后点种问关开经机长实无见样现体电话动车门东书页设选择储档载读录网际业产从让进运应该认识边间头买卖钱银闻听写请谢视节线级结给统继续络红绿蓝黄鸡鱼鸟马汤饭饮馆华万岁历务处备复观规计记论证试语误调质费资赛赢输转软轻办区医药乐欢离难题颜风飞爱热灯礼云气号张将尔当帮广庆归极标树桥检楼汉没济测满灭烧状独猫环画疗盖确称积穷笔简类罗职联脑虽杂须顾预领饰骑验压员图单双响执队阳阴协卫厂厅仅仓亲众优伤价传侧侦俩债倾儿兑党兰兴养兽内冈册军农冲决况冻净凉减几凤击创则刚别剧劳势勋匀卢厉厌县参变叙叶叹吗启吴呜呗咏哑哗唤啧啬嗳团园围圆圣场坏块坚坛坝坟坠垒垦垫埘堑墙壮声壳够夸夹夺奋奖妆妇妈娱娄娅婴婶孙孪宁宝宠审宪宫宽宾寝寻导寿尘尝尧层属岂岗岛岭岳峡币师帐带帧干并庄床库庙废异弃弥弯弹强彦彻径忆忏态怀怜总恋恒恳恶恼悦悬悯惊惧惨惩惫惭惯愿戏战户扑扩扫扬扰抚抛抟抢护报担拟拢拣拥拦拧拨挂挚挛挟挡挤挥损捡换捣据掳掴掷掸掺揽搀搁搂搅携摄摆摇摊撑撵撷擞攒敌敛数斋斓斗断旧旷昙昼显晋晒晓晕暂术杀权条杨杰构枪枫柜栈栋栏栾桦桨桩梦棂椁椟椭榄榇槛横樯欧歼殁殇残殒殓殚殴毁毕毙毡氢汇沟沣沤沥沦沧沪泞泪泷泸泺泻泼泽洁洒洼浃浅浆浇浊浏浑浓涂涛涝涟涡涣涤润涧涨涩渊渍渎渐渔渗温湾湿溃溅滚滞滤滥滨滩潇潋潜澜灵灾灿炀炉炖炜炝炼烁烂烃烛烟烦烨烩烫焕爷牍牵牺犊犷犹狈狞狭狮狰狱猎猕猡猪献獭玛玺珐琐琼瑶璎瓒瓯畅畴疖疟疠疡疮疯痒痨痪痫瘪瘫瘾癞癣皑皱盏监盘眍睁瞒矫矶矾矿码砖砗砚础硕碍祷祸秃秆秽税稳窃窍窑窜窝窥竖竞笃笋笺笼筑筛筝筹签箦箩篑篓篮篱粜粤粪粮紧絷纠纣纤约纪纫纬纯纱纲纳纵纷纸纹纺纽练组细织终绊绍绎绑绒绕绘绝绞绢绣绩绪绮绰绳维绵绷绸综绽缀缄缅缆缉缎缓缔缕编缘缚缝缠缤缩缴罚罢羁翘耸聂聋聪肃肠肤肾肿胀胁胆胜胧胶脉脍脏脐脓脚脱脸腊腻腾舆舰舱艰艳艺芜芦芸苇苋苍苏苹茎茏茔荆荐荚荞荡荣荤荧莱莲获莹萝营萧萨葱蒋蓟蓦蔷蔹蕴虏虑虚虫虾蚀蚁蚂蚕蛮蜗蜡蝇衅衔补衬袄袜装裤览觉誉订讥讨训议讯讲讳讶许访评诈诉词译诗诚诞询详诱诸诺课谁谅谈谊谋谍谎谐谓谚谜谣谦谨谱谴豮贝贞负贡财责贤败账货贩贪贫贬购贯贱贴贵贷贸贺贼赋赌赎赏赐赔赖赚赞赠赵赶趋跃践踊踪踯蹑蹒蹿躏轧轨轩轮轰轴较辅辆辈辉辐辑辖辩辽达迁迈远违连迟迩适逊递逻遗邓邮邻郁郑酝酱酿释里鉴钉针钓钙钝钞钟钢钥钦钩钮钳钻铁铃铅铜铭铸铺链销锁锅锈锋锐错锡锦键锯锻镇镜闪闭闯闲闷闸闹阀阁阅阐阔阵阶陆陈陕陨险随隐隶雏雳雾霁靓静韦韧韩韵顶项顺顽顿颁颂颇颈频颖颗额颠颤飘饥饱饲饶饺饼馈首驱驳驴驶驹驻驼驾驿骂骄骆骇骗骚骤髅鬓魇鲁鲜鳞鸣鸭鸽鹅鹏鹰麦齐齿龄龙龟")
_TRAD_ONLY = frozenset("這個們說會對來時為國學過還與發後點種問關開經機長實無見樣現體電話動車門東書頁設選擇儲檔載讀錄網際業產從讓進運應該認識邊間頭買賣錢銀聞聽寫請謝視節線級結給統繼續絡紅綠藍黃雞魚鳥馬湯飯飲館華萬歲歷務處備復觀規計記論證試語誤調質費資賽贏輸轉軟輕辦區醫藥樂歡離難題顏風飛愛熱燈禮雲氣號張將爾當幫廣慶歸極標樹橋檢樓漢沒濟測滿滅燒狀獨貓環畫療蓋確稱積窮筆簡類羅職聯腦雖雜須顧預領飾騎驗壓員圖單雙響執隊陽陰協衛廠廳僅倉親眾優傷價傳側偵倆債傾兒兌黨蘭興養獸岡冊軍農衝決況凍淨涼減幾鳳擊創則剛別劇勞勢勛勻盧厲厭縣參變敘葉嘆嗎啟吳嗚唄詠啞嘩喚嘖嗇噯團園圍圓聖場壞塊堅壇壩墳墜壘墾墊塹牆壯聲殼夠誇夾奪奮獎妝婦媽娛婁婭嬰嬸孫孿寧寶寵審憲宮寬賓寢尋導壽塵嘗堯層屬豈崗島嶺嶽峽幣師帳帶幀幹並莊廟廢異棄彌彎彈強彥徹徑憶懺態懷憐總戀恆懇惡惱悅懸憫驚懼慘懲憊慚慣願戲戰戶撲擴掃揚擾撫拋摶搶護報擔擬攏揀擁攔擰撥掛摯攣挾擋擠揮損撿換搗據擄摑擲撣摻攬攙擱摟攪攜攝擺搖攤撐攆擷擻攢敵斂數齋斕鬥斷舊曠曇晝顯晉曬曉暈暫術殺權條楊傑構槍楓櫃棧棟欄欒樺槳樁夢欞槨櫝橢欖櫬檻橫檣歐殲歿殤殘殞殮殫毆毀畢斃氈氫匯溝灃漚瀝淪滄滬濘淚瀧瀘濼瀉潑澤潔灑窪浹淺漿澆濁瀏渾濃塗濤澇漣渦渙滌潤澗漲澀淵漬瀆漸漁滲溫灣濕潰濺滾滯濾濫濱灘瀟瀲潛瀾靈災燦煬爐燉煒熗煉爍爛烴燭煙煩燁燴燙煥爺牘牽犧犢獷猶狽獰狹獅猙獄獵獼玀豬獻獺瑪璽琺瑣瓊瑤瓔瓚甌暢疇癤瘧癘瘍瘡瘋癢癆瘓癇癟癱癮癩癬皚皺盞監盤瞘睜瞞矯磯礬礦碼磚硨硯礎碩礙禱禍禿稈穢稅穩竊竅窯竄窩窺豎競篤筍箋籠築篩箏籌簽簀籮簣簍籃籬糶粵糞糧緊縶糾紂纖約紀紉緯純紗綱納縱紛紙紋紡紐練組細織終絆紹繹綁絨繞繪絕絞絹繡績緒綺綽繩維綿繃綢綜綻綴緘緬纜緝緞緩締縷編緣縛縫纏繽縮繳罰罷羈翹聳聶聾聰肅腸膚腎腫脹脅膽勝朧膠脈膾髒臍膿腳脫臉臘膩騰輿艦艙艱艷藝蕪蘆蕓葦莧蒼蘇蘋莖蘢塋荊薦莢蕎蕩榮葷熒萊蓮獲瑩蘿營蕭薩蔥蔣薊驀薔蘞蘊虜慮虛蟲蝦蝕蟻螞蠶蠻蝸蠟蠅釁銜補襯襖襪裝褲覽覺譽訂譏討訓議訊講諱訝許訪評詐訴詞譯詩誠誕詢詳誘諸諾課誰諒談誼謀諜謊諧謂諺謎謠謙謹譜譴貝貞負貢財責賢敗賬貨販貪貧貶購貫賤貼貴貸貿賀賊賦賭贖賞賜賠賴賺贊贈趙趕趨躍踐踴蹤躑躡蹣躥躪軋軌軒輪轟軸較輔輛輩輝輻輯轄辯遼達遷邁遠違連遲邇適遜遞邏遺鄧郵鄰鬱鄭醞醬釀釋裡鑒釘針釣鈣鈍鈔鐘鋼鑰欽鉤鈕鉗鑽鐵鈴鉛銅銘鑄鋪鏈銷鎖鍋鏽鋒銳錯錫錦鍵鋸鍛鎮鏡閃閉闖閒悶閘鬧閥閣閱闡闊陣階陸陳陝隕險隨隱隸雛靂霧霽靚靜韋韌韓韻頂項順頑頓頒頌頗頸頻穎顆額顛顫飄饑飽飼饒餃餅饋驅駁驢駛駒駐駝駕驛罵驕駱駭騙騷驟髏鬢魘魯鮮鱗鳴鴨鴿鵝鵬鷹麥齊齒齡龍龜")
_ACCENT = re.compile(r"[\u00c0-\u024f\u00bf\u00a1]")
CJK_RE = re.compile(r"[\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")
MIN_CONF = 40
_KO_SPLIT = re.compile(r"(?:[\uac00-\ud7af] ){2,}[\uac00-\ud7af]")


# =========================================================================== #
# Tesseract
# =========================================================================== #
class Engine:
    exe = None
    tessdata = None

    @classmethod
    def locate(cls):
        exe_name = "tesseract.exe" if IS_WIN else "tesseract"
        roots = []
        if hasattr(sys, "_MEIPASS"):                       # inside the one-file exe
            roots.append(os.path.join(sys._MEIPASS, "tesseract"))
        base = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
                else os.path.dirname(os.path.abspath(__file__)))
        roots.append(os.path.join(base, "tesseract"))
        for r in roots:
            if os.path.isfile(os.path.join(r, exe_name)):
                cls.exe = os.path.join(r, exe_name)
                td = os.path.join(r, "tessdata")
                cls.tessdata = td if os.path.isdir(td) else None
                return cls.exe
        import shutil
        for c in [shutil.which("tesseract"),
                  r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                  "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract",
                  "/usr/bin/tesseract"]:
            if c and os.path.isfile(c):
                cls.exe = c
                return c
        return None

    @classmethod
    def _env(cls):
        env = dict(os.environ)
        env["OMP_THREAD_LIMIT"] = "1"     # much faster for small images
        if cls.tessdata:
            env["TESSDATA_PREFIX"] = cls.tessdata
        return env

    @classmethod
    def _run(cls, args, data=None, timeout=30):
        kw = {}
        if IS_WIN:
            # no console window; below-normal priority so a running game keeps
            # its frame rate while text is being read
            kw["creationflags"] = 0x08000000 | 0x00004000
        elif hasattr(os, "nice"):
            kw["preexec_fn"] = lambda: os.nice(5)
        return subprocess.run([cls.exe] + args, input=data, capture_output=True,
                              timeout=timeout, env=cls._env(), **kw)

    @classmethod
    def languages(cls):
        if not cls.exe:
            return set()
        try:
            out = cls._run(["--list-langs"]).stdout.decode("utf-8", "replace")
            return {l.strip() for l in out.splitlines()[1:] if l.strip()}
        except Exception:
            return set()

    @classmethod
    def tsv(cls, img_l, lang, psm):
        """Run tesseract on a grayscale PIL image via stdin (no temp files)."""
        import io
        buf = io.BytesIO()
        img_l.save(buf, format="PPM")              # PGM, read natively by leptonica
        # Settings passed inline - no dependency on tessdata/configs files.
        p = cls._run(["stdin", "stdout", "-l", lang, "--psm", str(psm),
                      "-c", "tessedit_create_tsv=1", "-c", "tessedit_create_txt=0",
                      "-c", "tessedit_pageseg_mode=" + str(psm)],
                     data=buf.getvalue())
        if p.returncode != 0:
            raise RuntimeError(p.stderr.decode("utf-8", "replace").strip()[-300:])
        rows = []
        for line in p.stdout.decode("utf-8", "replace").splitlines()[1:]:
            f = line.split("\t")
            if len(f) < 12 or f[0] != "5":
                continue
            text = f[11].strip()
            if not text:
                continue
            try:
                rows.append({"block": int(f[2]), "par": int(f[3]), "line": int(f[4]),
                             "x": int(f[6]), "y": int(f[7]), "w": int(f[8]),
                             "h": int(f[9]), "conf": float(f[10]), "text": text})
            except ValueError:
                continue
        return rows


# =========================================================================== #
# OCR -> translatable items
# =========================================================================== #
@dataclass
class Item:
    x0: float
    y0: float
    x1: float
    y1: float
    text: str
    h: float                     # typical glyph height (px)
    kind: str = "line"           # "line" or "prose"
    n_lines: int = 1
    pitch: float = 0.0           # original line spacing for prose
    bg: tuple = (255, 255, 255)
    fg: tuple = (0, 0, 0)
    busy: bool = False           # background is not a flat colour
    em: float = 0.0              # estimated original font size (px)
    iy0: float = None            # measured ink band (tighter than OCR box)
    iy1: float = None
    cx0: float = None            # cover extents incl. text OCR missed
    cx1: float = None
    translation: str = None
    skip: bool = False           # numbers/symbols only - leave untouched
    lang: str = None             # source language (Google code) of this text
    conf: float = 100.0          # OCR confidence

    @property
    def w(self):
        return self.x1 - self.x0


def _pct(hist, frac):
    total = sum(hist)
    acc = 0
    for v, c in enumerate(hist):
        acc += c
        if acc >= total * frac:
            return v
    return 255


def _normalize(g):
    """Map the background (and faint borders/boxes) to white and stretch the
    text to full black. Tesseract's own global threshold fails on UI boxes."""
    hist = g.histogram()
    dark, med = _pct(hist, 0.01), _pct(hist, 0.5)
    if med - dark < 40:              # almost no contrast: leave as is
        return g
    t = (dark + med) / 2
    lut = [255 if v >= t else int(max(0, v - dark) * 255 / max(1, t - dark))
           for v in range(256)]
    return g.point(lut)


def _prep(img):
    """Return (scale, variants). Variants are dark-text-on-light images:
    'raw' keeps anti-aliasing (best for small UI text), 'norm' flattens
    backgrounds and boxes (best for bordered buttons, tinted panels), 'alt' is
    the opposite polarity (outlined subtitles, mixed themes)."""
    g = img.convert("L")
    w, h = g.size
    lh = _line_height(g)
    s = max(2, min(4, round(32 / lh))) if lh else 2
    while s > 1 and max(w, h) * s > 5200:     # keep OCR fast on big areas
        s -= 1
    if s > 1:
        g = g.resize((w * s, h * s), Image.BICUBIC)
    hist = g.histogram()
    inv = ImageOps.invert(g)
    dark_bg = sum(hist[:128]) > sum(hist[128:])
    raw, other = (inv, g) if dark_bg else (g, inv)
    span = 40 * s                    # longer than any glyph stroke in UI text
    return s, {"raw": raw, "norm": _unbox(_normalize(raw), span),
               "alt": _normalize(other)}


def _unbox(g, span):
    """Erase long straight lines (box borders, table rules, diagram
    connectors). Tesseract treats text joined to such lines as a picture and
    skips it. Glyph strokes are far shorter than `span`, so text is kept."""
    w, h = g.size
    if w < span * 2 and h < span * 2:
        return g
    mask = Image.new("L", g.size, 0)
    dark = g.point(lambda v: 255 if v < 128 else 0)
    for horiz in (True, False):
        if (w if horiz else h) < span * 2:
            continue
        for shift in (0, span // 2):               # catch lines at any offset
            src = dark.crop((shift, 0, w, h)) if horiz else dark.crop((0, shift, w, h))
            sw, sh = src.size
            nb = (sw if horiz else sh) // span
            if nb < 1:
                continue
            src = src.crop((0, 0, nb * span, sh) if horiz else (0, 0, sw, nb * span))
            small = src.resize((nb, sh) if horiz else (sw, nb), Image.BOX)
            runs = small.point(lambda v: 255 if v > 215 else 0)
            if runs.getbbox() is None:
                continue
            m = runs.resize(src.size, Image.NEAREST)
            mask.paste(255, (shift, 0) if horiz else (0, shift), m)
    if mask.getbbox() is None:
        return g
    from PIL import ImageFilter
    mask = mask.filter(ImageFilter.MaxFilter(5))
    out = g.copy()
    out.paste(255, (0, 0), mask)
    return out


def _line_height(g):
    """Median height of text lines, from the ink profile (before OCR)."""
    n = _normalize(g if sum(g.histogram()[128:]) >= g.width * g.height / 2
                   else ImageOps.invert(g))
    if n.width > 1200:
        n = n.resize((1200, max(1, round(n.height * 1200 / n.width))))
        k = g.width / 1200
    else:
        k = 1
    w = n.width
    rows = [sum(1 for v in n.crop((0, y, w, y + 1)).getdata() if v < 128)
            for y in range(n.height)]
    runs, start = [], None
    for y, c in enumerate(rows + [0]):
        ink = 0 < c < 0.9 * w
        if ink and start is None:
            start = y
        elif not ink and start is not None:
            if y - start >= 4:
                runs.append(y - start)
            start = None
    return _med(runs) * k if runs else 0


def _score(rows):
    return sum(len(r["text"]) * r["conf"] / 100 for r in rows
               if r["conf"] >= MIN_CONF)


def ocr_lang(tess_lang):
    """CJK models read Latin letters and digits poorly - add English."""
    parts = tess_lang.split("+")
    if any(p in CJK_TESS for p in parts) and "eng" not in parts:
        parts.append("eng")
    return "+".join(parts)


def _parts(tess_lang):
    return set(tess_lang.split("+"))


def _is_cjk_ocr(tess_lang):
    return any(p in CJK_TESS for p in _parts(tess_lang))


def _joiner(tess_lang):
    """How words are joined: no spaces for Chinese/Japanese, spaces otherwise,
    and per word pair when the capture mixes scripts."""
    parts = _parts(tess_lang) - {"eng", "spa"}
    if parts and parts <= NO_SPACE:
        if len(_parts(tess_lang)) == len(parts):
            return ""

        def join(words):
            out = ""
            for w in words:
                if out and not (_HAN.search(out[-1]) or _KANA.search(out[-1])) \
                        or out and not (_HAN.search(w[0]) or _KANA.search(w[0])):
                    out += " "
                out += w
            return out
        return join
    return " "


def _join(joiner, words):
    return joiner(words) if callable(joiner) else joiner.join(words)


def detect(img):
    """Which languages are on screen? One quick OCR pass per script, run in
    parallel, scored by confident characters of that script. Returns a dict:
    tess (OCR language string), han ('ja' / 'zh-CN' / 'zh-TW' / None),
    found (Google codes present, in order of amount)."""
    s, v = _prep(img)
    best = None
    for name in ("raw", "alt", "norm"):           # stop once the text is clear
        probe = v[name]
        if s > 2:                                  # detection doesn't need full size
            probe = probe.resize((probe.width * 2 // s, probe.height * 2 // s))
        res = _detect_pass(probe)
        if best is None or res[2] > best[2]:
            best = res
        if best[2] >= 12:
            break
    n, runs, total = best
    han_all = n["han_ja"] + n["han_chi_sim"] + n["han_chi_tra"]
    total = max(1, total)

    def present(k, share=0.05):
        return k >= 3 and k >= share * total

    tess, found = [], []
    han = None
    cjk_main = max(n["ko"], n["kana"] + han_all)
    second = lambda k: 0.2 if k < cjk_main else 0.05
    if present(n["kana"], second(n["kana"] + han_all)) and n["kana"] >= 2:
        tess.append("jpn")
        han = "ja"
        found.append(("ja", n["kana"] + han_all))
    elif present(han_all, second(han_all)):
        zh = "".join(r["text"] for l in ("chi_sim", "chi_tra") for r in runs[l]
                     if r["conf"] >= 60)
        ns = sum(ch in _SIMP_ONLY for ch in zh)
        nt = sum(ch in _TRAD_ONLY for ch in zh)
        trad = nt > ns if ns + nt else n["han_chi_tra"] > n["han_chi_sim"]
        tess.append("chi_tra" if trad else "chi_sim")
        han = "zh-TW" if trad else "zh-CN"
        found.append((han, han_all))
    if present(n["ko"], second(n["ko"])):
        tess.insert(0, "kor")
        found.append(("ko", n["ko"]))
    if present(n["latin"]) or not tess:
        tess.append("spa" if n["accent"] else "eng")
        found.append(("latin", n["latin"]))
    found.sort(key=lambda f: -f[1])
    return {"tess": "+".join(tess), "han": han, "found": [f[0] for f in found],
            "counts": dict(n)}


def _detect_pass(probe):
    langs = ("spa", "jpn", "kor", "chi_sim", "chi_tra")
    with ThreadPoolExecutor(len(langs)) as ex:
        futs = {l: ex.submit(Engine.tsv, probe, l, 11) for l in langs}
        runs = {}
        for l, f in futs.items():
            try:
                runs[l] = f.result()
            except Exception:
                runs[l] = []

    # Every model "reads" every script, so let them compete: each word box
    # goes to the model that read it most confidently.
    cands = []
    for l, rows in runs.items():
        for r in rows:
            if r["conf"] >= 50 and any(ch.isalpha() for ch in r["text"]):
                cands.append((r["conf"], l, r))
    cands.sort(key=lambda c: -c[0])
    won = []
    for conf, l, r in cands:
        a = r["w"] * r["h"]
        clash = False
        for _c, _l, k in won:
            ix = min(r["x"] + r["w"], k["x"] + k["w"]) - max(r["x"], k["x"])
            iy = min(r["y"] + r["h"], k["y"] + k["h"]) - max(r["y"], k["y"])
            if ix > 0 and iy > 0 and ix * iy > 0.4 * min(a, k["w"] * k["h"]):
                clash = True
                break
        if not clash:
            won.append((conf, l, r))
    n = Counter()
    for conf, l, r in won:
        t = r["text"]
        if l == "kor":
            n["ko"] += len(_HANGUL.findall(t))
        elif l == "jpn":
            n["kana"] += len(_KANA.findall(t))
            n["han_ja"] += len(_HAN.findall(t))
        elif l in ("chi_sim", "chi_tra"):
            n["han_" + l] += len(_HAN.findall(t))
        elif conf >= 60:
            n["latin"] += len(_LATIN.findall(t))
            n["accent"] += len(_ACCENT.findall(t))
    han_all = n["han_ja"] + n["han_chi_sim"] + n["han_chi_tra"]
    return n, runs, n["ko"] + n["kana"] + han_all + n["latin"]


def text_lang(text, han=None, default="auto"):
    """Language of one piece of text from its script (Latin -> 'auto')."""
    if _HANGUL.search(text):
        return "ko"
    if _KANA.search(text):
        return "ja"
    if _HAN.search(text):
        return han or "zh-CN"
    return default


def read_items(img, tess_lang):
    """OCR an RGB image and return a list of Items in image coordinates."""
    s, v = _prep(img)
    lang = ocr_lang(tess_lang)
    jobs = [("raw", 3), ("raw", 11), ("norm", 6), ("norm", 11), ("alt", 6)]
    with ThreadPoolExecutor(len(jobs)) as ex:
        futs = [ex.submit(Engine.tsv, v[name], lang, psm) for name, psm in jobs]
        results = [[r for r in f.result()
                    if not _junk(r["text"]) and not _suspect(r, tess_lang)]
                   for f in futs]
    scores = [_score(r) for r in results]
    best = 0                     # layout-aware pass unless another reads clearly more
    for i in range(1, len(jobs)):
        if scores[i] > scores[best] * 1.15 + 2:
            best = i
    rows = [r for r in results[best] if r["conf"] >= MIN_CONF or
            (r["conf"] >= 20 and len(r["text"]) >= 3)]
    if jobs[best][1] == 11:
        _relines(rows)           # sparse mode gives no usable line structure
    rows += _missed(rows, results, best, jobs)
    for r in rows:
        for k in ("x", "y", "w", "h"):
            r[k] /= s
    rgb = img if img.mode == "RGB" else img.convert("RGB")
    items = [it for it in _group(rows, tess_lang, rgb) if not _noise(it)]
    for it in items:
        if "kor" in _parts(tess_lang):
            it.text = _KO_SPLIT.sub(lambda m: m.group(0).replace(" ", ""), it.text)
        it.skip = not any(ch.isalpha() for ch in it.text)
    for it in items:
        if it.kind == "line":
            _extend(rgb, it, items)
    _harmonize(items)
    return items


def _extend(rgb, it, items):
    """Grow the cover area sideways over leftover glyphs of the same colour
    that OCR skipped (a lone 'I', a quote mark), so nothing peeks out."""
    W, H = rgb.size
    y0, y1 = max(0, int(it.y0)), min(H, int(it.y1) + 1)
    if y1 - y0 < 3:
        return
    em = it.em or it.h
    thr = _dist(it.fg, it.bg) * 0.5
    px = rgb.load()
    ystep = max(1, (y1 - y0) // 12)

    def ink(x):
        return any(_dist(px[x, y], it.fg) < thr for y in range(y0, y1, ystep))

    def blocked(x):
        return any(o is not it and o.x0 - 2 <= x <= o.x1 + 2 and
                   o.y0 < it.y1 and o.y1 > it.y0 for o in items)

    for direction in (-1, 1):
        edge = int(it.x0) - 1 if direction < 0 else int(it.x1) + 1
        last, x, limit = edge - direction, edge, int(4 * em)
        for _ in range(limit):
            if not (0 <= x < W) or blocked(x):
                break
            if ink(x):
                last = x
            elif abs(x - last) > 0.8 * em:
                break
            x += direction
        if direction < 0:
            it.cx0 = min(it.x0, last)
        else:
            it.cx1 = max(it.x1, last)


def _harmonize(items):
    """Give items of nearly the same size exactly the same size, so menus,
    tables and button rows render with consistent type."""
    order = sorted(items, key=lambda i: i.em)
    group = []
    for it in order + [None]:
        if it is not None and group and it.em <= group[0].em * 1.12:
            group.append(it)
            continue
        if group:
            m = _med([g.em for g in group])
            for g in group:
                g.em = m
        group = [it] if it is not None else []


def _noise(it):
    """A tiny, unsure reading - usually a box corner, arrow head or icon."""
    n = sum(ch.isalnum() for ch in it.text)
    return (n <= 2 and it.conf < 75) or (n <= 4 and it.conf < 60)


def _junk(t):
    """Stray marks from borders/icons: no letters or digits at all."""
    return not any(ch.isalnum() for ch in t)


def _suspect(r, tess_lang):
    """A CJK model 'reading' a short Latin word with low confidence is almost
    always a misread complex glyph (e.g. 繼續 -> 'BR')."""
    t = r["text"]
    return _is_cjk_ocr(tess_lang) and t.isascii() and \
        len(t) <= 3 and not t.isdigit() and r["conf"] < 70


def _missed(rows, results, best, jobs):
    """Confident words that the chosen reading skipped but another one found
    (e.g. white text on a coloured button, read only in reverse polarity)."""
    def overlaps(r, others):
        a = r["w"] * r["h"]
        for k in others:
            ix = min(r["x"] + r["w"], k["x"] + k["w"]) - max(r["x"], k["x"])
            iy = min(r["y"] + r["h"], k["y"] + k["h"]) - max(r["y"], k["y"])
            if ix > 0 and iy > 0 and ix * iy > 0.3 * min(a, k["w"] * k["h"]):
                return True
        return False
    taken, extra = list(rows), []
    for i, res in enumerate(results):
        if i == best:
            continue
        add = [dict(r) for r in res if r["conf"] >= 70 and
               sum(ch.isalnum() for ch in r["text"]) >= 2 and not overlaps(r, taken)]
        if not add:
            continue
        if jobs[i][1] == 11:
            _relines(add)
        for r in add:
            # join the line it sits on, so the sentence stays whole
            cy = r["y"] + r["h"] / 2
            host = min((k for k in rows if abs(k["y"] + k["h"] / 2 - cy)
                        < 0.45 * max(k["h"], r["h"])),
                       key=lambda k: abs(k["x"] - r["x"]), default=None)
            if host is not None:
                r["block"], r["par"], r["line"] = host["block"], host["par"], host["line"]
            else:
                r["block"] += 1000 * (i + 1)      # a line of its own
        taken += add
        extra += add
    return extra


def _relines(rows):
    """Assign line numbers by geometry (for sparse OCR mode)."""
    rows.sort(key=lambda r: r["y"] + r["h"] / 2)
    line, cy, lh = 0, None, 0
    for r in rows:
        c = r["y"] + r["h"] / 2
        if cy is None or abs(c - cy) > 0.5 * max(lh, r["h"]):
            line += 1
            cy, lh = c, r["h"]
        r["block"], r["par"], r["line"] = 1, 1, line


def reading_order(items):
    """Sort into rows (by vertical overlap), then left to right."""
    items = sorted(items, key=lambda i: (i.y0 + i.y1) / 2)
    rows = []
    for it in items:
        c = (it.y0 + it.y1) / 2
        for row in rows:
            r0 = row[0]
            if abs(c - (r0.y0 + r0.y1) / 2) < 0.5 * max(it.h, r0.h) and \
                    it.kind == "line" and r0.kind == "line":
                row.append(it)
                break
        else:
            rows.append([it])
    out = []
    for row in rows:
        out.extend(sorted(row, key=lambda i: i.x0))
    return out


def _med(vals):
    v = sorted(vals)
    return v[len(v) // 2] if v else 0


def _gap_inked(gray, x0, x1, y0, y1):
    """True if the space between two words holds text OCR skipped (so it is
    one line with a missed word, not two table columns)."""
    x0, x1, y0, y1 = int(x0) + 2, int(x1) - 2, int(y0), int(y1) + 1
    if x1 - x0 < 4 or y1 - y0 < 3:
        return False
    band = gray.crop((x0, y0, x1, y1))
    hist = band.histogram()
    med = _pct(hist, 0.5)
    px = band.load()
    H = band.height

    pats = [tuple(y for y in range(H) if abs(px[x, y] - med) > 70)
            for x in range(band.width)]
    # A connector line or a filled box/button repeats the same column pattern
    # for longer than any glyph stroke (about one character); skipped glyphs
    # (or a bracket like 「) change every few pixels. Count only the latter.
    cols, i, n = 0, 0, len(pats)
    while i < n:
        j = i
        while j + 1 < n and pats[j + 1] == pats[i]:
            j += 1
        length = j - i + 1
        if pats[i] and length < 0.8 * H:
            cols += length
        i = j + 1
    return cols >= 0.25 * band.width


def _join_split_lines(lines, gray):
    """Tesseract sometimes cuts one text line into separate blocks (often
    around a character it couldn't read). Put pieces that sit on the same
    row, close together, back into one line - the usual column-gap rule
    below still splits real table columns."""
    def box(ws):
        return (min(w["x"] for w in ws), min(w["y"] for w in ws),
                max(w["x"] + w["w"] for w in ws), max(w["y"] + w["h"] for w in ws))
    keys = list(lines)
    merged = True
    while merged:
        merged = False
        for i, a in enumerate(keys):
            if a not in lines:
                continue
            ax0, ay0, ax1, ay1 = box(lines[a])
            for b in keys[i + 1:]:
                if b not in lines:
                    continue
                bx0, by0, bx1, by1 = box(lines[b])
                ov = min(ay1, by1) - max(ay0, by0)
                h = min(ay1 - ay0, by1 - by0)
                hh = max(ay1 - ay0, by1 - by0)
                if h <= 0 or ov < 0.6 * h or h < 0.6 * hh:   # same row, same size
                    continue
                gap = max(bx0 - ax1, ax0 - bx1)
                if gap < max(1.8 * hh, 14) or (gap < 6 * hh and _gap_inked(
                        gray, min(ax1, bx1), max(ax0, bx0), max(ay0, by0), min(ay1, by1))):
                    lines[a] = lines[a] + lines.pop(b)
                    ax0, ay0, ax1, ay1 = box(lines[a])
                    merged = True


def _group(rows, lang, rgb):
    joiner = _joiner(lang)
    gray = rgb.convert("L")
    lines = OrderedDict()
    for r in rows:
        lines.setdefault((r["block"], r["par"], r["line"]), []).append(r)
    _join_split_lines(lines, gray)

    # 1) each OCR line -> one or more segments (split on wide gaps = columns)
    segs_by_par = OrderedDict()
    for (b, p, _), words in lines.items():
        words.sort(key=lambda r: r["x"])
        h = _med([w["h"] for w in words])
        cur = [words[0]]
        segs = []
        for w in words[1:]:
            gx0 = cur[-1]["x"] + cur[-1]["w"]
            gap = w["x"] - gx0
            if gap > max(1.8 * h, 14) and not _gap_inked(
                    gray, gx0, w["x"], min(cur[-1]["y"], w["y"]),
                    max(cur[-1]["y"] + cur[-1]["h"], w["y"] + w["h"])):
                segs.append(cur)
                cur = [w]
            else:
                cur.append(w)
        segs.append(cur)
        line_segs = []
        for sg in segs:
            it = _seg(sg, joiner)
            _colors(rgb, it)
            it.em = _ink_em(rgb, it)
            line_segs.append(it)
        segs_by_par.setdefault((b, p), []).append(line_segs)

    # 2) merge consecutive full-width lines into prose paragraphs. Geometry
    #    decides, not Tesseract's paragraph ids (often one per line in CJK).
    items, run = [], []

    def flush():
        if run:
            if _is_prose(run):
                items.append(_merge(run, joiner))
            else:
                items.extend(run)
            run.clear()

    for par_lines in segs_by_par.values():
        for ls in par_lines:
            if len(ls) == 1:
                if run and not _continues(run[-1], ls[0]):
                    flush()
                run.append(ls[0])
            else:                       # table-like row: keep cells separate
                flush()
                items.extend(ls)
    flush()
    return reading_order(_dedupe(items))


def _dedupe(items):
    """Drop OCR fragments that sit on top of a stronger reading."""
    def area(i):
        return max(1.0, (i.x1 - i.x0) * (i.y1 - i.y0))
    keep = []
    for it in sorted(items, key=lambda i: -len(i.text)):
        dup = False
        for k in keep:
            ix = min(it.x1, k.x1) - max(it.x0, k.x0)
            iy = min(it.y1, k.y1) - max(it.y0, k.y0)
            if ix > 0 and iy > 0 and ix * iy > 0.5 * min(area(it), area(k)):
                dup = True
                break
        if not dup:
            keep.append(it)
    return keep


_ASC = set("bdfhklt") | set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ÁÉÍÓÚÑÜ") | set("áéíóúñü¿¡?!&%$#")
_DESC = set("gjpqyQ(),;[]")


def _ratio(t):
    """Ink height of text `t` as a fraction of its font size."""
    if any("\uac00" <= c <= "\ud7af" for c in t):
        r = 0.86
    elif any("\u4e00" <= c <= "\u9fff" for c in t):
        r = 0.90
    elif any("\u3040" <= c <= "\u30ff" for c in t):
        r = 0.84
    else:
        asc = any(c in _ASC for c in t)
        desc = any(c in _DESC for c in t)
        r = (0.74 if asc else 0.54) + (0.22 if desc else 0.0)
    return r


def _ink_em(rgb, it):
    """Font size from the real ink rows of the item (ignores table rules and
    box borders), corrected for which letters are present."""
    W, H = rgb.size
    x0, x1 = max(0, int(it.x0)), min(W, int(it.x1) + 1)
    y0, y1 = max(0, int(it.y0) - 3), min(H, int(it.y1) + 4)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return it.h / _ratio(it.text)
    crop = rgb.crop((x0, y0, x1, y1))
    w = crop.width
    step = max(1, w // 300)
    px = crop.load()
    thr = _dist(it.fg, it.bg) * 0.5
    rows = []
    for y in range(crop.height):
        n = 0
        for x in range(0, w, step):
            if _dist(px[x, y], it.fg) < thr:
                n += 1
        rows.append(n * step)
    inked = [0 < n < 0.85 * w for n in rows]
    runs, start = [], None                 # contiguous bands of ink rows
    for i, v in enumerate(inked + [False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            runs.append((start, i - 1))
            start = None
    if not runs:
        return it.h / _ratio(it.text)
    # merge bands split by tiny gaps (i/j dots, accents), then take the band
    # at the line's centre - a loose OCR box may also touch the next line
    merged = [list(runs[0])]
    for a, b in runs[1:]:
        if a - merged[-1][1] <= max(2, (b - a + 1) * 0.25):
            merged[-1][1] = b
        else:
            merged.append([a, b])
    centre = (it.y0 + it.y1) / 2 - y0
    band = min(merged, key=lambda r: 0 if r[0] <= centre <= r[1]
               else min(abs(centre - r[0]), abs(centre - r[1])))
    h = band[1] - band[0] + 1
    it.iy0, it.iy1 = y0 + band[0], y0 + band[1]
    return h / _ratio(it.text)


def _seg(words, joiner):
    x0 = min(w["x"] for w in words)
    y0 = min(w["y"] for w in words)
    x1 = max(w["x"] + w["w"] for w in words)
    y1 = max(w["y"] + w["h"] for w in words)
    text = _join(joiner, [w["text"] for w in words])
    it = Item(x0, y0, x1, y1, text, y1 - y0)
    it.conf = sum(w["conf"] for w in words) / len(words)
    return it


def _continues(a, b):
    """Is line b plausibly the next line of the same paragraph as a?"""
    em = ((a.em or a.h) + (b.em or b.h)) / 2
    same_size = 0.82 < (b.em or b.h) / max(1, a.em or a.h) < 1.22
    def mid(i):
        return (i.iy0 + i.iy1) / 2 if i.iy0 is not None else (i.y0 + i.y1) / 2
    step = mid(b) - mid(a)                # centre-to-centre line spacing
    return (0.6 * em < step <= 1.75 * em and abs(a.x0 - b.x0) < 2.5 * em
            and same_size)


def _is_prose(run):
    if len(run) < 2:
        return False
    maxw = max(i.w for i in run)
    h = _med([i.h for i in run])
    if maxw < 7 * h:
        return False
    return all(i.w >= 0.6 * maxw for i in run[:-1])


def _merge(run, joiner):
    parts = []
    for i, it in enumerate(run):
        t = it.text
        if parts and joiner != "" and parts[-1].endswith("-") and t[:1].islower():
            parts[-1] = parts[-1][:-1] + t
            continue
        parts.append(t)
    text = _join(joiner, parts)
    it = Item(min(i.x0 for i in run), min(i.y0 for i in run),
              max(i.x1 for i in run), max(i.y1 for i in run),
              text, _med([i.h for i in run]), kind="prose", n_lines=len(run))
    it.em = _med([i.em for i in run])
    it.bg, it.fg = run[0].bg, run[0].fg
    it.busy = sum(i.busy for i in run) * 2 > len(run)
    it.pitch = (run[-1].y0 - run[0].y0) / (len(run) - 1)
    return it


# ---------------------------------------------------------------- colours
def _q(p):
    return (p[0] >> 3, p[1] >> 3, p[2] >> 3)


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def _lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _colors(rgb, it, pad=3):
    W, H = rgb.size
    x0, y0 = max(0, int(it.x0) - pad), max(0, int(it.y0) - pad)
    x1, y1 = min(W - 1, int(it.x1) + pad), min(H - 1, int(it.y1) + pad)
    if x1 <= x0 or y1 <= y0:
        return
    step = max(1, (x1 - x0 + y1 - y0) // 150)
    ring = []
    for x in range(x0, x1 + 1, step):
        ring.append(rgb.getpixel((x, y0)))
        ring.append(rgb.getpixel((x, y1)))
    for y in range(y0, y1 + 1, step):
        ring.append(rgb.getpixel((x0, y)))
        ring.append(rgb.getpixel((x1, y)))
    cnt = Counter(_q(p) for p in ring)
    mq, _ = cnt.most_common(1)[0]
    same = [p for p in ring if _q(p) == mq]
    bg = tuple(round(sum(p[i] for p in same) / len(same)) for i in range(3))
    tight = sum(1 for p in ring if _dist(p, bg) < 12) / len(ring)
    loose = sum(1 for p in ring if _dist(p, bg) < 40) / len(ring)
    # Photos/video/gradients: colours spread out (tight << loose). Flat UI
    # backgrounds with another word poking into the ring: tight ~= loose.
    it.busy = tight < 0.85 and loose - tight > 0.12
    if it.busy:                                   # photo / gradient behind text
        avg = tuple(sum(p[i] for p in ring) // len(ring) for i in range(3))
        bg = avg
    inner = rgb.crop((int(it.x0), int(it.y0), max(int(it.x0) + 1, int(it.x1)),
                      max(int(it.y0) + 1, int(it.y1))))
    if inner.width * inner.height > 40000:
        inner = inner.resize((max(1, inner.width // 3), max(1, inner.height // 3)))
    far = [p for p in inner.getdata() if _dist(p, bg) > 90]
    fg = None
    if len(far) >= 6:
        # Anti-aliased edges outnumber solid stroke pixels in thin fonts; the
        # true text colour is the most distinct quarter of the ink.
        far.sort(key=lambda p: _dist(p, bg), reverse=True)
        core_px = far[:max(3, len(far) // 4)]
        fg = tuple(round(sum(p[i] for p in core_px) / len(core_px)) for i in range(3))
    if fg is None or contrast(fg, bg) < 3.0:
        fg = (0, 0, 0) if contrast((0, 0, 0), bg) >= contrast((255,) * 3, bg) \
            else (255, 255, 255)
    it.bg, it.fg = bg, fg


# =========================================================================== #
# Translation (Google, no key) with batching + cache
# =========================================================================== #
class TranslateError(Exception):
    """code: offline / busy / service / failed (+ fmt) - the UI translates it."""

    def __init__(self, msg, code="failed", **fmt):
        super().__init__(msg)
        self.code, self.fmt = code, fmt


_cache = OrderedDict()
_cache_lock = threading.Lock()
CACHE_MAX = 600


def _cache_get(k):
    with _cache_lock:
        if k in _cache:
            _cache.move_to_end(k)
            return _cache[k]
    return None


def _cache_put(k, v):
    with _cache_lock:
        _cache[k] = v
        _cache.move_to_end(k)
        while len(_cache) > CACHE_MAX:
            _cache.popitem(last=False)


def _http_json(url, data=None, timeout=8):
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Content-Type": "application/x-www-form-urlencoded;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _gtx(text, src, dst):
    base = ("https://translate.googleapis.com/translate_a/single?client=gtx"
            f"&dt=t&sl={src}&tl={dst}")
    data = urllib.parse.urlencode({"q": text}).encode()
    js = _http_json(base, data=data)
    return "".join(seg[0] for seg in js[0] if seg and seg[0])


def _dict_ext(text, src, dst):
    url = ("https://clients5.google.com/translate_a/t?client=dict-chrome-ex"
           f"&sl={src}&tl={dst}&q=" + urllib.parse.quote(text))
    js = _http_json(url)
    out = js[0] if isinstance(js, list) else js
    if isinstance(out, list):
        out = out[0]
    if not isinstance(out, str):
        raise TranslateError("unexpected reply", "failed", name="reply")
    return out


def _one(text, src, dst):
    """Single string via Google (with one retry), then the Chrome endpoint."""
    last = None
    for attempt, fn in enumerate((_gtx, _gtx, _dict_ext)):
        try:
            r = fn(text, src, dst)
            if r and r.strip():
                return r.strip()
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                _google_cooldown()
                break
        except Exception as e:
            last = e
        time.sleep(0.2 * (attempt + 1))
    raise _friendly(last)


def _friendly(e):
    if isinstance(e, TranslateError):
        return e
    if isinstance(e, urllib.error.HTTPError):
        if e.code == 429:
            return TranslateError("The translation services are busy - try again "
                                  "in a minute.", "busy")
        return TranslateError(f"The translation service returned an error "
                              f"({e.code}).", "service", code=e.code)
    if isinstance(e, (urllib.error.URLError, OSError)):
        return TranslateError("No internet connection - couldn't reach the "
                              "translation service.", "offline")
    return TranslateError(f"Translation failed ({e.__class__.__name__}).", "failed",
                          name=e.__class__.__name__)


# --------------------------------------------------------- backup provider
_cool = {"until": 0.0}


def _google_cooldown(seconds=600):
    _cool["until"] = time.time() + seconds


def _gtx_alt(text, src, dst):
    """Same Google engine via its other public host (separate rate limit)."""
    url = ("https://translate.google.com/translate_a/single?client=gtx&dt=t"
           f"&sl={src}&tl={dst}")
    js = _http_json(url, data=urllib.parse.urlencode({"q": text}).encode())
    return "".join(seg[0] for seg in js[0] if seg and seg[0])


def _mymemory(text, src, dst):
    """MyMemory public API (no key). Max ~450 chars per request."""
    parts, cur = [], ""
    for sent in re.split(r"(?<=[.!?。！？])\s*", text):
        if cur and len(cur) + len(sent) > 450:
            parts.append(cur)
            cur = ""
        cur = (cur + " " + sent).strip() if cur else sent
    if cur:
        parts.append(cur)
    out = []
    for p in parts or [text]:
        url = ("https://api.mymemory.translated.net/get?langpair="
               f"{src}|{dst}&q=" + urllib.parse.quote(p[:480]))
        js = _http_json(url)
        if int(js.get("responseStatus", 200)) != 200:
            raise urllib.error.HTTPError(url, int(js.get("responseStatus", 500)),
                                         str(js.get("responseDetails")), {}, None)
        t = (js.get("responseData") or {}).get("translatedText") or ""
        if not t or "MYMEMORY WARNING" in t.upper():
            raise urllib.error.HTTPError(url, 429, "quota", {}, None)
        out.append(t)
    return " ".join(out).strip()


_alt_cool = {"until": 0.0}


def _backup_batch(texts, src, dst):
    def one(t):
        if time.time() > _alt_cool["until"]:
            try:
                return _gtx_alt(t, src, dst).strip()
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    _alt_cool["until"] = time.time() + 600
            except Exception:
                pass
        return _mymemory(t, src, dst)
    with ThreadPoolExecutor(min(4, len(texts))) as ex:
        return list(ex.map(one, texts))


def _google_batch(texts, src, dst):
    out = _one("\n".join(texts), src, dst)
    parts = [p.strip() for p in out.split("\n")]
    if len(parts) == len(texts):
        return parts
    return [_one(t, src, dst) for t in texts]      # line count changed


def translate(texts, src, dst):
    """Translate a list of strings. Returns (results, TranslateError or None).
    Failed entries are None. Lines are batched; Google first, Microsoft as
    automatic backup (alone for 10 minutes after Google rate-limits us)."""
    texts = [" ".join(t.split()) for t in texts]
    results = [None] * len(texts)
    todo = []
    for i, t in enumerate(texts):
        hit = _cache_get((src, dst, t))
        if hit is not None:
            results[i] = hit
        else:
            todo.append(i)
    if not todo:
        return results, None

    batches, cur, size = [], [], 0
    for i in todo:
        if cur and size + len(texts[i]) > 1500:
            batches.append(cur)
            cur, size = [], 0
        cur.append(i)
        size += len(texts[i]) + 1
    if cur:
        batches.append(cur)

    def run_batch(idx):
        part = [texts[i] for i in idx]
        order = (_google_batch, _backup_batch) if time.time() > _cool["until"] \
            else (_backup_batch,)
        last, busy = None, None
        for fn in order:
            try:
                out = fn(part, src, dst)
                if len(out) == len(idx) and all(out):
                    return list(zip(idx, out))
            except urllib.error.HTTPError as e:
                last = e
                if e.code == 429:
                    busy = e
                    if fn is _google_batch:
                        _google_cooldown()
            except TranslateError as e:
                last = e
                if e.code == "offline":
                    last = urllib.error.URLError("offline")
            except Exception as e:
                last = e
        offline = isinstance(last, (urllib.error.URLError, OSError)) and \
            not isinstance(last, urllib.error.HTTPError)
        if offline or isinstance(getattr(last, "__cause__", None), urllib.error.URLError):
            raise _friendly(urllib.error.URLError("offline"))
        if busy is not None or time.time() < _cool["until"]:
            raise _friendly(busy or urllib.error.HTTPError("", 429, "", {}, None))
        raise _friendly(last)

    err = None
    with ThreadPoolExecutor(min(4, len(batches))) as ex:
        futs = [ex.submit(run_batch, b) for b in batches]
        for f in futs:
            try:
                for i, tr in f.result():
                    results[i] = tr
                    _cache_put((src, dst, texts[i]), tr)
            except TranslateError as e:
                err = e
            except Exception as e:
                err = _friendly(e)
    return results, err


# ------------------------------------------------------------ AI engine
AI_URL = "https://api.anthropic.com/v1/messages"
AI_MODEL = "claude-haiku-5-5"
STYLES = ("literal", "natural", "conversational", "professional", "localized")
_STYLE_RULES = {
    "literal": "Literal: stay as close to the source wording and sentence structure "
               "as the target language allows. Keep every detail; add nothing, "
               "drop nothing, don't paraphrase.",
    "natural": "Natural: fluent text a native speaker would write, with the same "
               "meaning and tone as the source.",
    "conversational": "Conversational: relaxed everyday spoken language, the way "
                      "friends talk. Contractions and casual phrasing are fine.",
    "professional": "Professional: polished, formal, business-appropriate "
                    "register.",
    "localized": "Localized: adapt for a native reader of the target language - use "
                 "local equivalents for idioms, jokes and cultural references, and "
                 "local conventions for dates, numbers and units.",
}
LANG_NAMES = {"en": "English", "zh-CN": "Simplified Chinese",
              "zh-TW": "Traditional Chinese", "es": "Spanish", "ko": "Korean",
              "ja": "Japanese", "auto": None}
_AI_SYSTEM = """You translate text captured from a user's screen: a game, app, \
web page, document, chat or video. You get a JSON list of text segments from ONE \
screen, in reading order. Together they are the context.

Rules:
1. Translate every segment into {target}. Read all segments first: use them to \
understand the scene, who is speaking, and what ambiguous words mean.
2. Translate meaning, sentence by sentence. A segment may continue the one before \
it; keep the sentence coherent across segments.
3. Keep character names, product and brand names, place names, technical terms, \
commands, code, numbers and units correct and consistent. Use the established \
{target} name when one is well known; otherwise keep the name as written (or the \
usual transliteration).
4. Idioms, slang, sarcasm, humour, wordplay and cultural expressions must keep \
their meaning and effect in {target}, not just their words (in the literal style, \
translate faithfully instead).
5. A segment that is already in {target}, or is only a name, number, code or \
symbol, is returned unchanged.
6. Each translation is drawn back in the space of the original, so keep it about \
as long as the original where you can. One output per segment, same order, no \
line breaks, no notes.

Style - {style}

Reply with only JSON: {{"translations": ["...", ...]}}"""


def _ai_call(texts, src, dst, style, key, model, timeout):
    target = LANG_NAMES.get(dst, dst)
    src_name = LANG_NAMES.get(src)
    payload = json.dumps(texts, ensure_ascii=False)
    user = (f"Source language: {src_name or 'detect it (segments may be in different languages)'}\n"
            f"Target language: {target}\n\nSegments:\n{payload}")
    body = json.dumps({
        "model": model,
        "max_tokens": min(8192, 512 + 4 * len(payload)),
        "system": _AI_SYSTEM.format(target=target, style=_STYLE_RULES[style]),
        "messages": [{"role": "user", "content": user}],
    }).encode("utf-8")
    req = urllib.request.Request(AI_URL, data=body, headers={
        "x-api-key": key, "anthropic-version": "2023-06-01",
        "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        js = json.loads(r.read().decode("utf-8"))
    text = "".join(b.get("text", "") for b in js.get("content", [])
                   if b.get("type") == "text")
    a, b = text.find("{"), text.rfind("}")
    out = json.loads(text[a:b + 1]).get("translations") if a >= 0 and b > a else None
    if not isinstance(out, list) or len(out) != len(texts):
        raise TranslateError("unexpected reply", "failed", name="AI reply")
    return [" ".join(str(t).split()) for t in out]


def ai_translate(texts, src, dst, style="natural", key="", model=AI_MODEL,
                 timeout=45):
    """Context-aware translation with Claude (the user's own API key).
    Returns (results, TranslateError or None) like translate()."""
    if not key:
        return [None] * len(texts), TranslateError("no API key", "ai_key")
    texts = [" ".join(t.split()) for t in texts]
    style = style if style in STYLES else "natural"
    ck = ("ai", model, style, src, dst, tuple(texts))
    hit = _cache_get(ck)
    if hit is not None:
        return list(hit), None
    # one request per ~3000 characters, so very large captures stay fast
    chunks, cur, size = [], [], 0
    for i, t in enumerate(texts):
        if cur and size + len(t) > 3000:
            chunks.append(cur)
            cur, size = [], 0
        cur.append(i)
        size += len(t)
    if cur:
        chunks.append(cur)
    results = [None] * len(texts)
    try:
        with ThreadPoolExecutor(min(3, len(chunks))) as ex:
            futs = [(c, ex.submit(_ai_call, [texts[i] for i in c], src, dst, style,
                                  key, model, timeout)) for c in chunks]
            for c, f in futs:
                for i, tr in zip(c, f.result()):
                    results[i] = tr
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return results, TranslateError("API key was not accepted", "ai_key")
        if e.code in (429, 529):
            return results, TranslateError("AI service busy", "busy")
        return results, _friendly(e)
    except Exception as e:
        return results, _friendly(e)
    _cache_put(ck, tuple(results))
    return results, None


def _same(a, b):
    norm = lambda t: re.sub(r"[\s\W_]+", "", t).casefold()
    return norm(a) == norm(b)


def process(img, src_name, dst_name, progress=None, engine="google",
            style="natural", key="", model=AI_MODEL):
    """OCR + translate. Returns (items, error). Items keep .translation.
    src_name may be AUTO: the languages are detected, and a screen that mixes
    languages is translated piece by piece. Text already in the target
    language is left untouched."""
    _, dst = LANGUAGES[dst_name]
    if progress:
        progress("reading")
    if src_name == AUTO:
        det = detect(img)
        tess, han, src = det["tess"], det["han"], "auto"
    else:
        tess, src = LANGUAGES[src_name]
        han = src if src in ("ja", "zh-CN", "zh-TW") else None
    items = read_items(img, tess)
    todo = []
    for it in items:
        if it.skip:
            continue
        it.lang = text_lang(it.text, han, src) if src == "auto" else src
        if it.lang == dst:
            it.skip = True               # already in the target language
            continue
        todo.append(it)
    if not todo:
        return items, None
    if progress:
        progress("translating")
    texts = [it.text for it in todo]
    err = None
    res = None
    if engine == "claude":
        res, err = ai_translate(texts, src, dst, style, key, model)
        if err is not None:
            failed = [i for i, r in enumerate(res) if r is None]
            g, gerr = _google_groups([todo[i] for i in failed], dst)
            for i, r in zip(failed, g):
                res[i] = r
            err = TranslateError(str(err), "ai_fallback", reason=err.code) \
                if gerr is None else gerr
    else:
        res, err = _google_groups(todo, dst)
    latin_dst = dst not in ("zh-CN", "zh-TW", "ja", "ko")
    for it, tr in zip(todo, res):
        if tr and _same(tr, it.text):    # e.g. English text on an "auto" screen
            it.skip = True
            continue
        if tr and latin_dst and tr[0].islower():
            first = it.text.strip()[:1]
            if not first.isalpha() or not first.islower():   # caseless or capital
                tr = tr[0].upper() + tr[1:]
        it.translation = tr
    return items, err


def _google_groups(items, dst):
    """Google/backup translation, one batch per source language."""
    groups = OrderedDict()
    for i, it in enumerate(items):
        groups.setdefault(getattr(it, "lang", None) or "auto", []).append(i)
    res, err = [None] * len(items), None
    for lang, idx in groups.items():
        out, e = translate([items[i].text for i in idx], lang, dst)
        for i, r in zip(idx, out):
            res[i] = r
        err = err or e
    return res, err


# =========================================================================== #
# Rendering
# =========================================================================== #
_WINF = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
FONT_CANDIDATES = {
    "latin": [(os.path.join(_WINF, "segoeui.ttf"), 0), (os.path.join(_WINF, "arial.ttf"), 0),
              ("/System/Library/Fonts/Helvetica.ttc", 0),
              ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 0)],
    "zh-CN": [(os.path.join(_WINF, "msyh.ttc"), 0), (os.path.join(_WINF, "simsun.ttc"), 0),
              ("/System/Library/Fonts/PingFang.ttc", 0),
              ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2)],
    "zh-TW": [(os.path.join(_WINF, "msjh.ttc"), 0), (os.path.join(_WINF, "mingliu.ttc"), 0),
              ("/System/Library/Fonts/PingFang.ttc", 1),
              ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 3)],
    "ja": [(os.path.join(_WINF, "YuGothM.ttc"), 0), (os.path.join(_WINF, "meiryo.ttc"), 0),
           (os.path.join(_WINF, "msgothic.ttc"), 0),
           ("/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc", 0),
           ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0)],
    "ko": [(os.path.join(_WINF, "malgun.ttf"), 0), (os.path.join(_WINF, "gulim.ttc"), 0),
           ("/System/Library/Fonts/AppleSDGothicNeo.ttc", 0),
           ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1)],
}
_NOTO_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
FONT_CANDIDATES.update({
    "latin/b": [(os.path.join(_WINF, "seguisb.ttf"), 0), (os.path.join(_WINF, "segoeuib.ttf"), 0),
                (os.path.join(_WINF, "arialbd.ttf"), 0),
                ("/System/Library/Fonts/Helvetica.ttc", 1),
                ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 0)],
    "zh-CN/b": [(os.path.join(_WINF, "msyhbd.ttc"), 0), (_NOTO_B, 2)],
    "zh-TW/b": [(os.path.join(_WINF, "msjhbd.ttc"), 0), (_NOTO_B, 3)],
    "ja/b": [(os.path.join(_WINF, "YuGothB.ttc"), 0), (os.path.join(_WINF, "meiryob.ttc"), 0),
             (_NOTO_B, 0)],
    "ko/b": [(os.path.join(_WINF, "malgunbd.ttf"), 0), (_NOTO_B, 1)],
})
_font_path = {}
_font_cache = OrderedDict()


def font_for(script, px):
    """script: 'latin', 'zh-CN', ... optionally with '/b' for bold."""
    if script not in _font_path:
        cands = FONT_CANDIDATES[script]
        if script.endswith("/b"):          # fall back to the regular face
            cands = cands + FONT_CANDIDATES[script[:-2]]
        _font_path[script] = next(((p, i) for p, i in cands
                                   if os.path.isfile(p)), None)
    path = _font_path[script]
    key = (script, px)
    f = _font_cache.get(key)
    if f is None:
        try:
            f = ImageFont.truetype(path[0], px, index=path[1]) if path \
                else ImageFont.load_default(px)
        except Exception:
            f = ImageFont.load_default(px)
        _font_cache[key] = f
        while len(_font_cache) > 16:          # CJK faces cost ~2 MB each
            _font_cache.popitem(last=False)
    else:
        _font_cache.move_to_end(key)
    return f


REF_PX = 100
_ref = {}


class Measure:
    """Measures text at any size using one reference face per script
    (glyph advances scale linearly), so layout search creates no fonts."""

    def __init__(self, script, px):
        if script not in _ref:
            _ref[script] = font_for(script, REF_PX)
            _font_cache.pop((script, REF_PX), None)
        self.f = _ref[script]
        self.k = px / REF_PX
        asc, desc = self.f.getmetrics()
        self.asc, self.desc = asc * self.k, desc * self.k

    def __call__(self, text):
        return self.f.getlength(text) * self.k


def script_for(text, dst):
    if dst in ("zh-CN", "zh-TW", "ja", "ko"):
        return dst
    if CJK_RE.search(text or ""):
        for ch in text:
            n = unicodedata.name(ch, "")
            if "HANGUL" in n:
                return "ko"
            if "HIRAGANA" in n or "KATAKANA" in n:
                return "ja"
        return "zh-CN"
    return "latin"


_NO_START = set("，。、！？：；）」』】〉》,.!?:;)]}%・ー…")


def wrap(text, measure, width, cjk, break_words=False):
    """Word-wrap (or character-wrap for CJK) to a pixel width. Words are only
    split when break_words is set (a word wider than the box otherwise
    overflows on its own line, which reads far better than 'D/os/e')."""
    if not text:
        return [""]
    toks = list(text) if cjk else re.findall(r"\S+\s*", text)
    lines, cur = [], ""
    for t in toks:
        trial = cur + t
        if measure(trial.rstrip()) <= width or not cur.strip():
            if (break_words and not cur.strip() and not cjk
                    and measure(t.rstrip()) > width):
                # a single word wider than the box: break it by characters
                for ch in t:
                    if cur and measure((cur + ch).rstrip()) > width:
                        lines.append(cur.rstrip())
                        cur = ch
                    else:
                        cur += ch
                continue
            cur = trial
        else:
            if cjk and t in _NO_START:            # keep punctuation on the line
                cur += t
                continue
            lines.append(cur.rstrip())
            cur = t.lstrip() if not cjk else t
    if cur.strip():
        lines.append(cur.rstrip())
    return lines or [""]


@dataclass
class Placed:
    item: Item
    lines: list
    font: object
    x: float
    y: float
    pitch: float
    w: float
    h: float
    box: tuple = field(default=(0, 0, 0, 0))


def _fit(it, script, cjk, base, lo, widths, below):
    """Largest size (base..lo) whose wrapped text fits; at each size every
    allowed width is tried before shrinking - keeping the original size reads
    better than keeping the original column width."""
    best = None
    for px in range(base, lo - 1, -1):
        f = Measure(script, px)
        for width in widths:
            lines = wrap(it.translation, f, width, cjk)
            asc, desc = f.asc, f.desc
            pitch = max(round(asc + desc), round(px * 1.28))
            if it.kind == "prose" and it.pitch:
                pitch = max(pitch, min(round(it.pitch * px / max(1, it.em)),
                                       round(px * 1.6)))
            tw = max(f(l) for l in lines)
            th = pitch * (len(lines) - 1) + asc + desc
            cand = (px, lines, f, pitch, tw, th)
            ok_w = tw * 1.02 <= width + 0.5
            if it.kind == "prose":
                if ok_w and it.y0 + th <= max(below, it.y1 + 1) + 1:
                    return cand
            elif ok_w and len(lines) == 1:
                return cand
            best = cand
    if it.kind == "line":
        # Doesn't fit on one line: wrap downward if there is room, at a
        # readable size, instead of squeezing.
        for px in range(base, lo - 1, -1):
            f = Measure(script, px)
            width = widths[-1]
            lines = wrap(it.translation, f, width, cjk)
            pitch = max(round(f.asc + f.desc), round(px * 1.28))
            th = pitch * (len(lines) - 1) + f.asc + f.desc
            tw = max(f(l) for l in lines)
            if tw * 1.02 <= width + 0.5 and it.y0 + th <= below + 1:
                return (px, lines, f, pitch, tw, th)
    return best


def layout(items, dst, scale=1.0, bounds=None, bold=False, zoom=1):
    """Decide font size, wrapping and position for each translated item.
    bounds = (W, H) of the drawable area in item coordinates. zoom > 1 is
    used by the magnifier (everything, including size limits, scales)."""
    W, H = bounds
    todo = [it for it in items if it.translation and not it.skip
            and it.translation.strip() != it.text.strip()]
    plans = []
    for it in todo:
        script = script_for(it.translation, dst)
        cjk = script in ("zh-CN", "zh-TW", "ja")
        if bold:
            script += "/b"
        base = int(max(12 * zoom, min(80 * zoom, round((it.em or it.h) * scale))))
        lo = int(max(12 * zoom, round(base * 0.8)))
        right, left = W - 4, 4
        for o in todo:
            if o is it or not (o.y0 < it.y1 and o.y1 > it.y0):
                continue
            if o.x0 > it.x1 - 2:
                right = min(right, o.x0 - 6)
            elif o.x1 < it.x0 + 2:
                left = max(left, o.x1 + 6)
        below = H - 2
        for o in todo:
            if o is not it and o.y0 >= it.y1 - 2 and o.x0 < it.x1 and o.x1 > it.x0:
                below = min(below, o.y0 - 2)
        if it.kind == "prose":
            widths = [max(it.w, 8), max(it.w, right - it.x0)]
        else:                      # may slide left, so the full gap is usable
            widths = [max(it.w, right - left)]
        plans.append([it, script, cjk, base, lo, widths, below, left, right,
                      _fit(it, script, cjk, base, lo, widths, below)])

    # Same original size -> same rendered size (menus, button rows, tables).
    groups = {}
    for pl in plans:
        if pl[0].kind == "prose" or len(pl[9][1]) == 1:
            groups.setdefault((pl[0].kind, round(pl[0].em, 1), pl[1]), []).append(pl)
    for g in groups.values():
        m = min(pl[9][0] for pl in g)
        for pl in g:
            if pl[9][0] != m and m >= pl[3] * 0.88:
                pl[9] = _fit(pl[0], pl[1], pl[2], m, m, pl[5], pl[6])

    placed = []
    for it, script, cjk, base, lo, widths, below, left, right, best in plans:
        px, lines, _m, pitch, tw, th = best
        f = font_for(script, px)
        real = max(f.getlength(l) for l in lines)
        if real > tw + 1:                  # hinting made it wider: re-wrap
            width = max(it.w, max(tw, widths[-1] if it.kind != "prose" else tw))
            lines = wrap(it.translation, f.getlength, width, cjk)
            tw = max(f.getlength(l) for l in lines)
            asc, desc = f.getmetrics()
            th = pitch * (len(lines) - 1) + asc + desc
        x = it.x0
        if it.kind == "prose" or len(lines) > 1:
            y = it.y0 - max(0, f.getmetrics()[0] - round(px * (0.9 if cjk else 0.78)))
        else:                                       # centre on the original line
            y = (it.y0 + it.y1) / 2 - th / 2
            cx = (it.x0 + it.x1) / 2
            alone = left <= 4 and right >= W - 4
            lm, rm = it.x0, W - it.x1
            centred = (alone and lm > 0.08 * W and rm > 0.08 * W
                       and abs(lm - rm) < 0.25 * (lm + rm))
            if centred:                                # subtitles, headings
                x = cx - tw / 2
            if x + tw > right:
                x = right - tw
            x = max(left, x)
        y = max(1, y)
        p = Placed(it, lines, f, x, y, pitch, tw, th)
        pad = max(2, round(px * 0.18))
        cx0 = it.cx0 if it.cx0 is not None else it.x0
        cx1 = it.cx1 if it.cx1 is not None else it.x1
        p.box = (min(cx0, x) - pad, min(it.y0, y) - pad,
                 max(cx1, x + tw) + pad, max(it.y1, y + th) + pad)
        placed.append(p)
    return placed


def render(base, items, off, dst, style="match", scale=1.0, bold=False, zoom=1):
    """Draw translations onto a copy of `base` (RGB). Items are in coordinates
    relative to `off` inside base. Returns (image, bbox of changed area)."""
    ox, oy = off
    placed = layout(items, dst, scale, bounds=(base.width - ox, base.height - oy),
                    bold=bold, zoom=zoom)
    out = base.copy()
    if not placed:
        return out, None
    over = Image.new("RGBA", out.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    d = ImageDraw.Draw(out)
    boxes = []
    hc = style == "contrast"
    for p in placed:
        it = p.item
        x0, y0, x1, y1 = p.box
        x0, x1 = x0 + ox, x1 + ox
        y0, y1 = y0 + oy, y1 + oy
        boxes.append((x0, y0, x1, y1))
        if hc:
            dark = _lum(it.bg) < 0.4
            p.bg = (32, 33, 36) if dark else (255, 253, 240)
            p.fg = (255, 255, 255) if dark else (17, 17, 17)
            d.rounded_rectangle((x0, y0, x1, y1), radius=4, fill=p.bg,
                                outline=(120, 120, 120))
        elif it.busy:
            r = max(3, round((y1 - y0) * 0.12))
            od.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=(12, 12, 12, 250))
            p.fg = (255, 255, 255)
        else:
            d.rectangle((x0, y0, x1, y1), fill=it.bg)
            p.fg = it.fg
    if any(it.busy for it in (p.item for p in placed)) and not hc:
        out = Image.alpha_composite(out.convert("RGBA"), over).convert("RGB")
        d = ImageDraw.Draw(out)
    for p in placed:
        asc = p.font.getmetrics()[0]
        for i, line in enumerate(p.lines):
            sw = max(1, p.font.size // 16) if (p.item.busy and not hc) else 0
            d.text((p.x + ox, p.y + oy + i * p.pitch + asc), line, font=p.font,
                   fill=p.fg, anchor="ls", stroke_width=sw, stroke_fill=(0, 0, 0))
    bx = (int(min(b[0] for b in boxes)), int(min(b[1] for b in boxes)),
          int(max(b[2] for b in boxes)) + 1, int(max(b[3] for b in boxes)) + 1)
    return out, bx


_ZOOM_FIELDS = ("x0", "y0", "x1", "y1", "h", "pitch", "em", "cx0", "cx1", "iy0", "iy1")


def render_zoom(base, items, off, dst, style, scale, bold, z, box):
    """Sharp magnified render of `box` (in base coordinates): the background is
    enlarged, but the translated text is drawn fresh at z times the size."""
    import dataclasses
    x0, y0, x1, y1 = box
    big = base.crop(box).resize(((x1 - x0) * z, (y1 - y0) * z), Image.BICUBIC)
    zitems = []
    for it in items:
        ch = {f: (getattr(it, f) * z if getattr(it, f) is not None else None)
              for f in _ZOOM_FIELDS}
        zitems.append(dataclasses.replace(it, **ch))
    out, _ = render(big, zitems, ((off[0] - x0) * z, (off[1] - y0) * z), dst,
                    style, scale, bold, zoom=z)
    return out


def plain_text(items, use_translation=True):
    """Readable text version of the capture (for copy / card view)."""
    out, last = [], None
    for it in items:
        t = (it.translation if use_translation and it.translation else it.text)
        if last is not None:
            same_row = abs(it.y0 - last.y0) < 0.6 * max(it.h, last.h)
            gap = it.y0 - last.y1
            out.append("   " if same_row else ("\n\n" if gap > 1.2 * it.h else "\n"))
        out.append(t)
        last = it
    return "".join(out).strip()
