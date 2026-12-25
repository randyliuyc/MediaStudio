#!/bin/zsh
set -eu
set -o pipefail
cd "${0:A:h}"
work=${1:-$(mktemp -d /private/tmp/hoprings.XXXXXX)}
export TMPDIR="$work" CLANG_MODULE_CACHE_PATH="$work/modules"
clang++ -Wno-c++11-narrowing -std=c++17 -O3 -ffast-math film.cpp -o "$work/film"
times=($(python3.14 -c 'print(*(max(0.72,t/30) for t in range(270)))'))
"$work/film" 2304 $times | ffmpeg -loglevel error -y -f rawvideo -framerate 30 -pix_fmt rgb24 -s 2304x1728 -i - -loop 1 -framerate 30 -i ../20261222/78d4f0e32014635544891567e53cf8c5.jpg -filter_complex "[0:v]scale=1440:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709[ani];[1:v]scale=1440:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709[still];[ani][still]blend=all_expr='if(lte(N,32),B,A)':shortest=1" -frames:v 270 -c:v libx264 -profile:v high -level 4.1 -crf 15 -preset fast -pix_fmt yuv420p -color_range tv -color_primaries bt709 -color_trc bt709 -colorspace bt709 -an "$work/visual.mp4"
python3.14 score.py "$work/score.wav"
ffmpeg -v error -y -i "$work/visual.mp4" -i "$work/score.wav" -c:v copy -af "volume=5dB,alimiter=limit=0.82:attack=4:release=45:level=false:latency=1" -c:a aac -b:a 192k -ar 48000 -movflags +faststart -metadata title="再跳一个圈" -metadata comment="根据家庭照片创作的原创三维动画演绎" "再跳一个圈.mp4"
