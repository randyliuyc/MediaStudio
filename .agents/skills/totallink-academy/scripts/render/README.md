# ERP 课件 R03 模板重渲染工程

归档 2027-01-01：ERP-SCH-001《生产排程全景导览》按 R03 统一画面模板重渲染时使用的全部脚本与输入。模板与 CSP R03 一致：统一封面（品牌行 + 青条 + 两行大标题 + 信息条 + 右侧「本课核心主线」四行语义标签卡）、章节胶囊页眉、底部悬浮深色字幕胶囊（`rgba(14,36,49,.91)`，圆角 16，42px）。

## 目录

| 文件 | 作用 |
| --- | --- |
| `stage.html` | R03 模板舞台：每行旁白对应一帧画面（`render(ch, n)`） |
| `lines.txt` | 旁白逐句分行，空行分段＝章节（14 章 84 行 → 84 帧） |
| `timeline.json` | 已审定的音频对时与 152 条字幕（复用既有 `mix.wav` 时直接使用） |
| `capture.mjs` | Playwright 无头 Chrome 按 1920×1080 截 84 帧到 `frames/`，附版面溢出检查 |
| `blends.py` | 用相邻帧做 8 步平滑过渡，生成 `animation/i_{step}.png` 过场帧 |
| `assemble.py` | 只在改旁白/重对时时运行：从旁白母带切句、生成 `timeline.json`、SRT、`分轨/*.wav` |
| `encode.py` | 画字幕胶囊并编码两支 1080p 成片（`ERP-SCH-001.mp4` 带字幕、`-master.mp4` 无字幕），封面取 `frames/0.png` |
| `check_srt.py` | 校对 SRT 与 `timeline.json` 逐条一致 |
| `verify.py` | 两支成片全解码、音轨一致、响度/静音段、字幕胶囊对比度（新胶囊几何）取样，写 `verified.json` |
| `mobile.py` | 解码帧拼 390px 手机缩览与去色复核图 |
| `audio_engine.py` | `assemble.py` / `encode.py` 共用的音频与 SRT 工具 |

## 输入位置

- 字体：思源黑体 CN 三档 OTF，默认 `~/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训/字体/思源黑体CN/{shs-m,shs-b,shs-h}.otf`（`ACADEMY_FONTS_DIR` 可改）。
- Logo：仓库 `series/TotalLINK Suite 培训中心/assets/totallink-logo.png`。
- 混音：私有库 `…/TotalLINK Suite 操作培训/ERP/ERP-SCH-001/分轨/mix.wav`（`ACADEMY_MIX` 可改）；旁白母带路径见 `assemble.py`（`ACADEMY_NARRATION` 可改）。

## 运行（只重出画面与字幕）

```sh
# 需要：node + playwright（ACADEMY_NODE_MODULES 指向含 playwright 的 node_modules）、uv、ffmpeg/ffprobe
ACADEMY_NODE_MODULES=/path/to/node_modules bash .agents/skills/totallink-academy/scripts/render/run.sh
```

`run.sh` 把工程复制到 `/tmp/academy-render-XXXXXX` 工作目录后依次跑 `capture.mjs → blends.py → encode.py → check_srt.py → verify.py → mobile.py`，产物在工作目录 `ERP-SCH-001/`（`ERP-SCH-001.mp4`、`ERP-SCH-001-master.mp4`、`.srt`、`封面.jpg`、`verified.json`）。不要把中间产物直接产在仓库里（`*.png` 等在 `.gitignore` 中）。

需要改旁白或重新对时时，在工作目录先跑 `uv run --with pillow --with numpy --with scipy --with soundfile python -B assemble.py`（会重写 `timeline.json`、`.srt`、`分轨/`），再跑 `encode.py` 及后续步骤。

## 验收参考值（2027-01-01 成片）

- 84 帧、152 条字幕、15678 帧 / 627.12 秒；`-master` 与带字幕版音轨 SHA256 一致（`a084ab45…`）。
- `-16.0 LUFS`、峰值 `-3.7 dBFS`、无 >0.4s 静音段；字幕最小对比度 12.50:1；字幕外区域帧差 ≤ 6。

## 发布到本机私有库与线上

1. 旧版备份到私有库 `ERP/审看历史/ERP-SCH-001-R03/`。
2. 用新产物替换私有库 `ERP/ERP-SCH-001/`（成片、母版、`封面.jpg`、`核验记录.json`），`ERP-SCH-001.srt` 与 `脚本与分镜.md` 未变可保留。
3. 递增 `data/erp.js` 的 `mediaVersion`（如 `r04` → `r05`），由新封面重新生成 `assets/thumbs/ERP-SCH-001.jpg`（`sips -z 180 320`）。
4. 在 `scripts/academy/` 跑 `check_academy.py`、`ui_smoke.py` 与 `release_check.py` 生成白名单清单后再发布，见 `../academy/README.md` 与 `../../SKILL.md`。
