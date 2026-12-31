# 序章定稿 · 这一次，轮到我自己了

**R11 横竖屏定稿　2026 年 12 月 31 日。** [定稿及归档决定](item:748)沿用[交付件](item:745)。原话为“序章按照这一版定稿，做一次全面复盘，全面落库”。在横屏定稿和[竖屏全片交付](item:750)后，老刘明确“序章定稿，合并”。[本次确认](item:753)覆盖横屏普通版与 Mac 兼容版、[竖屏全片](竖屏/README.md)、各自的字幕与同一条声音。三份成片均为 08:21.500。第 01 集和首季排期维持原安排。本机保存，尚未发布，主题曲公开发行许可待核。

[制作复盘](制作复盘.md) ｜ [两批批注逐项对照](批注对照.csv) ｜ [同版字幕](序章·R11.srt) ｜ [序章案例](../../系列策划/序章-R11-审片案例.md) ｜ [系列规划](../../系列策划/系列总规划.md#review-current) ｜ [审片技能](../../../../.agents/skills/laoliu-visual-review/SKILL.md)

[竖屏版与复建](竖屏/README.md) ｜ [序章历史审片索引](../../系列策划/序章-历史审片索引.md)

## 从哪里取片

横屏 1920×1080 与竖屏 1080×1920 在私有库分目录存放。打开同级的 `序章-R11-竖屏` 取竖版 MP4 和 SRT。两个私有目录中保留的审片说明、历史补丁和旧状态按制作当时记录，现行决定以本页及[竖屏定稿说明](竖屏/README.md)为准。

在本机 MediaStudio 私有库的 `internal-selects/老刘的AI团队/序章-R11` 目录打开 `定稿导览.html`。下表路径均相对该目录。原交付目录中的“待终审”描述是审片时的历史状态，本页和[定稿决定](item:748)记录最终结果。

| 用途 | 归档位置 |
|---|---|
| 普通 1080p 母版 | `序章R11/序章·R11·1080p.mp4` |
| Mac 兼容 1080p | `序章R11/序章·R11·Mac兼容1080p.mp4` |
| SRT 与无损总混 | `序章R11/序章·R11.srt` 与 `序章R11/复建/R11.wav` |
| 原审片对照 | `序章R11/R11同步审片.html`，可和 R10 同点切换。原始两批图见 `原审片批注` |
| 实测与音频 | `序章R11/复审` 的逐帧映射、轨道检测、色值、响度、缩览和播放记录。五段上下句在 `序章R11/复听` |
| 复建输入 | `序章R10` 的两版底片、字幕及无损总混，`素材` 的源图、字库、三段重录、旁白、底轨和选曲依据 |
| 制作源文件 | 本目录的 [C++ 图解](工程/scene.cpp)、[人物与屏幕合成](工程/screens.py)、[混音](工程/mix.py)、[复绘与封装](工程/render.py)、[声画校验](工程/verify.py)和[连续运动检测](工程/recheck.py) |

## 从仓库根目录验证

以下命令使用横屏私有库以及同级的 `序章-R11-竖屏`。先核说明和字幕，再核原始摘要、三个成片的编码与同轨。

```sh
media="$HOME/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/老刘的AI团队/序章-R11"
checks=.agents/skills/laoliu-visual-review/scripts
python3 -B "$checks/check_archive.py"
python3 -B "$checks/test_archive.py"
python3 -B "$checks/check_archive.py" --media "$media"
```

前两条使用 Python 3.11 及以上版本的标准库。最后一条核对[私有档案摘要](私有档案校验.txt)，用 FFprobe 和 FFmpeg 完整解码，复核两个横屏版本与竖屏定稿的 AAC 载荷。私有素材不进入 Git。转机时私有目录和工程一起迁移，先校验后复建。

## 从全新目录复建

```sh
episode='series/老刘和他的AI团队/序章-这一次轮到我自己了/定稿-R11'
export PYTHON="$HOME/Library/Application Support/VoiceStudio/runtime/project/.venv/bin/python"
zsh "$episode/工程/重建.zsh" "$media" "$(mktemp -d)/R11"
```

沿用本机已安装的制作环境。可用同依赖的解释器替换 PYTHON。脚本在新目录生成两部完整影片、SRT、无损总混、五段复听和验片数据，最后与[九项锁定摘要](定稿校验.txt)比对。已存在的输出目录会被拒绝。旧审片增量包仅留作历史记录。

[本机复建记录](验收/复建记录.txt)对应 Apple Clang 17.0.0、Cairo 1.18.4、FreeType 2.14.3、FFmpeg 8.0.1、Python 3.11.16、PyAV 15.1.0、NumPy 2.2.6、SciPy 1.17.1、Pillow 13.0.0、soundfile 0.14.0、fontTools 4.63.0，编译使用 Apple Silicon Homebrew 路径。已核同机字节一致，异机编码器或字体栈变化需另验。

复建以 R10 已锁底片为起点。沿用镜头保留 R10 编码包，需要改变其内部剪辑时再回查对应早期工程。第 46 条使用批准的本机旁白音频。重建无需联网、模型或重新合成声音。
