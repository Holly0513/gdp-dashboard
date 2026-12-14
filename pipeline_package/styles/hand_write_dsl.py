"""把試算表「動作」欄的文字，轉成 hand_write 的場景（texts + actions），並自動排版。

一行一個元素（儲存格內 Alt+Enter 換行）。格式：  指令 | 內容 | 觸發關鍵字 | 選項…
  內容、觸發都可以省略（留空）；選項寫成 鍵=值，順序不拘。
  觸發＝旁白念到這幾個字的瞬間才開始（不寫＝該幕 0.2 秒開始）。

指令      內容                 說明
文字      要顯示的字           舞台上的一行字（由上往下自動排）。選項：字級=54 置中=是 淡入=是
劃掉      目標（文字裡的幾個字） 紅筆劃掉那行文字。手握筆畫（選項：模式=自動墨水 → 手不出現）
問號      （空）               劃掉那行文字旁邊，手寫紅色問號
螢光筆    目標                 金色螢光筆刷在文字中下半部（手握筆畫）
底線      目標                 金色底線
圖示      房子/錢袋/天平/跌/漲/打勾   手繪圖示一筆一畫長出來（選項：模式=自動墨水）
大數字    NT$ 2,000 萬         超大數字（置中）
輕點      目標                 筆尖輕敲兩下 + 效果。選項：樣式=波紋 / 紅圈 / 兩者（預設波紋）
圖片      圖片路徑             手輕點一下，圓角圖片 0.95 倍柔和浮現（選項：模式=自動墨水 → 直接浮現）
頁籤      迷思,算到底,結論      報頭階段標籤；選項：目前=2

目標＝「前面某一行文字裡的幾個字」，找最後一個含有這幾個字的文字行；也可以寫 T1、T2…（第幾行文字）。
範例見 examples/動作欄範例.txt
"""
import re

ICONS = {"房子": "house", "錢袋": "moneybag", "天平": "scale", "跌": "arrow_down", "向下": "arrow_down",
         "漲": "arrow_up", "向上": "arrow_up", "打勾": "check", "勾": "check", "問號": "question"}
MODES = {"自動墨水": "auto_ink", "手畫": "draw", "手": "draw", "點": "point"}
STYLES = {"波紋": "ripple", "紅圈": "circle", "兩者": "both"}
STAGE_TOP = 540            # 舞台第一行文字的 y（沿用定案版）
ICON_SIZE = 280


def _split(line):
    parts = [p.strip() for p in re.split(r"[|｜]", line)]
    cmd = parts[0]
    content, trig, opts = "", "", {}
    rest = parts[1:]
    pos = []
    for p in rest:
        m = re.match(r"^([^=＝]{1,6})[=＝](.*)$", p)
        if m and m.group(1) in ("字級", "置中", "淡入", "模式", "樣式", "目前", "秒", "觸發", "顏色"):
            opts[m.group(1)] = m.group(2).strip()
        else:
            pos.append(p)
    if pos:
        content = pos[0]
    if len(pos) > 1:
        trig = pos[1]
    if "觸發" in opts:
        trig = opts["觸發"]
    return cmd, content, trig, opts


def parse(text, header=None):
    """回傳 scene dict 的 texts/actions/header 部分。出錯會丟 ValueError，訊息寫明哪一行。"""
    texts, acts, hd = [], [], dict(header or {})
    y = STAGE_TOP
    last_text = None
    for ln, raw in enumerate([l for l in (text or "").replace("\r", "").split("\n") if l.strip()], 1):
        cmd, content, trig, o = _split(raw)

        def find(target):
            t = target.strip()
            m = re.fullmatch(r"[Tt](\d+)", t)
            if m:
                k = int(m.group(1)) - 1
                if k >= len(texts):
                    raise ValueError(f"動作欄第 {ln} 行：沒有第 {m.group(1)} 行文字")
                return texts[k]
            for tx in reversed(texts):
                if t and t in tx["text"]:
                    return tx
            raise ValueError(f"動作欄第 {ln} 行：找不到含「{t}」的文字行（要先用「文字」指令寫出那一行）")

        def act(typ, **kw):
            a = {"id": f"a{len(acts) + 1}", "type": typ, **kw}
            if trig:
                a["trigger"] = trig
            if "秒" in o:
                a["at"] = float(o["秒"])
            if "模式" in o:
                a["mode"] = MODES.get(o["模式"], o["模式"])
            acts.append(a)
            return a

        if cmd == "頁籤":
            names = [x.strip() for x in re.split(r"[,，、]", content) if x.strip()]
            hd["steps"] = [f"{i:02d} {n}" for i, n in enumerate(names, 1)]
            hd["active"] = int(o.get("目前", hd.get("active", 1)))
        elif cmd == "文字":
            size = int(o.get("字級", 56))
            size = min(size, max(30, 880 // max(1, len(content))))     # 太長自動縮字，保證不出界
            tx = {"id": f"T{len(texts) + 1}", "text": content, "size": size, "xy": [120, y]}
            if o.get("置中") in ("是", "yes", "1"):
                tx["anchor"], tx["xy"] = "ma", [540, y]
            texts.append(tx)
            y += int(size * 1.35) + 70
            last_text = tx
            if o.get("淡入") in ("是", "yes", "1") or trig:
                act("show", target=tx["id"])
        elif cmd == "劃掉":
            act("strike", target=find(content)["id"])
        elif cmd == "問號":
            tx = last_text
            bx = tx["xy"][0] + int(len(tx["text"]) * tx["size"] * 1.02) + 30
            act("icon", icon="question", box=[min(bx, 900), tx["xy"][1] - 50, 80, 110], mode=o.get("模式") and MODES.get(o["模式"]) or "auto_ink")
        elif cmd == "螢光筆":
            act("highlight", target=find(content)["id"])
        elif cmd == "底線":
            act("underline", target=find(content)["id"])
        elif cmd == "圖示":
            if content not in ICONS:
                raise ValueError(f"動作欄第 {ln} 行：沒有「{content}」這個圖示（可用：{'、'.join(ICONS)}）")
            act("icon", icon=ICONS[content], box=[(1080 - ICON_SIZE) // 2, y, ICON_SIZE, ICON_SIZE])
            y += ICON_SIZE + 40
        elif cmd == "大數字":
            tx = {"id": f"T{len(texts) + 1}", "text": content, "size": min(110, max(50, 900 // max(1, len(content)))),
                  "xy": [540, y], "anchor": "ma"}
            texts.append(tx)
            y += int(tx["size"] * 1.3) + 30
            act("show", target=tx["id"])
        elif cmd == "輕點":
            act("tap", target=find(content)["id"], style=STYLES.get(o.get("樣式", "波紋"), "ripple"), mode="point")
        elif cmd == "圖片":
            act("photo", image=content, box=[80, min(y, 1000), 920, 690], mode=o.get("模式") and MODES.get(o["模式"]) or "point")
            y += 720
        else:
            raise ValueError(f"動作欄第 {ln} 行：不認得的指令「{cmd}」（可用：文字 劃掉 問號 螢光筆 底線 圖示 大數字 輕點 圖片 頁籤）")
    return {"texts": texts, "actions": acts, "header": hd}
