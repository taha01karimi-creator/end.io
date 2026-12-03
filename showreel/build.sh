#!/usr/bin/env bash
# ریل نمونه‌کار، سینک‌شده با موزیک «smezir 2 (Super Slowed)» — ثانیهٔ ۱۰ تا ۲۰
# ۰ تا ۷.۳ ثانیه: فریم‌های کد (پایه ۰.۱ ثانیه، فریم‌های روی ضرب ۰.۲/۰.۳)
# ۷.۳ تا ۱۰ ثانیه: نمای سایت، دقیقاً روی دراپ آهنگ
# اجرا:  bash showreel/build.sh
set -euo pipefail
cd "$(dirname "$0")"
if command -v cygpath >/dev/null 2>&1; then ROOT="$(cygpath -m "$(pwd)")"; else ROOT="$(pwd)"; fi
AT="$ROOT/../.cloud-attachments"
OUT="$ROOT/out"
mkdir -p "$OUT"
rm -f "$OUT"/*.png "$OUT"/*.mp4 "$OUT"/*.m4a "$OUT"/*.txt "$OUT"/*.awk
FF="ffmpeg -hide_banner -loglevel error -y"

MUSIC="$ROOT/music.mp3"
MUSIC_START=10      # ثانیهٔ شروع آهنگ
DUR=10              # طول کل ویدیو
REVEAL=7.3          # لحظهٔ آمدن عکس سایت (روی دراپ)
BEAT_FIRST=0.8      # اولین ضرب در این بازه
BEAT_PERIOD=0.65    # فاصلهٔ ضرب‌ها

[ -f "$MUSIC" ] || { echo "خطا: فایل $MUSIC پیدا نشد"; exit 1; }

# --- منابع تصویری ---------------------------------------------------------
CODE=(
  "4c5f99aa7e65910f1fce4536a2e313ec9b96374b1c9202851ff74ae2a1c17d18.webp"
  "e95915d2212a2e49698a8df05609e264a7ae69f6a77b640b6561ec143f452306.webp"
  "7094ce131c82ad33538440bcd0a9bdf9f1bd9219d9ffe7279992e64ea54ab53c.webp"
  "00db2ae64a6dde3af64d8fc6f9dd40584929f54e07bcb6f6e33656a626cc34ca.webp"
  "d565c6907531515e3cdc317f642ef6d47b718647dcf18a7d01a03bd4ba28b934.webp"
)
HERO="41f4ef1c0e74edc895883d023716cb7e3ff7a47a51a29e731b28c9351eba0da9.webp"

# --- ۱) کارت روی پس‌زمینهٔ بلور، ۱۰۸۰×۱۹۲۰ ---------------------------------
card() { # $1=src  $2=out  $3=card width
  $FF -i "$1" -filter_complex \
"[0:v]split=2[a][b];\
[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=26,eq=brightness=-0.22:saturation=0.85[bg];\
[b]scale=$3:-2:flags=lanczos,format=rgba[fg];\
[bg][fg]overlay=(W-w)/2:(H-h)/2,format=rgb24[v]" \
  -map "[v]" -frames:v 1 "$2"
}

for i in 0 1 2 3 4; do card "$AT/${CODE[$i]}" "$OUT/code$((i+1)).png" 1040; done
card "$AT/$HERO" "$OUT/hero.png" 1064

# --- ۲) ساخت لیست برش‌ها روی ضرب‌های آهنگ -----------------------------------
BEATS="$(awk -v f="$BEAT_FIRST" -v p="$BEAT_PERIOD" -v end="$REVEAL" \
  'BEGIN{t=f; while(t<end-0.001){printf "%d ", int(t*10+0.5); t+=p}}')"
echo "beats (tenths): $BEATS"

cat > "$OUT/gen.awk" <<'EOF'
BEGIN{
  n=split(beats,b," ")
  p=0; img=1; long=3
  while(p < reveal){
    d=1
    for(i=1;i<=n;i++) if(b[i]+0 == p+0){ d=long; long=(long==3?2:3); break }
    if(p+d > reveal) d=reveal-p
    if(d<=0) break
    printf "file '%s'\nduration %.1f\n", dir "/code" img ".png", d/10
    p+=d
    img=img%5+1
  }
  printf "file '%s'\nduration 0.1\n", dir "/code5.png"   # تکرار آخرین فریم (قاعدهٔ concat)
}
EOF
awk -v dir="$OUT" -v reveal="$(awk -v r="$REVEAL" 'BEGIN{print int(r*10+0.5)}')" \
    -v beats="$BEATS" -f "$OUT/gen.awk" > "$OUT/list.txt"
echo "code frames: $(grep -c '^file' "$OUT/list.txt")"

# --- ۳) مونتاژ کدها (زوم آرام) -----------------------------------------------
cat > "$OUT/f_code.txt" <<'EOF'
[0:v]fps=30,format=yuv420p,zoompan=z='1.04+0.06*on/218':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920,eq=contrast=1.04:saturation=1.08,format=yuv420p[v]
EOF
$FF -f concat -safe 0 -i "$OUT/list.txt" -filter_complex "$(cat "$OUT/f_code.txt")" \
  -map "[v]" -r 30 -t "$REVEAL" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p "$OUT/code.mp4"

# --- ۴) نمای سایت: فلاش سفید روی دراپ + زوم آرام -----------------------------
HERO_DUR="$(awk -v d="$DUR" -v r="$REVEAL" 'BEGIN{printf "%.2f", d-r}')"
cat > "$OUT/f_hero.txt" <<'EOF'
[0:v]fps=30,format=yuv420p,zoompan=z='if(lte(on,9),1.12-0.011*on,1.02+0.045*on/72)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920,eq=contrast=1.04:saturation=1.06,fade=t=in:st=0:d=0.10:color=white,fade=t=out:st=2.30:d=0.40,format=yuv420p[v]
EOF
$FF -loop 1 -framerate 30 -t "$HERO_DUR" -i "$OUT/hero.png" -filter_complex "$(cat "$OUT/f_hero.txt")" \
  -map "[v]" -r 30 -t "$HERO_DUR" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p "$OUT/hero.mp4"

# --- ۵) چسباندن دو بخش -------------------------------------------------------
printf "file '%s'\nfile '%s'\n" "$OUT/code.mp4" "$OUT/hero.mp4" > "$OUT/list_v.txt"
$FF -f concat -safe 0 -i "$OUT/list_v.txt" -c copy "$OUT/silent.mp4"

# --- ۶) موزیک: ثانیه ۱۰ تا ۲۰ ------------------------------------------------
$FF -ss "$MUSIC_START" -t "$DUR" -i "$MUSIC" \
  -af "loudnorm=I=-14:TP=-1.0:LRA=11,afade=t=in:st=0:d=0.05,afade=t=out:st=9.1:d=0.9,aformat=sample_fmts=fltp:channel_layouts=stereo" \
  -c:a aac -b:a 192k "$OUT/music.m4a"

# --- ۷) خروجی نهایی -----------------------------------------------------------
$FF -i "$OUT/silent.mp4" -i "$OUT/music.m4a" -map 0:v:0 -map 1:a:0 \
  -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$ROOT/showreel.mp4"

rm -f "$OUT"/*.png "$OUT"/*.mp4 "$OUT"/*.m4a "$OUT"/*.txt "$OUT"/*.awk
echo "OK -> $ROOT/showreel.mp4"
