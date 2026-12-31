#!/bin/zsh
# 只接受全新目录。复建后比对原始交付的已锁摘要。
set -euo pipefail
umask 077
here=${0:A:h}
[[ $# == 2 ]] || { echo '用法：zsh 重建.zsh 私有库路径 新输出目录'; exit 2; }
media=${1:A}
out=${2:A}
py=${PYTHON:-python3}
[[ ! -e $out && ! -L $out ]] || { echo '请为复建选择尚不存在的目录'; exit 2; }
[[ -d $media/素材 && -d $media/序章R10 ]]
unset PYTHONOPTIMIZE
mkdir "$out"
cd "$out"
mkdir 复审 复听 复建 复建/A
cp "$here"/*.{py,hpp,cpp} 复建/
cp "$here/../../../../../.agents/skills/laoliu-visual-review/scripts/check_subtitles.py" 复建/
cp "$here/../序章·R11.srt" .
ln -s "$media/素材" 素材
ln -s "$media/序章R10" 序章R10
clang++ -std=c++17 -O3 -I/opt/homebrew/include -I/opt/homebrew/include/cairo -I/opt/homebrew/include/freetype2 -L/opt/homebrew/lib -lcairo -lfreetype 复建/scene.cpp -o 复建/paint
for step in mix render verify metrics recheck review; do
  "$py" -B "复建/$step.py" 2>&1 | tee "复审/$step.log"
done
shasum -a 256 -c "$here/../定稿校验.txt"
