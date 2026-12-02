#!/usr/bin/env bash
# 一键出片：录入场 + 48 秒循环段，拼接，配乐
#
# 用法：
#   tools/make_video.sh <poster.html> <输出名.mp4> [选项]
# 选项：
#   --loops N        循环段重复次数（默认 4 → 约 3 分 19 秒，大屏轮播用）
#   --length S       改为连续录制 S 秒（竖屏短视频用，例如 --length 30）
#   --mood M         BGM 风格：ocean / bright / tech / chill / retro（默认 ocean）
#   --key K --seed N BGM 调和随机种子（每期换一换，就是一首新歌）
#   --music FILE     不合成，用外部音乐（自动截长度、淡入淡出、响度统一；音效照样叠加）
#   --silent         不要声音
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
IN="$1"; OUT="$2"; shift 2
LOOPS=4; LENGTH=""; MOOD=ocean; KEY=A; SEED=7; MUSIC=""; SILENT=0
while [ $# -gt 0 ]; do case "$1" in
  --loops) LOOPS="$2"; shift 2;; --length) LENGTH="$2"; shift 2;;
  --mood) MOOD="$2"; shift 2;; --key) KEY="$2"; shift 2;; --seed) SEED="$2"; shift 2;;
  --music) MUSIC="$2"; shift 2;; --silent) SILENT=1; shift;;
  *) echo "未知参数 $1"; exit 1;; esac; done
WORK="$(mktemp -d)"; trap 'rm -rf "$WORK"' EXIT

if [ -n "$LENGTH" ]; then
  node "$HERE/film.js" "$IN" "$WORK/video.mp4" 0 "$LENGTH"; DUR="$LENGTH"
else
  node "$HERE/film.js" "$IN" "$WORK/intro.mp4" 0 7 &
  node "$HERE/film.js" "$IN" "$WORK/loop.mp4" 7 55 &
  wait
  { echo "file '$WORK/intro.mp4'"; for i in $(seq "$LOOPS"); do echo "file '$WORK/loop.mp4'"; done; } > "$WORK/list.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$WORK/list.txt" -c copy "$WORK/video.mp4"
  DUR=$((7 + 48 * LOOPS))
fi

if [ "$SILENT" = 1 ]; then
  ffmpeg -v error -y -i "$WORK/video.mp4" -c copy -movflags +faststart "$OUT.part.mp4"
else
  if [ -n "$MUSIC" ]; then
    python3 "$HERE/bgm.py" "$WORK/sfx.wav" --dur "$DUR" --sfx-only --seed "$SEED"
    ffmpeg -v error -y -stream_loop -1 -i "$MUSIC" -i "$WORK/sfx.wav" -filter_complex \
      "[0:a]atrim=0:$DUR,asetpts=N/SR/TB,afade=t=in:d=1,afade=t=out:st=$(echo "$DUR-1.5" | bc):d=1.5,loudnorm=I=-16:TP=-1.5,volume=0.8[m];[m][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.85:level=false[a]" \
      -map "[a]" -ar 48000 "$WORK/audio.wav"
  else
    python3 "$HERE/bgm.py" "$WORK/audio.wav" --dur "$DUR" --mood "$MOOD" --key "$KEY" --seed "$SEED"
  fi
  ffmpeg -v error -y -i "$WORK/video.mp4" -i "$WORK/audio.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT.part.mp4"
fi
mv "$OUT.part.mp4" "$OUT"
echo "✓ $OUT（$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") 秒）"
