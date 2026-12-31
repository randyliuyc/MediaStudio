#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
archive="../序章-R11"
if [[ ! -f "$archive/序章R11/序章·R11·1080p.mp4" ]]; then
    archive="${R11_ARCHIVE:?请设置 R11_ARCHIVE 为私有库序章-R11目录}"
fi
archive="${archive:A}"
dst="${1:?请指定新的空目录}"
mkdir -m 700 "$dst"
dst="${dst:A}"
cp -R 工程 "$dst"
cd "$dst"
mkdir 检查
ln -s "$archive/素材" 素材
ln -s "$archive/序章R11" 母版
ln -s "$archive/工程快照/series/老刘和他的AI团队/序章-这一次轮到我自己了/定稿-R11/工程" 原工程
printf '%s\n' '22277a3de2a8f00e8f51c1c034e88a3b58c0a42eb05734ec20a9d030091b461c  母版/序章·R11·1080p.mp4' | shasum -a 256 -c -
python_bin="${PYTHON:-$HOME/Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python}"
"$python_bin" -B 工程/sub.py > 检查/字幕.log
clang++ -std=c++17 -O3 -I/opt/homebrew/include -I/opt/homebrew/include/cairo -I/opt/homebrew/include/freetype2 -L/opt/homebrew/lib -lcairo -lfreetype -dynamiclib -fPIC -I原工程 工程/vertical.cpp -o 工程/libv.dylib
"$python_bin" -B 工程/render.py full > 检查/编码.log
"$python_bin" -B 工程/校验.py
