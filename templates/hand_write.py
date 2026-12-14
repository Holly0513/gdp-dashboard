"""hand_write：手繪紙筆試算風（主力招牌版型），1080x1920。

用法：python3 templates/hand_write.py
輸出：previews/hand_write_overview.png（4 格動態步驟總覽）、previews/hand_write_step{1-4}.png

動態邏輯：每個元素（紅線劃掉、？、金色螢光筆、房子線條）都用「進度 0~1」描述，
筆尖座標 = 該元素軌跡在該進度的末端，手以筆尖對齊該點；畫完後手往右滑出畫面。
實際影片時，只要把進度從 0 逐格推到 1 即可輸出每一幀。

素材：assets/hand_pen.png（筆尖在左上角、正上方俯視，座標見 HAND_TIP，為原圖像素）。
"""
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_previews import (BEIGE, GOLD, NAVY, OUT, ROOT, W, H, font, logo,  # noqa: E402
                             subtitle, text_w)

PAPER = (233, 227, 214)
RED = (200, 50, 45)
HAND_TIP = (6, 8)         # hand_pen.png 內筆尖位置（原圖像素，左上角）
HAND_SCALE = 0.7


# ---------- 紙張底 ----------
def paper():
    rnd = random.Random(7)
    img = Image.new("RGBA", (W, H), PAPER + (255,))
    fib = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fib)
    for _ in range(1400):                       # 微細紙纖維
        x, y = rnd.randrange(W), rnd.randrange(H)
        a = rnd.uniform(0, math.tau)
        l = rnd.randint(6, 22)
        fd.line([(x, y), (x + l * math.cos(a), y + l * math.sin(a))],
                fill=(150, 135, 110, rnd.randint(14, 30)), width=1)
    img.alpha_composite(fib)
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for x in range(30, W, 40):                  # 淡點陣格
        for y in range(30, H, 40):
            dd.point((x, y), fill=(120, 105, 85, 40))
    img.alpha_composite(dots)
    return img


# ---------- 固定版面 ----------
def header(img, step):
    d = ImageDraw.Draw(img)
    d.text((80, 96), "FINANCIAL CHECK  ·  租房 vs 買房 試算", font=font(28, True), fill=(92, 119, 153))
    d.text((80, 150), "租房還是買房　誰贏", font=font(104, True), fill=NAVY)
    d.text((80, 292), "試算示意｜自住、貸款八成、利率 2.3%｜非投資建議", font=font(26), fill=(92, 105, 125))
    x = 80
    for i, label in enumerate(["01 迷思", "02 算到底", "03 結論"], 1):
        f = font(30, True)
        w = int(text_w(d, label, f)) + 44
        if i == step:
            d.rounded_rectangle([x, 350, x + w, 410], radius=10, fill=NAVY)
            d.text((x + w / 2, 380), label, font=f, fill=(255, 255, 255), anchor="mm")
        else:
            d.rounded_rectangle([x, 350, x + w, 410], radius=10, outline=(92, 119, 153), width=2)
            d.text((x + w / 2, 380), label, font=f, fill=(92, 119, 153), anchor="mm")
        x += w + 16


MYTH = "「租房是在幫房東繳房貸」"
MYTH_XY = (120, 540)          # 左上角
TRUTH = "其實是房東在幫你繳"
TRUTH_XY = (170, 740)


def lerp(a, b, t):
    return a + (b - a) * t


def partial_polyline(pts, p):
    """回傳 pts 折線走到進度 p 的點列與末端。"""
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total, run, out = sum(segs), p * sum(segs), [pts[0]]
    for i, s in enumerate(segs):
        if run >= s:
            out.append(pts[i + 1]); run -= s
        else:
            t = run / s if s else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)))
            break
    return out, out[-1]


def brush(layer, pts, color, width):
    d = ImageDraw.Draw(layer)
    d.line(pts, fill=color, width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=color)


def myth_geom():
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    f = font(54, True)
    w = text_w(d, MYTH, f)
    return f, w


def stage(img, s_strike, s_q, s_hl, s_house):
    """畫試算舞台；回傳目前筆尖位置（無則 None）。"""
    d = ImageDraw.Draw(img)
    f, mw = myth_geom()
    x0, y0 = MYTH_XY
    d.text((x0, y0), MYTH, font=f, fill=NAVY)
    tip = None
    # 1) 紅色半透明筆刷劃掉
    if s_strike > 0:
        ly = y0 + 40
        pts, tip = partial_polyline([(x0 - 20, ly + 6), (x0 + mw + 20, ly - 6)], s_strike)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        brush(lay, pts, RED + (170,), 14)
        img.alpha_composite(lay)
    # 手寫紅問號
    if s_q > 0:
        qf = font(110, True)
        qx, qy = int(x0 + mw + 40), int(y0 - 40)
        q = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
        ImageDraw.Draw(q).text((20, 0), "？", font=qf, fill=RED + (255,))
        q = q.rotate(-8, resample=Image.BICUBIC)
        a = q.getchannel("A").point(lambda v: int(v * min(1, s_q)))
        q.putalpha(a)
        img.alpha_composite(q, (min(qx, W - 190), qy))
    # 2) 結論 + 琥珀金螢光筆
    if s_strike >= 1:
        tf = font(76, True)
        tx, ty = TRUTH_XY
        tw = text_w(d, TRUTH, tf)
        if s_hl > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            hx1 = tx - 14 + (tw + 28) * s_hl
            ld.rounded_rectangle([tx - 14, ty + 40, hx1, ty + 112], radius=10, fill=GOLD + (150,))
            img.alpha_composite(lay)
            tip = (hx1, ty + 76)
        d.text((tx, ty), TRUTH, font=tf, fill=NAVY)
        d.line([(tx - 14, ty + 126), (tx + tw + 14, ty + 126)], fill=NAVY, width=3)
    # 3) 手繪房子 + 大數字
    if s_house > 0:
        hx, hy = 330, 1290                     # 房子左下
        path = [(hx, hy - 160), (hx + 190, hy - 290), (hx + 380, hy - 160),   # 屋頂
                (hx + 340, hy - 160), (hx + 340, hy), (hx + 40, hy), (hx + 40, hy - 160)]  # 牆
        pts, tip = partial_polyline(path, min(1, s_house))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        brush(lay, pts, NAVY + (255,), 7)
        img.alpha_composite(lay)
        if s_house >= 1:
            ImageDraw.Draw(img).polygon(path[:3], fill=(232, 130, 120, 120))
            ImageDraw.Draw(img).line(path[:3], fill=NAVY, width=7)
            nf = font(120, True)
            ImageDraw.Draw(img).text((W / 2, 1330), "NT$ 2,000 萬", font=nf, fill=NAVY, anchor="ma")
    return tip


# ---------- 手 ----------
def hand_layer():
    p = ROOT / "assets/hand_pen.png"
    if not p.exists():
        return None, HAND_TIP
    im = Image.open(p).convert("RGBA")
    im = im.resize((int(im.width * HAND_SCALE), int(im.height * HAND_SCALE)), Image.LANCZOS)
    tip = (HAND_TIP[0] * HAND_SCALE, HAND_TIP[1] * HAND_SCALE)
    return im, tip


def put_hand(img, tip_xy, slide_out=0.0):
    im, tip = hand_layer()
    if im is None:
        return
    x = int(tip_xy[0] - tip[0] + slide_out * (W - tip_xy[0] + 40))
    y = int(tip_xy[1] - tip[1])
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 60), (x + 14, y + 22), im.getchannel("A"))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(im, (x, y))


# ---------- 組裝 ----------
def frame(step, s_strike=0, s_q=0, s_hl=0, s_house=0, hand=True, slide_out=0.0, idx=None):
    img = paper()
    header(img, step)
    tip = stage(img, s_strike, s_q, s_hl, s_house)
    subtitle(img, ["租房，", "其實是房東在幫你繳"] if step == 3 else ["先看迷思，", "再算到底"], 1530, color=NAVY, shadow=False)
    logo(img, color=NAVY)
    if hand and tip:
        put_hand(img, tip, slide_out)
    return img.convert("RGB")


def main():
    frames = [
        frame(1, s_strike=0.62),                                   # 手劃紅線中
        frame(2, s_strike=1, s_q=1, s_hl=0.6),                     # 塗琥珀金螢光筆中
        frame(2, s_strike=1, s_q=1, s_hl=1, s_house=0.7),          # 畫房子中
        frame(3, s_strike=1, s_q=1, s_hl=1, s_house=1, slide_out=1.0),  # 畫完，手滑出右側
    ]
    for i, f in enumerate(frames, 1):
        f.save(OUT / f"hand_write_step{i}.png")
    tw, th = 540, 960
    sheet = Image.new("RGB", (tw * 4 + 50, th + 50), (30, 30, 30))
    for i, f in enumerate(frames):
        sheet.paste(f.resize((tw, th), Image.LANCZOS), (10 + i * (tw + 10), 25))
    sheet.save(OUT / "hand_write_overview.png")
    print("saved", OUT / "hand_write_overview.png")


if __name__ == "__main__":
    main()
