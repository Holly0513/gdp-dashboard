"""hand_write：手繪紙筆試算風（主力招牌版型），1080x1920。

【輸入】
  場景檔 scenes.json：一幕一個 dict（版面文字 + actions 動作清單，見 hand_write_scene_example.json）
  逐字時間軸 words.json：[{"w": "租房", "s": 0.8, "e": 1.2}, ...]（秒；s=開始、e=結束，可為詞或字）
【功能】
  動作 type：strike 紅筆劃掉｜highlight 金色螢光筆｜underline 底線｜icon 手繪圖示
            question…等圖示（house/moneybag/scale/arrow_down/arrow_up/check/question）
            reveal 筆刷遮罩揭露底圖｜tap 敲黑板點重點（波紋／手繪紅圈）｜show 文字淡入
  mode：draw 手握筆貼著筆畫末端｜point 筆尖輕敲兩下（tap 專用）｜auto_ink 不出現手，墨水自己長出來
  trigger：旁白關鍵字，念到那一刻才開始；未指定且沒有 at 時預設場景 0.2 秒
【用法】
  python3 templates/hand_write.py                # 跑範例，輸出 previews/hand_write_modes_overview.png
  python3 templates/hand_write.py --mp4          # 另輸出範例幕 A 的 mp4（540x960，示意用）
程式內：render_frame(scene, t, words) → PIL Image；render_scene_frames(...) 可逐幀輸出。
"""
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
import random

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_previews import (GOLD, NAVY, OUT, ROOT, W, H, font, logo,  # noqa: E402
                             subtitle, text_w)

HERE = Path(__file__).resolve().parent
PAPER = (233, 227, 214)
RED = (200, 50, 45)
GRAY_BLUE = (92, 119, 153)
HAND_TIP = (6, 8)          # hand_pen.png 內筆尖位置（原圖像素；正上方俯視、筆尖在左上）
HAND_SCALE = 0.7
DEFAULT_START = 0.2        # 未指定 trigger / at 時，動作在該幕 0.2 秒開始
GAP_STAY = 1.0             # 兩個手動作間隔小於此秒數：手直接移過去；否則先退場再入場


# ======================= 基本工具 =======================
def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (lerp(p[0], q[0], t), lerp(p[1], q[1], t))


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def catmull(pts, n=10):
    """Catmull-Rom 平滑曲線取樣。"""
    if len(pts) < 3:
        return list(pts)
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t +
                                    (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t +
                                    (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def arc(cx, cy, rx, ry, a0, a1, n=24):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def wobble(pts, amp=1.6, seed=3):
    """手繪微抖動（固定種子，每幀一致）。"""
    out = []
    for i, (x, y) in enumerate(pts):
        out.append((x + amp * math.sin(i * 1.7 + seed), y + amp * math.cos(i * 1.3 + seed * 2)))
    return out


# ======================= 一筆一畫的軌跡 =======================
class Trace:
    """多筆畫軌跡：at(p) → (已畫出的折線們, 筆尖位置)。筆畫之間的移動(jump)也佔時間，手才不會瞬移。"""

    def __init__(self, strokes):
        self.strokes = [s for s in strokes if len(s) >= 2]
        self.items = []
        for si, s in enumerate(self.strokes):
            if si:
                a, b = self.strokes[si - 1][-1], s[0]
                self.items.append(("jump", a, b, math.dist(a, b) * 0.3))
            for a, b in zip(s, s[1:]):
                self.items.append(("draw", a, b, math.dist(a, b)))
        self.total = sum(i[3] for i in self.items) or 1.0
        self.start = self.strokes[0][0]

    def at(self, p):
        run = clamp01(p) * self.total
        drawn, cur, tip = [], None, self.start
        for kind, a, b, w in self.items:
            if run <= 0:
                break
            f = min(1.0, run / w) if w else 1.0
            pt = lerp2(a, b, f)
            if kind == "draw":
                if cur is None:
                    cur = [a]
                    drawn.append(cur)
                cur.append(pt)
            else:
                cur = None
            tip = pt
            run -= w
        return drawn, tip


def line_trace(p, q, bow=0.0):
    pts = [p, q] if not bow else catmull([p, lerp2(p, q, 0.5)[:1] + (lerp2(p, q, 0.5)[1] + bow,), q], 8)
    return Trace([wobble(pts, 1.0)])


def serpentine(box, rows):
    """左右來回刷動的路徑（筆刷遮罩用）。"""
    x0, y0, x1, y1 = box
    hh = (y1 - y0) / rows
    pts = []
    for r in range(rows):
        yy = y0 + hh * (r + 0.5)
        a, b = (x0 - 30, x1 + 30) if r % 2 == 0 else (x1 + 30, x0 - 30)
        pts += [(a, yy), (b, yy)]
    # 以單一長折線表示（轉彎段自然連續，手不會瞬移）
    return Trace([pts]), hh


# ======================= 手繪圖示庫（零成本，正規化 0~1 座標） =======================
def _icons():
    I = {}
    I["house"] = dict(
        strokes=[[(0.0, 0.46), (0.5, 0.0), (1.0, 0.46)],
                 [(0.12, 0.4), (0.12, 1.0), (0.88, 1.0), (0.88, 0.4)],
                 [(0.42, 1.0), (0.42, 0.68), (0.6, 0.68), (0.6, 1.0)]],
        fills=[(0, [(0.0, 0.46), (0.5, 0.0), (1.0, 0.46)], GOLD, 140)], aspect=1.0)
    I["moneybag"] = dict(
        strokes=[catmull([(0.38, 0.16), (0.2, 0.42), (0.1, 0.7), (0.22, 0.92), (0.5, 0.98),
                          (0.78, 0.92), (0.9, 0.7), (0.8, 0.42), (0.62, 0.16)], 8),
                 catmull([(0.38, 0.16), (0.3, 0.02), (0.5, 0.09), (0.7, 0.02), (0.62, 0.16)], 8),
                 [(0.36, 0.17), (0.64, 0.17)],
                 [(0.5, 0.42), (0.5, 0.88)],
                 catmull([(0.62, 0.52), (0.52, 0.46), (0.4, 0.52), (0.4, 0.6), (0.5, 0.66),
                          (0.62, 0.72), (0.62, 0.8), (0.5, 0.86), (0.38, 0.8)], 8)],
        fills=[(0, catmull([(0.38, 0.16), (0.2, 0.42), (0.1, 0.7), (0.22, 0.92), (0.5, 0.98),
                            (0.78, 0.92), (0.9, 0.7), (0.8, 0.42), (0.62, 0.16)], 8), GOLD, 120)], aspect=1.0)
    I["scale"] = dict(
        strokes=[[(0.5, 0.06), (0.5, 0.94)], [(0.28, 0.96), (0.72, 0.96)],
                 [(0.08, 0.3), (0.92, 0.18)],
                 [(0.08, 0.3), (0.0, 0.62)], [(0.08, 0.3), (0.22, 0.62)],
                 catmull([(-0.02, 0.62), (0.11, 0.75), (0.24, 0.62)], 8),
                 [(0.92, 0.18), (0.78, 0.5)], [(0.92, 0.18), (1.0, 0.5)],
                 catmull([(0.76, 0.5), (0.89, 0.63), (1.02, 0.5)], 8)], fills=[], aspect=1.0)
    I["arrow_down"] = dict(
        strokes=[[(0.04, 0.1), (0.32, 0.46), (0.5, 0.3), (0.9, 0.84)], [(0.62, 0.86), (0.9, 0.86), (0.9, 0.56)]],
        fills=[], aspect=1.0)
    I["arrow_up"] = dict(
        strokes=[[(0.04, 0.9), (0.32, 0.54), (0.5, 0.7), (0.9, 0.16)], [(0.62, 0.14), (0.9, 0.14), (0.9, 0.44)]],
        fills=[], aspect=1.0)
    I["check"] = dict(strokes=[[(0.08, 0.55), (0.38, 0.88), (0.94, 0.12)]], fills=[], aspect=1.0)
    I["question"] = dict(
        strokes=[catmull([(0.24, 0.3), (0.3, 0.1), (0.55, 0.02), (0.78, 0.15), (0.75, 0.36), (0.5, 0.52), (0.5, 0.68)], 8),
                 arc(0.5, 0.92, 0.045, 0.045, 0, 360, 10)], fills=[], aspect=0.75)
    return I


ICONS = _icons()
ICON_COLOR = {"question": RED}


def icon_trace(name, box):
    spec = ICONS[name]
    x0, y0, bw, bh = box
    strokes = [wobble([(x0 + px * bw, y0 + py * bh) for px, py in s], 1.4, seed=i + 1)
               for i, s in enumerate(spec["strokes"])]
    fills = [(si, [(x0 + px * bw, y0 + py * bh) for px, py in poly], col, a) for si, poly, col, a in spec["fills"]]
    return Trace(strokes), fills


# ======================= 紙張底 / 版面 =======================
@lru_cache(maxsize=1)
def _paper_base():
    rnd = random.Random(7)
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    fib = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fib)
    for _ in range(1400):                       # 微細紙纖維
        x, y = rnd.randrange(W), rnd.randrange(H)
        a = rnd.uniform(0, math.tau)
        l = rnd.randint(6, 22)
        fd.line([(x, y), (x + l * math.cos(a), y + l * math.sin(a))], fill=(150, 135, 110, rnd.randint(14, 30)), width=1)
    img.alpha_composite(fib)
    dd = ImageDraw.Draw(img)
    for x in range(30, W, 40):                  # 淡點陣格
        for y in range(30, H, 40):
            dd.point((x, y), fill=(190, 178, 160, 255))
    return img


def paper():
    return _paper_base().copy()


def header(img, hd):
    d = ImageDraw.Draw(img)
    d.text((80, 96), hd.get("kicker", "FINANCIAL CHECK"), font=font(28, True), fill=GRAY_BLUE)
    d.text((80, 150), hd.get("title", ""), font=font(104, True), fill=NAVY)
    d.text((80, 292), hd.get("note", "試算示意｜非投資建議"), font=font(26), fill=(92, 105, 125))
    x = 80
    for i, label in enumerate(hd.get("steps", []), 1):
        f = font(30, True)
        w = int(text_w(d, label, f)) + 44
        if i == hd.get("active", 1):
            d.rounded_rectangle([x, 350, x + w, 410], radius=10, fill=NAVY)
            d.text((x + w / 2, 380), label, font=f, fill=(255, 255, 255), anchor="mm")
        else:
            d.rounded_rectangle([x, 350, x + w, 410], radius=10, outline=GRAY_BLUE, width=2)
            d.text((x + w / 2, 380), label, font=f, fill=GRAY_BLUE, anchor="mm")
        x += w + 16


# ======================= 逐字時間軸 / 關鍵字觸發 =======================
def load_words(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _chars(words):
    out = []
    for w in words:
        t = w["w"]
        s, e = w["s"], w.get("e", w["s"])
        for i, ch in enumerate(t):
            out.append((ch, lerp(s, e, i / max(1, len(t)))))
    return out


def find_keyword(words, kw, nth=1):
    """回傳關鍵字第 nth 次出現、第一個字被念到的秒數；找不到回傳 None。"""
    ch = _chars(words)
    full = "".join(c for c, _ in ch)
    idx = -1
    for _ in range(nth):
        idx = full.find(kw, idx + 1)
        if idx < 0:
            return None
    return ch[idx][1]


def resolve_start(act, words, t0):
    """動作開始秒數（場景內時間）。優先 trigger → at → 預設 0.2s。"""
    trig = act.get("trigger")
    if trig:
        kw, nth, off = (trig, 1, 0.0) if isinstance(trig, str) else (trig["kw"], trig.get("nth", 1), trig.get("offset", 0.0))
        t = find_keyword(words, kw, nth)
        if t is not None:
            return t - t0 + off
        print(f"[hand_write] 警告：時間軸找不到觸發關鍵字「{kw}」，改用預設 {DEFAULT_START}s（動作 {act.get('id')}）")
    if "at" in act:
        return float(act["at"])
    return DEFAULT_START


# ======================= 動作 → 幾何 =======================
def text_box(scene, tid):
    for tx in scene.get("texts", []):
        if tx["id"] == tid:
            d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
            f = font(tx.get("size", 56), tx.get("bold", True))
            return d.textbbox(tuple(tx["xy"]), tx["text"], font=f, anchor=tx.get("anchor", "la"))
    raise KeyError(f"找不到文字 id：{tid}")


class Act:
    """把一個動作攤成：開始/結束秒數、模式、繪製函式、手的筆尖函式。"""

    def __init__(self, scene, a, words, t0):
        self.a = a
        self.type = a["type"]
        self.id = a.get("id", self.type)
        self.start = resolve_start(a, words, t0)
        dflt = {"tap": "point", "show": "auto_ink", "sticky": "auto_ink", "photo_drop": "auto_ink"}.get(self.type, "draw")
        self.mode = a.get("mode", dflt)
        if self.type == "tap":
            self.mode = a.get("mode", "point")
        self.dur = float(a.get("dur", self._default_dur()))
        self.end = self.start + self.dur
        self.color = tuple(a.get("color", [])) or None
        self._build(scene)

    def _default_dur(self):
        return {"strike": 1.0, "highlight": 1.1, "underline": 0.8, "icon": 1.8, "reveal": 2.4,
                "tap": 1.3 if self.a.get("style", "ripple") == "ripple" else 2.2, "show": 0.3,
                "sticky": 0.5, "photo_drop": 0.55}[self.type]

    @property
    def hand(self):
        return self.mode in ("draw", "point") and self.type != "show"

    def _build(self, scene):
        a, t = self.a, self.type
        self.trace = None
        self.fills = []
        if t in ("strike", "highlight", "underline"):
            b = text_box(scene, a["target"])
            h = b[3] - b[1]
            if t == "strike":
                y = (b[1] + b[3]) / 2
                self.trace = Trace([wobble([(b[0] - 18, y + 6), (b[2] + 18, y - 6)], 0.6)])
                self.width, self.alpha, self.col = 14, 170, self.color or RED
            elif t == "highlight":
                y = b[1] + h * 0.74            # 螢光筆落在文字中下半部
                self.trace = Trace([[(b[0] - 10, y), (b[2] + 10, y)]])
                self.width, self.alpha, self.col = int(h * 0.5), 150, self.color or GOLD
            else:
                y = b[3] + 10
                self.trace = Trace([wobble([(b[0], y), (b[2], y - 2)], 0.6)])
                self.width, self.alpha, self.col = 8, 255, self.color or GOLD
        elif t == "icon":
            box = a["box"]
            self.trace, self.fills = icon_trace(a["icon"], box)
            self.width, self.alpha = a.get("width", 7), 255
            self.col = self.color or ICON_COLOR.get(a["icon"], NAVY)
        elif t == "reveal":
            self.box = tuple(a["box"])
            self.trace, self.hh = serpentine(self.box, a.get("rows", 6))
            self.img = Image.open(ROOT / a["image"]).convert("RGBA") if a.get("image") else None
        elif t == "sticky":
            self.card = make_sticky(a)
        elif t == "photo_drop":
            self.card = make_photo(a)
        elif t == "tap":
            b = text_box(scene, a["target"]) if "target" in a else tuple(a["box"])
            self.tb = b
            w, h = b[2] - b[0], b[3] - b[1]
            self.pt = (b[0] + w * 0.78, b[1] + h * 0.72)      # 筆尖落點：目標偏右下，不遮到字
            self.style = a.get("style", "ripple")
            self.tap_times = [0.45, 0.75]
            if self.style in ("circle", "both"):
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                rx, ry = w / 2 + 34, h / 2 + 24
                self.circle = Trace([wobble(arc(cx, cy, rx, ry, -120, 260, 40), 2.0)])
                self.circ_start = 1.0
            else:
                self.circle = None

    # ----- 進度 -----
    def p(self, t):
        return clamp01((t - self.start) / self.dur) if self.dur else 1.0

    def tip(self, t):
        """手的筆尖在時間 t 的位置（只在 start..end 有意義）。"""
        if self.type == "tap":
            rel = t - self.start
            if self.circle is not None and rel >= self.circ_start:
                return self.circle.at(clamp01((rel - self.circ_start) / (self.dur - self.circ_start)))[1]
            appr = ease(rel / 0.4)
            pos = lerp2((self.pt[0] + 90, self.pt[1] + 110), self.pt, appr)
            dip = 0.0
            for tt in self.tap_times:                      # 輕敲兩下 Tap-Tap
                x = rel - tt
                if 0 <= x <= 0.2:
                    dip = max(dip, math.sin(math.pi * x / 0.2))
            return (pos[0], pos[1] + 16 * dip)
        if self.type == "reveal":
            return self.trace.at(self.p(t))[1]
        return self.trace.at(self.p(t))[1]

    def tip0(self):
        return (self.pt[0] + 90, self.pt[1] + 110) if self.type == "tap" else self.trace.start


# ======================= 手 =======================
@lru_cache(maxsize=1)
def _hand_img():
    p = ROOT / "assets/hand_pen.png"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    return im.resize((int(im.width * HAND_SCALE), int(im.height * HAND_SCALE)), Image.LANCZOS)


def offscreen(p):
    return (W + 70, p[1] + 90)


def hand_tip(acts, t):
    """整個場景在時間 t 的筆尖位置；None＝手不在畫面。手只跟著 draw/point 動作走。"""
    hs = sorted([a for a in acts if a.hand], key=lambda a: a.start)
    if not hs:
        return None
    first = hs[0]
    if t < first.start - 0.45:
        return None
    if t < first.start:
        return lerp2(offscreen(first.tip0()), first.tip0(), ease((t - (first.start - 0.45)) / 0.45))
    for i, a in enumerate(hs):
        if a.start <= t <= a.end:
            return a.tip(t)
        nxt = hs[i + 1] if i + 1 < len(hs) else None
        endp = a.tip(a.end)
        if nxt is None or nxt.start - a.end >= GAP_STAY:
            if a.end < t <= a.end + 0.45:                  # 畫完自然退場（往右滑出）
                return lerp2(endp, offscreen(endp), ease((t - a.end - 0.05) / 0.4))
            if nxt is None:
                return None
            if t < nxt.start - 0.45:
                return None
            if t < nxt.start:
                return lerp2(offscreen(nxt.tip0()), nxt.tip0(), ease((t - (nxt.start - 0.45)) / 0.45))
        elif a.end < t < nxt.start:                        # 手直接移到下一個動作起點
            return lerp2(endp, nxt.tip0(), ease((t - a.end) / (nxt.start - a.end)))
    return None


def put_hand(img, tip_xy):
    im = _hand_img()
    if im is None:
        return
    tx, ty = HAND_TIP[0] * HAND_SCALE, HAND_TIP[1] * HAND_SCALE
    x, y = int(tip_xy[0] - tx), int(tip_xy[1] - ty)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 60), (x + 14, y + 22), im.getchannel("A"))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(im, (x, y))


# ======================= 繪製 =======================
def _stroke_layer(polys, color, width, alpha):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for pts in polys:
        if len(pts) >= 2:
            d.line(pts, fill=color + (255,), width=width, joint="curve")
        r = width / 2
        for p in (pts[0], pts[-1]):
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=color + (255,))
    if alpha < 255:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha / 255)))
    return lay


def draw_text(img, tx, alpha=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(tuple(tx["xy"]), tx["text"], font=font(tx.get("size", 56), tx.get("bold", True)),
                             fill=tuple(tx.get("color", NAVY)) + (255,), anchor=tx.get("anchor", "la"))
    if alpha < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay)


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def make_sticky(a):
    """便利貼：暖琥珀金(#F9E8B2)或米白方格，頂部深色膠帶條，深海軍藍粗體字。回傳 RGBA 卡片（含膠帶外擴）。"""
    x, y, w, h = a["box"]
    style = a.get("style", "amber")
    base = (249, 232, 178) if style == "amber" else (250, 246, 235)
    pad = 24
    card = Image.new("RGBA", (w, h + pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    # 紙面：上淺下略深的微漸層
    for yy in range(h):
        k = yy / h
        c = tuple(int(v - 10 * k) for v in base)
        d.line([(0, pad + yy), (w, pad + yy)], fill=c + (255,))
    if style == "grid":
        for gx in range(0, w, 30):
            d.line([(gx, pad), (gx, pad + h)], fill=(214, 205, 186, 150), width=1)
        for gy in range(0, h, 30):
            d.line([(0, pad + gy), (w, pad + gy)], fill=(214, 205, 186, 150), width=1)
    # 頂部膠帶條（半透明、比紙面深）
    tw = int(w * 0.3)
    d.rectangle([(w - tw) // 2, 0, (w + tw) // 2, 40], fill=(196, 170, 108, 190))
    # 文字（深海軍藍粗體，可多行，置中）
    lines = a["text"] if isinstance(a["text"], list) else str(a["text"]).split("\n")
    f = font(a.get("size", 64), True)
    lh = int(a.get("size", 64) * 1.35)
    ty = pad + (h - lh * len(lines)) / 2 + lh / 2 + 8
    for i, ln in enumerate(lines):
        d.text((w / 2, ty + i * lh), ln, font=f, fill=NAVY + (255,), anchor="mm")
    return card


def make_photo(a):
    """雜誌照片拍貼：24px 圓角 + 2px 細邊框（預設深藍）。"""
    x, y, w, h = a["box"]
    pic = Image.open(ROOT / a["image"]).convert("RGBA").resize((w, h), Image.LANCZOS)
    return _rounded_framed(pic, a.get("radius", 24), tuple(a.get("border_color", NAVY)), a.get("border_w", 2))


def paste_card(img, card, box, p, angle, fade_out=1.0):
    """卡片 ease_out 貼上：由上方略放大、略多傾斜、陰影較遠 → 落定（縮到 1.0、微傾角、陰影貼近）。"""
    x, y, w, h = box
    e = ease_out(p)
    sc = lerp(1.14, 1.0, e)
    ang = lerp(angle + 4.0, angle, e)
    dy = lerp(-46, 0, e)
    alpha = clamp01(p * 3) * fade_out
    c = card.resize((int(card.width * sc), int(card.height * sc)), Image.LANCZOS).rotate(ang, resample=Image.BICUBIC, expand=True)
    cx = x + w / 2
    cy = y + (card.height - (0 if card.height == h else 24)) / 2 + dy      # 便利貼含 24px 膠帶外擴
    pos = (int(cx - c.width / 2), int(cy - c.height / 2))
    off = lerp(26, 8, e)                                                  # 陰影：落下時較遠、貼上時貼近
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste((20, 25, 40, int(95 * alpha)), (pos[0] + 4, pos[1] + int(off)), c.getchannel("A"))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(lerp(16, 9, e))))
    if alpha < 1:
        c.putalpha(c.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(c, pos)


def _rounded_framed(pic, r, color, bw):
    """底圖加圓角（預設 24px）與細邊框（預設 2px 深藍）；4 倍超取樣讓圓角邊緣平滑。"""
    w, h = pic.size
    S = 4
    m = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=r * S, fill=255)
    m = m.resize((w, h), Image.LANCZOS)
    ring = Image.new("L", (w * S, h * S), 0)
    ImageDraw.Draw(ring).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=r * S, outline=255, width=bw * S)
    ring = ring.resize((w, h), Image.LANCZOS)
    out = pic.copy()
    out.paste(Image.new("RGBA", (w, h), color + (255,)), (0, 0), ring)
    out.putalpha(ImageChops_multiply(out.getchannel("A"), m))
    return out


def render_frame(scene, t, words, with_chrome=True):
    """渲染某一幕在場景時間 t（秒）的畫面。"""
    t0 = scene.get("t0", 0.0)
    acts = [Act(scene, a, words, t0) for a in scene.get("actions", [])]
    shows = {a.a["target"]: a for a in acts if a.type == "show"}
    img = paper()
    header(img, scene.get("header", {}))

    # 1) 揭露底圖 / 螢光筆（在文字下層）
    for a in acts:
        if a.type == "reveal" and a.p(t) > 0 and a.img is not None:
            x0, y0, x1, y1 = a.box
            pic = a.img.resize((x1 - x0, y1 - y0), Image.LANCZOS)
            pic = _rounded_framed(pic, a.a.get("radius", 24), tuple(a.a.get("border_color", NAVY)), a.a.get("border_w", 2))
            polys, _ = a.trace.at(a.p(t))
            m = _stroke_layer(polys, (255, 255, 255), int(a.hh * 1.25), 255).getchannel("A").filter(ImageFilter.GaussianBlur(6))
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            full.paste(pic, (x0, y0))
            full.putalpha(ImageChops_multiply(full.getchannel("A"), m))
            img.alpha_composite(full)
    for a in acts:
        if a.type == "highlight" and a.p(t) > 0:
            img.alpha_composite(_stroke_layer(a.trace.at(a.p(t))[0], a.col, a.width, a.alpha))
    # 2) 文字（可由 show 動作淡入）
    for tx in scene.get("texts", []):
        s = shows.get(tx["id"])
        if s is None:
            draw_text(img, tx)
        else:
            al = clamp01((t - s.start) / s.dur)
            if al > 0:
                draw_text(img, tx, al)
    # 3) 筆畫 / 圖示 / 圈 / 波紋（在文字上層）
    for a in acts:
        p = a.p(t)
        if p <= 0 and t < a.start:
            continue
        if a.type in ("strike", "underline"):
            img.alpha_composite(_stroke_layer(a.trace.at(p)[0], a.col, a.width, a.alpha))
        elif a.type == "icon":
            for si, poly, col, alpha in a.fills:
                fa = clamp01((p - 0.45) * 6) if si == 0 else 1.0
                if fa > 0 and p >= 0.3:
                    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    ImageDraw.Draw(lay).polygon(poly, fill=col + (int(alpha * fa),))
                    img.alpha_composite(lay)
            img.alpha_composite(_stroke_layer(a.trace.at(p)[0], a.col, a.width, a.alpha))
        elif a.type == "tap":
            rel = t - a.start
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            if a.style in ("ripple", "both"):
                for tt in a.tap_times:
                    age = (rel - tt - 0.1) / 0.7
                    if 0 <= age <= 1:                                 # 金色小波紋
                        r = 18 + 110 * age
                        d.ellipse([a.pt[0] - r, a.pt[1] - r, a.pt[0] + r, a.pt[1] + r],
                                  outline=GOLD + (int(230 * (1 - age)),), width=7)
            img.alpha_composite(lay)
            if a.circle is not None and rel >= a.circ_start:             # 手繪紅圈框住重點
                cp = clamp01((rel - a.circ_start) / (a.dur - a.circ_start))
                img.alpha_composite(_stroke_layer(a.circle.at(cp)[0], a.color or RED, 7, 255))
    # 3.5) 便利貼 / 照片拍貼（貼在舞台最上層，可覆蓋舊重點；手在它們之上）
    for a in acts:
        if a.type in ("sticky", "photo_drop") and t >= a.start:
            until = a.a.get("until")
            fo = 1.0 if until is None else clamp01(1 - (t - until) / 0.25)
            if fo > 0:
                paste_card(img, a.card, a.a["box"], a.p(t), a.a.get("angle", 1.5 if a.type == "sticky" else -1.0), fo)
    # 4) 字幕 / logo / 手
    if with_chrome:
        sub = scene.get("subtitle")
        if sub:
            subtitle(img, sub, 1560, color=NAVY, shadow=False)
        logo(img, color=NAVY)
    tip = hand_tip(acts, t)
    if tip is not None:
        put_hand(img, tip)
    return img.convert("RGB")


def ImageChops_multiply(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


def scene_duration(scene):
    return scene.get("duration", 10.0)


def render_mp4(scene, words, out_path, fps=24, size=(540, 960)):
    n = int(scene_duration(scene) * fps)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-c:v", "libx264", str(out_path)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        pr.stdin.write(render_frame(scene, i / fps, words).resize(size, Image.LANCZOS).tobytes())
    pr.stdin.close()
    pr.wait()


# ======================= 範例 / 總覽 =======================
def load_example():
    scenes = json.loads((HERE / "hand_write_scene_example.json").read_text(encoding="utf-8"))["scenes"]
    words = load_words(HERE / "hand_write_words_example.json")
    return scenes, words


def main():
    scenes, words = load_example()
    A, B, C, D = scenes
    shots = [(A, 2.2, "A1 draw：紅筆劃掉"), (A, 6.6, "A2 draw：金色螢光筆"), (A, 9.6, "A3 draw：畫房子"),
             (A, 12.0, "A4 point：敲兩下＋波紋"), (A, 13.1, "A5 point：手繪紅圈"),
             (B, 6.5, "B auto_ink：無手圖示庫"), (C, 1.5, "C photo_drop：照片拍貼"), (D, 3.5, "D sticky：便利貼＋拍貼＋點重點")]
    frames = []
    for sc, t, label in shots:
        f = render_frame(sc, t, words)
        f.save(OUT / f"hand_write_{label.split()[0]}.png")
        frames.append(f)
    tw, th = 360, 640
    cols = 4
    rows = math.ceil(len(frames) / cols)
    sheet = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + 50) + 10), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, (f, (_, _, label)) in enumerate(zip(frames, shots)):
        x, y = 10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 50)
        sheet.paste(f.resize((tw, th), Image.LANCZOS), (x, y + 36))
        d.text((x, y + 4), label, font=font(22, True), fill=(255, 255, 255))
    sheet.save(OUT / "hand_write_modes_overview.png")
    print("saved", OUT / "hand_write_modes_overview.png")
    if "--mp4" in sys.argv:
        render_mp4(D, words, OUT / "hand_write_sticky_test.mp4")
        render_mp4(A, words, OUT / "hand_write_sceneA.mp4")
        print("saved", OUT / "hand_write_sceneA.mp4")


if __name__ == "__main__":
    main()
