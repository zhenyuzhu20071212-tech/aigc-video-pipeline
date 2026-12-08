#!/bin/bash
# v4 candidate (NOT final): S02-4 replaced by S02-3 notebook close-up (preview A),
# S05-1 replaced by logo-blurred version (preview C), watermark burned in one pass.
# Narration timeline identical to v2/v3; audio identical to v3.
set -e
cd .
SRC="./shots"
OUT="$SRC/吉大宣讲视频-成片-数字人全程讲解-数数占位版-v4候选A.mp4"
REF="$SRC/吉大宣讲视频-配音参考版-仅BGM无数数-v4候选A.mp4"

INPUTS=()
for f in "$SRC"/S01-1-*.mp4 "$SRC"/S01-2-*.mp4 "$SRC"/S01-3-*.mp4 \
"$SRC"/S02-1-*.mp4 "$SRC"/S02-2-*.mp4 "$SRC"/S02-3-*.mp4 "$SRC"/S02-3-*.mp4 \
"$SRC"/S03-1-*.mp4 "$SRC"/S03-2-*.mp4 "$SRC"/S03-3-*.mp4 "$SRC"/S03-4-*.mp4 \
"$SRC"/S04-1-*.mp4 "$SRC"/S04-2-*.mp4 "$SRC"/S04-3-*.mp4 \
preview_v4/S05-1-logo-blurred.mp4 "$SRC"/S05-2-*.mp4 "$SRC"/S05-3-*.mp4 "$SRC"/S05-4-*.mp4 \
"$SRC"/S06-1-*.mp4 "$SRC"/S06-2-*.mp4; do INPUTS+=(-i "$f"); done

FC=""
i=0
for spec in "1.0846667" "1.0846667" "1.0846667" "1.05525" "1.05525" "1.05525" "CROP" "T9.2825" "T9.2825" "T9.2825" "T9.2825" "1.0876667" "1.0876667" "1.0876667" "T8.4575" "T8.4575" "T8.4575" "T8.4575" "1.083" "1.083"; do
case "$spec" in
CROP)
FC+="[$i:v]fps=24,setpts=PTS*1.05525,crop=w=840:h=472:x='210+40*t/10.5525':y='175+20*t/10.5525',scale=1920:1080,trim=end=10.5525,setpts=PTS-STARTPTS,format=yuv420p[v$i];"
;;
T*)
FC+="[$i:v]scale=1920:1080,fps=24,trim=end=${spec#T},setpts=PTS-STARTPTS,format=yuv420p[v$i];"
;;
*)
FC+="[$i:v]scale=1920:1080,fps=24,setpts=PTS*$spec,format=yuv420p[v$i];"
;;
esac
i=$((i+1))
done
FC+="[v0][v1][v2][v3][v4][v5][v6][v7][v8][v9][v10][v11][v12][v13][v14][v15][v16][v17][v18][v19]concat=n=20:v=1:a=0[bg];"
FC+="[20:v]chromakey=0x00EB0B:0.12:0.05,despill=type=green:mix=0.4:expand=0,scale=1920:1080[dh];"
FC+="[bg][dh]overlay=0:0:format=auto,subtitles=./subs_v2.ass,drawtext=font='Noto Sans CJK SC':textfile=./wm.txt:fontsize=30:fontcolor=white:borderw=2:bordercolor=black@0.55:x=w-tw-24:y=h-th-18[vout]"

ffmpeg -y -v error -stats "${INPUTS[@]}" -i dh200.mp4 -i body1080.mp4 \
-filter_complex "$FC" -map "[vout]" -map 21:a \
-c:v libx264 -preset veryfast -crf 19 -r 24 -pix_fmt yuv420p -c:a copy -t 200 body_v4.mp4

printf "file 'body_v4.mp4'\nfile 'end1080.mp4'\n" > concat_v4.txt
ffmpeg -y -v error -f concat -safe 0 -i concat_v4.txt -c copy "$OUT"

ffmpeg -y -v error -i "$OUT" -i bgm.wav -map 0:v -map 1:a \
-af "loudnorm=I=-20:TP=-2:LRA=11,afade=t=in:st=0:d=1,afade=t=out:st=200:d=3" \
-c:v copy -c:a aac -b:a 160k -t 203 "$REF"

echo "DONE"
ffprobe -v error -show_entries format=duration,size -show_entries stream=codec_type,width,height,r_frame_rate -of default=noprint_wrappers=1 "$OUT"
ffprobe -v error -show_entries format=duration,size -of default=noprint_wrappers=1 "$REF"
