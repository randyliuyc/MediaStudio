#!/usr/bin/env bash
# ERP-SCH-001 R03 统一模板重渲染（默认复用现有混音分轨，只重出画面与字幕）。
# 环境变量：ACADEMY_NODE_MODULES（含 playwright 的 node_modules 目录）、ACADEMY_FONTS_DIR、
#           ACADEMY_MIX、ACADEMY_LOGO、ACADEMY_WORK（默认 mktemp -d /tmp/academy-render.XXXXXX）
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
FONTS_DEFAULT="$HOME/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/字体/思源黑体CN"
MIX_DEFAULT="$HOME/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/ERP/ERP-SCH-001/分轨/mix.wav"
LOGO_DEFAULT="$HERE/../../../../../series/TotalLINK Suite 培训中心/assets/totallink-logo.png"
WORK="${ACADEMY_WORK:-$(mktemp -d /tmp/academy-render.XXXXXX)}"
mkdir -p "$WORK/ERP-SCH-001/分轨"
cp "$HERE"/stage.html "$HERE"/lines.txt "$HERE"/timeline.json "$HERE"/capture.mjs "$HERE"/blends.py \
   "$HERE"/assemble.py "$HERE"/encode.py "$HERE"/check_srt.py "$HERE"/verify.py "$HERE"/mobile.py \
   "$HERE"/audio_engine.py "$WORK/"
cp "${ACADEMY_LOGO:-$LOGO_DEFAULT}" "$WORK/totallink-logo.png"
cp "${ACADEMY_MIX:-$MIX_DEFAULT}" "$WORK/ERP-SCH-001/分轨/mix.wav"
if [ -n "${ACADEMY_NODE_MODULES:-}" ]; then ln -sfn "$ACADEMY_NODE_MODULES" "$WORK/node_modules"; fi
export ACADEMY_FONTS_DIR="${ACADEMY_FONTS_DIR:-$FONTS_DEFAULT}"
cd "$WORK"
node capture.mjs
uv run --quiet --with pillow python -B blends.py
uv run --quiet --with pillow --with numpy --with scipy --with soundfile python -B encode.py
uv run --quiet --with pillow --with numpy --with scipy --with soundfile python -B check_srt.py
uv run --quiet --with pillow --with numpy python -B verify.py
uv run --quiet --with pillow python -B mobile.py
echo "RENDER WORKDIR: $WORK"
ls -la "$WORK/ERP-SCH-001"
