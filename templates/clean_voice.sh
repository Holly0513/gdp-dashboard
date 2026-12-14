#!/usr/bin/env bash
# 真人錄音降噪：assets/voice/raw/<id>.(m4a|wav|mp3) -> assets/voice/clean/<id>.wav
# 流程：高通 90Hz 濾低頻（冷氣/風扇/handling）→ 輕度 FFT 降噪 → 去 50/60Hz 嗡聲殘留 → 響度正規化到 -16 LUFS
set -euo pipefail
cd "$(dirname "$0")/.."
shopt -s nullglob
for f in assets/voice/raw/*.{m4a,wav,mp3,aac,mp4}; do
  id="$(basename "${f%.*}")"
  ffmpeg -y -loglevel error -i "$f" -ac 1 -ar 48000 \
    -af "highpass=f=90,afftdn=nr=12:nf=-30,equalizer=f=60:t=q:w=2:g=-12,loudnorm=I=-16:TP=-1.5:LRA=11" \
    "assets/voice/clean/${id}.wav" && echo "OK  $f -> assets/voice/clean/${id}.wav"
done
