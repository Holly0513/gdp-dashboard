"""風格分派：試算表「風格」欄 → 對應的出片程式。登記表見 styles.json（名稱＋別名）。"""
import json
from pathlib import Path

_REG = json.loads((Path(__file__).resolve().parent / "styles.json").read_text(encoding="utf-8"))
_REG.pop("_說明", None)
# 目前已接進流水線、可以直接出片的風格（其他風格登記了名稱，但出片程式還在流水線外）
BUILDABLE = {"hand_write"}


def canonical(name):
    """風格名稱或別名 → 正式名稱；空白 = story（維持流水線原本行為）；不認得會報錯。"""
    n = (name or "").strip()
    if not n:
        return "story"
    for k, v in _REG.items():
        if n.lower() == k.lower() or n in v.get("aliases", []) or n.lower() in [a.lower() for a in v.get("aliases", [])]:
            return k
    raise SystemExit(f"不認得的風格「{n}」。可用：" + "、".join(f"{k}（{'/'.join(v['aliases'][:2])}）" for k, v in _REG.items()))


def is_styled(name):
    """這個風格是不是由 styles/ 出片（story 與舊流程不是）。"""
    return name in BUILDABLE


def build_styled(s, force=False):
    name = canonical(s.get("style"))
    if name == "hand_write":
        from .hand_write_build import build
        return build(s, force)
    info = _REG.get(name, {})
    raise SystemExit(f"風格「{name}」目前還不能由流水線自動出片：{info.get('status', '')}。實作位置：{info.get('impl', '')}")
