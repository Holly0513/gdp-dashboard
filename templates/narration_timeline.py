"""把流水線「字幕跟著旁白」(video.subtitle_mode: narration) 的小句換頁時間，轉成 hand_write 用的 words 時間軸。

【既有系統怎麼做（story.py，sub:narration-v4）】
  - 旁白在「，。！？；：」後切成一小句一小句（narration_phrases）。
  - 用 ffmpeg silencedetect 找出配音真正講話的時段，再把每次換句分配到講話時間上，
    並對齊配音的停頓（speech_times）。**既有系統只有「小句」層級的時間，沒有每個字的時間。**
  - 所以 hand_write 的 trigger 關鍵字，是在小句內依字數比例內插到每個字（和逐字顯現的精度同級）。

【這支轉接器】
  phrases_to_words(phrases, starts, dur)  已知每個小句的開始秒數 → words（推薦：由流水線直接匯出）
  timeline_from_audio(narration, wav, dur) 沒有匯出時，用同一套「照講話時間按字數分配」的做法估算
                                           （只做 speech_times 的第 1 步，沒有對齊停頓，會有 ±0.2~0.5 秒誤差）
  輸出格式 = hand_write 的 words：[{"w": "小句", "s": 開始秒, "e": 結束秒}, ...]

用法：python3 templates/narration_timeline.py 旁白.txt 配音.wav [--offset 秒] > words.json
"""
import json
import re
import subprocess
import sys


def narration_phrases(text, with_end=False):
    """同 story.py：在 ，。！？；： 後面切開；句尾的 ，。、；： 不顯示，？！ 保留。"""
    parts = [p.strip() for p in re.split(r"(?<=[，,。！？!?；;：:])", text.replace("\n", "")) if p.strip()]
    out = []
    for p in parts:
        strong = bool(re.search(r"[。！？!?]$", p))
        p = re.sub(r"[，,。、；;：:]+$", "", p).strip()
        if re.sub(r"\s", "", p):
            out.append((p, strong) if with_end else p)
    return out


def speech_spans(wav, dur):
    """配音裡真的在講話的時段 [(開始, 結束)…]（停頓超過 0.25 秒才算停），同 story.py。"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(wav), "-af", "silencedetect=n=-35dB:d=0.25",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    spans, t = [], 0.0
    for k, s0 in enumerate(starts):
        if s0 > t + 0.05:
            spans.append((t, s0))
        t = ends[k] if k < len(ends) else dur
    if t < dur - 0.05:
        spans.append((t, dur))
    return spans or [(0.0, dur)]


def audio_duration(wav):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def timeline_from_audio(narration, wav, dur=None):
    """估算每個小句的開始秒數：照字數比例分配到「真的在講話」的時間上（停頓不算）。"""
    dur = dur or audio_duration(wav)
    phrases = [p for p in narration_phrases(narration)]
    weights = [max(1, len(re.sub(r"[\s，。！？、；：,.!?;:]", "", p))) for p in phrases]
    spans = speech_spans(wav, dur)
    total = sum(b - a for a, b in spans)
    tot_w = sum(weights)

    def s_to_t(s):
        for a, b in spans:
            if s <= (b - a) + 1e-9:
                return a + s
            s -= b - a
        return dur

    starts, cum = [spans[0][0]], 0
    for w in weights[:-1]:
        cum += w
        starts.append(s_to_t(total * cum / tot_w))
    return phrases, starts, dur


def phrases_to_words(phrases, starts, dur, offset=0.0):
    """小句 + 每句開始秒數 → hand_write words（結束秒 = 下一句開始，最後一句到 dur）。offset=該幕在整支旁白的起始秒數。"""
    out = []
    for i, (p, s) in enumerate(zip(phrases, starts)):
        e = starts[i + 1] if i + 1 < len(starts) else dur
        out.append({"w": p, "s": round(offset + s, 3), "e": round(offset + e, 3)})
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    off = float(sys.argv[sys.argv.index("--offset") + 1]) if "--offset" in sys.argv else 0.0
    if "--offset" in sys.argv:
        args.remove(sys.argv[sys.argv.index("--offset") + 1])
    if len(args) < 2:
        sys.exit(__doc__)
    text = open(args[0], encoding="utf-8").read()
    ph, st, d = timeline_from_audio(text, args[1])
    print(json.dumps(phrases_to_words(ph, st, d, off), ensure_ascii=False, indent=1))
