"""styles 共用常數與小工具（字型、logo、字幕）。不依賴流水線其他程式，可單獨測試。

字型：思源黑體（Noto Sans TC）。找法依序：環境變數 HOLLY_FONT → C:\\Windows\\Fonts\\NotoSansTC-VF.ttf（最高規範指定）
      → 本資料夾 fonts/ → 流水線 config 用的字型（找不到才會報錯）。不使用微軟正黑體。
"""
import os
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont  # noqa: F401

ROOT = Path(__file__).resolve().parent          # styles/ 資料夾
PROJECT = ROOT.parent                           # 流水線專案資料夾（放 assets/、out/ 的地方）
W, H = 1080, 1920
NAVY, GOLD = (11, 31, 58), (232, 184, 74)
CREAM, GRAY_BLUE, WHITE = (247, 241, 227), (92, 119, 153), (255, 255, 255)

_CANDIDATES = [os.environ.get("HOLLY_FONT", ""), r"C:\Windows\Fonts\NotoSansTC-VF.ttf",
               str(ROOT / "fonts" / "NotoSansTC-VF.ttf"), str(ROOT / "fonts" / "NotoSansCJKtc-Bold.otf"),
               str(ROOT.parent.parent / "assets" / "fonts" / "NotoSansCJKtc-Bold.otf"),
               "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]


def _font_path():
    for p in _CANDIDATES:
        if p and Path(p).exists():
            return p
    raise SystemExit("找不到思源黑體（Noto Sans TC）。請設定環境變數 HOLLY_FONT 指到字型檔，或放到 styles/fonts/")


def font(size, bold=False):
    f = ImageFont.truetype(_font_path(), size)
    try:  # 可變字型：切到粗體/一般
        f.set_variation_by_axes([700 if bold else 400])
    except Exception:
        pass
    return f


def text_w(d, s, f):
    return d.textlength(s, font=f)


def subtitle(img, lines, y, color=NAVY, shadow=False):
    """思源黑體字幕（無粗描邊），每行各自置中。"""
    f = font(60, True)
    d = ImageDraw.Draw(img)
    for i, s in enumerate(lines):
        d.text((W / 2, y + i * 86), s, font=f, fill=color, anchor="ma")


def logo(img, color=NAVY):
    """左下角「錢袋鼠 Holly」（圓形錢袋鼠標＋文字）。位置沿用 hand_write 定案版（見 CLAUDE.md 安全區待決事項）。"""
    mark = ROOT / "assets" / "logo_circle.png"
    x = 60
    if mark.exists():
        m = Image.open(mark).convert("RGBA").resize((84, 84), Image.LANCZOS)
        circ = Image.new("L", (84, 84), 0)
        ImageDraw.Draw(circ).ellipse([0, 0, 83, 83], fill=255)
        m.putalpha(ImageChops.multiply(m.getchannel("A"), circ))
        img.alpha_composite(m, (x, H - 168))
        x += 84 + 18
    ImageDraw.Draw(img).text((x, H - 150), "錢袋鼠 Holly", font=font(40, True), fill=color)
