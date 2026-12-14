"""三套短影音版型預覽渲染器（1080x1920）：story_editorial / dark_pro / comic_split。

用法：python3 templates/render_previews.py
輸出：previews/*.png

素材缺漏時會用「暫代」圖並在畫面上標註，不會假裝成正式素材：
  assets/bg/bedroom_wallet.png   story_editorial 底圖（昨天的臥室錢包寫實圖）
  assets/heads/holly.png         Holly Q 版大頭貼
  assets/heads/son_doubt.png     大兒子「疑惑抓頭」
  assets/heads/son_surprised.png 大兒子「驚訝」
  assets/heads/son_understood.png 大兒子「懂了」
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_R = str(ROOT / "assets/fonts/NotoSansCJKtc-Regular.otf")
FONT_B = str(ROOT / "assets/fonts/NotoSansCJKtc-Bold.otf")
OUT = ROOT / "previews"
OUT.mkdir(exist_ok=True)

W, H = 1080, 1920
NAVY, GOLD = (11, 31, 58), (232, 184, 74)
CREAM, BEIGE = (250, 244, 230), (247, 241, 227)
GRAY_BLUE = (92, 119, 153)
WHITE = (255, 255, 255)


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT_R, size)


def text_w(d, s, f):
    return d.textlength(s, font=f)


# ---------- 共用元件 ----------
def bottom_gradient(img, frac=0.40, color=NAVY):
    """底部 frac 高度的平滑漸層遮罩（smoothstep，無明顯分界）。"""
    h = int(H * frac)
    mask = Image.new("L", (1, h))
    for y in range(h):
        t = y / (h - 1)
        mask.putpixel((0, y), int(255 * 0.96 * t * t * (3 - 2 * t)))
    mask = mask.resize((W, h))
    layer = Image.new("RGBA", (W, h), color + (255,))
    layer.putalpha(mask)
    img.alpha_composite(layer, (0, H - h))


def gold_tag_line(img, y, label):
    """字幕上方：細金線 + 小標。"""
    d = ImageDraw.Draw(img)
    f = font(28, True)
    d.rectangle([90, y + 16, 90 + 56, y + 17], fill=GOLD)
    d.text((90 + 56 + 18, y), label, font=f, fill=GOLD)


def subtitle(img, lines, y, color=WHITE, shadow=True):
    """思源黑體字幕：無粗描邊，只墊一層很淡的柔影提升可讀性。"""
    f = font(60, True)
    if shadow:
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for i, s in enumerate(lines):
            sd.text((W / 2, y + i * 86 + 4), s, font=f, fill=(0, 0, 0, 90), anchor="ma")
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(img)
    for i, s in enumerate(lines):
        d.text((W / 2, y + i * 86), s, font=f, fill=color, anchor="ma")


def logo(img, color=GOLD):
    """左下角「錢袋鼠 Holly」文字 Logo（暫代；正式 logo 檔放 assets/brand/logo.png 再替換）。"""
    mark = ROOT / "assets/brand/logo_circle.png"
    x = 60
    if mark.exists():  # 圓形錢袋鼠小標：三套版型共用，固定在文字左側
        m = Image.open(mark).convert("RGBA").resize((84, 84), Image.LANCZOS)
        circ = Image.new("L", (84, 84), 0)
        ImageDraw.Draw(circ).ellipse([0, 0, 83, 83], fill=255)
        m.putalpha(ImageChops.multiply(m.getchannel("A"), circ))
        img.alpha_composite(m, (x, H - 168))
        if color == GOLD:  # 深色底：圓標與背景同色，加一圈細金邊
            ImageDraw.Draw(img).ellipse([x - 1, H - 169, x + 84, H - 84], outline=GOLD, width=3)
        x += 84 + 18
    d = ImageDraw.Draw(img)
    d.text((x, H - 150), "錢袋鼠 Holly", font=font(40, True), fill=color)


def placeholder_avatar(label, size, fill):
    """沒有正式大頭貼時的暫代圖：白貼紙外框 + 柔影 + 『暫代』字樣。"""
    pad = 18
    im = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([pad, pad + 8, pad + size, pad + size + 8], fill=(0, 0, 0, 70))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(im)
    d.ellipse([pad - 8, pad - 8, pad + size + 8, pad + size + 8], fill=WHITE)
    d.ellipse([pad, pad, pad + size, pad + size], fill=fill)
    d.text((im.width / 2, im.height / 2 - 14), label, font=font(30, True), fill=WHITE, anchor="mm")
    d.text((im.width / 2, im.height / 2 + 24), "（暫代）", font=font(22), fill=WHITE, anchor="mm")
    return im


def load_avatar(rel, size, fallback_label, fallback_fill):
    p = ROOT / rel
    if p.exists():
        a = Image.open(p).convert("RGBA").resize((size, size))
        pad = 18
        im = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
        im.alpha_composite(a, (pad, pad))
        return im
    return placeholder_avatar(fallback_label, size, fallback_fill)


# ---------- 1. story_editorial ----------
def story_editorial():
    p = ROOT / "assets/bg/bedroom_wallet.png"
    if p.exists():
        bg = Image.open(p).convert("RGBA")
        # cover 裁切到 1080x1920
        s = max(W / bg.width, H / bg.height)
        bg = bg.resize((int(bg.width * s), int(bg.height * s)))
        bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
        used_placeholder = False
    else:
        bg = Image.new("RGBA", (W, H))
        px = bg.load()
        for y in range(H):
            t = y / H
            c = (int(196 - 70 * t), int(170 - 70 * t), int(140 - 60 * t))
            for x in range(W):
                px[x, y] = c + (255,)
        d = ImageDraw.Draw(bg)
        d.text((W / 2, 520), "暫代底圖", font=font(64, True), fill=(255, 255, 255, 200), anchor="mm")
        d.text((W / 2, 610), "請放入 assets/bg/bedroom_wallet.png", font=font(34), fill=(255, 255, 255, 200), anchor="mm")
        used_placeholder = True
    bottom_gradient(bg)
    gold_tag_line(bg, 1400, "錢袋鼠小教室")
    subtitle(bg, ["你的錢包，", "是不是又空了？"], 1470)
    logo(bg)
    bg.convert("RGB").save(OUT / "story_editorial.png")
    return used_placeholder


# ---------- 2. dark_pro ----------
def dark_pro():
    img = Image.new("RGBA", (W, H), NAVY + (255,))
    # 右上角琥珀金微光暈
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W - 520, -320, W + 280, 480], fill=GOLD + (34,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    # 6% 財經網格
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    a = int(255 * 0.06)
    for x in range(0, W, 60):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255, a), width=1)
    for y in range(0, H, 60):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255, a), width=1)
    img.alpha_composite(grid)

    d = ImageDraw.Draw(img)
    # 超大數字 140px（y=420 起）
    d.text((W / 2, 420), "NT$ 23,800", font=font(140, True), fill=GOLD, anchor="ma")
    # 數字字形實際下緣（含 $ 與逗號）再留白 30px，放 400x2 分隔線
    num_bottom = d.textbbox((W / 2, 420), "NT$ 23,800", font=font(140, True), anchor="ma")[3]
    ly = num_bottom + 30
    d.rectangle([(W - 400) // 2, ly, (W + 400) // 2 - 1, ly + 1], fill=GOLD)
    d.text((W / 2, ly + 26), "每年多繳的冤枉錢", font=font(40), fill=CREAM, anchor="ma")

    # 對比進度條（36px 圓角）
    bx, bw, bh = 90, 640, 36
    rows = [("舊制", 0.62, GRAY_BLUE, "NT$ 14,700"), ("新制", 1.0, GOLD, "NT$ 23,800")]
    for i, (name, ratio, col, val) in enumerate(rows):
        y = 800 + i * 92
        d.text((bx, y - 40), name, font=font(28), fill=CREAM)
        d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=bh // 2, fill=(31, 55, 88))
        d.rounded_rectangle([bx, y, bx + int(bw * ratio), y + bh], radius=bh // 2, fill=col)
        d.text((bx + bw + 28, y + bh / 2), val, font=font(36, True), fill=WHITE, anchor="lm")

    bottom_gradient(img)
    gold_tag_line(img, 1400, "財經數據")
    subtitle(img, ["新制一年，", "多拿這麼多"], 1470)
    logo(img)
    img.convert("RGB").save(OUT / "dark_pro.png")


# ---------- 3. comic_split ----------
def wrap_segments(d, segs, f, max_w):
    """segs: [(text, color)]；逐字換行，保留顏色。回傳 [[(char,color),...], ...]。"""
    lines, cur, w = [], [], 0
    for text, col in segs:
        for ch in text:
            if ch == "\n":  # 手動指定斷行
                lines.append(cur)
                cur, w = [], 0
                continue
            cw = text_w(d, ch, f)
            if w + cw > max_w and cur:
                lines.append(cur)
                cur, w = [], 0
            cur.append((ch, col))
            w += cw
    if cur:
        lines.append(cur)
    return lines


# 對話區整體放大 1.1 倍：版面內縮，放大後仍留 ≥30px 邊距
ZOOM = 1.1
AV_X = 100
PAD_X = 40


def bubble_panel(side, tag, avatar, segs, bubble_fill, y0, height):
    """畫一個分鏡格（RGBA 透明層，尺寸 W x height），side='left' 頭像在左、'right' 頭像在右。"""
    layer = Image.new("RGBA", (W, height), (0, 0, 0, 0))
    av = avatar
    av_x = AV_X if side == "left" else W - AV_X - av.width
    av_y = (height - av.height) // 2 + 20
    layer.alpha_composite(av, (av_x, av_y))
    d = ImageDraw.Draw(layer)
    tf = font(28, True)
    tw = text_w(d, tag, tf)
    cx = av_x + av.width / 2
    tag_y = av_y - 14
    d.rounded_rectangle([cx - tw / 2 - 18, tag_y - 44, cx + tw / 2 + 18, tag_y], radius=22, fill=GOLD if side == "left" else NAVY)
    d.text((cx, tag_y - 22), tag, font=tf, fill=NAVY if side == "left" else GOLD, anchor="mm")

    # 氣泡
    bx0, bx1 = (av_x + av.width + 36, W - AV_X) if side == "left" else (AV_X, av_x - 36)
    f = font(46, True)
    lines = wrap_segments(d, segs, f, (bx1 - bx0) - 2 * PAD_X)
    lh = 70
    bh = len(lines) * lh + 64
    by0 = (height - bh) // 2 + 20
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([bx0, by0 + 10, bx1, by0 + bh + 10], radius=40, fill=(0, 0, 0, 60))
    layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([bx0, by0, bx1, by0 + bh], radius=40, fill=bubble_fill)
    ty = by0 + bh // 2 - 8
    if side == "left":   # 小尾巴指向左側頭像
        d.polygon([(bx0 + 2, ty - 18), (bx0 - 30, ty), (bx0 + 2, ty + 18)], fill=bubble_fill)
    else:                # 小尾巴指向右側頭像
        d.polygon([(bx1 - 2, ty - 18), (bx1 + 30, ty), (bx1 - 2, ty + 18)], fill=bubble_fill)
    for i, line in enumerate(lines):
        x = bx0 + PAD_X
        y = by0 + 32 + i * lh
        for ch, col in line:
            d.text((x, y), ch, font=f, fill=col)
            x += text_w(d, ch, f)
    return layer


def scaled(layer, scale, opacity):
    w, h = layer.size
    l2 = layer.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    if opacity < 1:
        a = l2.getchannel("A").point(lambda v: int(v * opacity))
        l2.putalpha(a)
    return l2, ((w - l2.width) // 2, (h - l2.height) // 2)


def comic_split(speaker, name, son_avatar):
    img = Image.new("RGBA", (W, H), BEIGE + (255,))
    top_h, bot_h = 420, 420
    son = load_avatar(son_avatar, 220, "兒子", (120, 150, 190))
    holly = load_avatar("assets/heads/holly.png", 220, "Holly", (232, 140, 90))
    top = bubble_panel("left", "大兒子", son,
                       [("媽，為什麼我每個月\n薪水都不夠用？", NAVY)],
                       WHITE, 320, top_h)
    bot = bubble_panel("right", "錢袋鼠媽媽", holly,
                       [("因為你沒有先", CREAM), ("付給自己", GOLD), ("，\n先存", CREAM), ("20%", GOLD), (" 再花。", CREAM)],
                       NAVY, 800, bot_h)
    son_talks = speaker == "son"
    for layer, y0, active in ((top, 320, son_talks), (bot, 800, not son_talks)):
        l2, off = scaled(layer, ZOOM * (1.04 if active else 0.96), 1.0 if active else 0.65)
        img.alpha_composite(l2, (off[0], y0 + off[1]))
    # 字幕（米白底：用深海軍藍字，不加漸層）
    gold_tag_line(img, 1400, "親子理財對話")
    subtitle(img, ["先存 20%，", "再決定怎麼花"], 1470, color=NAVY, shadow=False)
    logo(img, color=NAVY)
    img.convert("RGB").save(OUT / name)
    return not (ROOT / son_avatar).exists()


if __name__ == "__main__":
    ph1 = story_editorial()
    dark_pro()
    ph3 = comic_split("son", "comic_split_son_speaking.png", "assets/heads/son_doubt.png")
    comic_split("holly", "comic_split_holly_speaking.png", "assets/heads/son_surprised.png")
    comic_split("holly", "comic_split_holly_speaking_understood.png", "assets/heads/son_understood.png")
    print("story_editorial 使用暫代底圖：", ph1)
    print("comic_split 使用暫代頭像：", ph3)
