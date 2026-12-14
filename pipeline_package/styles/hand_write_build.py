"""hand_write 風格：由試算表整理出的 yaml（scripts/sheet/<影片編號>.yaml）做成 1080x1920、30fps 的 mp4。

聲音、配音、錄音濾噪沿用流水線 story.py 的 scene_audio（有錄音用錄音，否則 Gemini/微軟配音，花費記錄照舊）；
動作的觸發時間對齊「字幕跟著旁白」的小句時間（narration_timeline.py）。
這個風格的畫面是程式畫的，不用 AI 生圖，本身不花錢（配音費用除外）。
"""
import hashlib
import json
import subprocess
from pathlib import Path

from . import hand_write as hw
from . import hand_write_dsl as dsl
from . import narration_timeline as nt
from ._common import PROJECT, ROOT

FPS = 30
END_SEC = 1.5


def _run(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


def scene_from_row(s, i, sc):
    """試算表一列 → hand_write 場景 dict。"""
    parsed = dsl.parse(sc.get("actions", ""), header={"kicker": "FINANCIAL CHECK",
                                                      "title": s.get("cover_text") or s.get("title", ""),
                                                      "note": (s["scenes"][0].get("note") or "試算示意｜非投資建議")})
    scene = {"t0": 0.0, "header": parsed["header"], "texts": parsed["texts"], "actions": parsed["actions"]}
    if sc.get("narration"):
        scene["subtitle_mode"] = "narration"            # 字幕跟著旁白（最高規範：思源黑體、不孤字）
    else:
        scene["subtitle"] = hw.balanced_lines(sc.get("text", "") if isinstance(sc.get("text"), str)
                                              else "".join(sc.get("pages", [[""]])[0]))
    return scene


def render_scene(scene, words, wav, dur, out_mp4, fps=FPS, size=(1080, 1920)):
    """逐幀渲染（畫面沒變就沿用上一幀）→ 接上這一幕的聲音 → mp4。"""
    n = max(1, round(dur * fps))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
           "-r", str(fps), "-i", "-", "-i", str(wav), "-af", "apad", "-t", f"{dur:.3f}", "-c:v", "libx264", "-preset", "medium",
           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out_mp4)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    last_sig, last = None, None
    for k in range(n):
        t = k / fps
        sig = hw.frame_signature(scene, t, words)
        if sig != last_sig:
            im = hw.render_frame(scene, t, words)
            if im.size != size:
                im = im.resize(size)
            last, last_sig = im.tobytes(), sig
        try:
            pr.stdin.write(last)
        except BrokenPipeError:
            raise RuntimeError("ffmpeg 中途結束：" + pr.stderr.read().decode("utf-8", "replace")[-600:])
    pr.stdin.close()
    err = pr.stderr.read().decode("utf-8", "replace")
    if pr.wait() != 0:
        raise RuntimeError("ffmpeg 失敗：" + err[-600:])


def build(s, force=False):
    """流水線入口（pipeline.py 的 style 分派會呼叫）。s = 試算表產生的 yaml 內容。"""
    import story                                       # 流水線既有：聲音／配音／封底
    vid = s["id"]
    final = PROJECT / s.get("output", f"out/{vid}.mp4")
    src = json.dumps(s, ensure_ascii=False, sort_keys=True) + "".join(
        (ROOT / f).read_bytes().hex() for f in ("hand_write.py", "hand_write_dsl.py", "hand_write_build.py"))
    fp = hashlib.sha1(src.encode("utf-8")).hexdigest()
    work = PROJECT / "out" / vid
    work.mkdir(parents=True, exist_ok=True)
    fpf = work / "hand_write.fp"
    if final.exists() and not force and fpf.exists() and fpf.read_text() == fp:
        print(f"[略過] {vid} 腳本沒變、已做過（要重做請加 --force）")
        return
    tts = str(s.get("tts", story.CFG["tts"]["provider"])).lower()
    voice = s.get("voice") or (story.CFG["tts"].get("gemini_voice", "Vindemiatrix") if tts == "gemini"
                               else story.CFG["tts"]["voice"])
    clips = []
    for i, sc in enumerate(s["scenes"], 1):
        scene = scene_from_row(s, i, sc)
        wav, how = story.scene_audio(sc, i, work, voice, tts)
        if wav is None:
            raise SystemExit(f"{vid} 第 {i} 幕沒有配音也沒有錄音：hand_write 需要聲音來對齊動作（配音欄不要選「不配音」）")
        dur = nt.audio_duration(wav) + getattr(story, "TAIL", 0.4)
        text = sc.get("narration") or sc.get("text") or ""
        phrases, starts, d = nt.timeline_from_audio(text, wav, dur)
        words = nt.phrases_to_words(phrases, starts, dur)
        scene["duration"] = dur                           # 讓動作在這一幕結束前畫完
        mp4 = work / f"hw{i:02d}.mp4"
        render_scene(scene, words, wav, dur, mp4)
        print(f"  第 {i} 幕 {dur:.1f} 秒（{how}）")
        clips.append(mp4)
    end_png, end_mp4 = work / "hw_end.png", work / "hw_end.mp4"
    story.render_end_card(end_png)
    _run(["ffmpeg", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(end_png), "-f", "lavfi", "-i",
          "anullsrc=r=48000:cl=stereo", "-t", str(END_SEC), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
          "-shortest", str(end_mp4)])
    clips.append(end_mp4)
    lst = work / "hw_list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    final.parent.mkdir(parents=True, exist_ok=True)
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(final)])
    fpf.write_text(fp)
    print(f"[完成] {final}")
