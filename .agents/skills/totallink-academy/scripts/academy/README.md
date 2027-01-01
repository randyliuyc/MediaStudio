# 培训中心自检、交互冒烟与发布核对

| 文件 | 用途 |
| --- | --- |
| `check_academy.py` | 静态自检：`data/*.js` 解析与校验（课号、课型、时长与 `seconds`、章节递增且在时长内、`mediaVersion`）、`index.html` 与 CSS 引用资产存在、每个 `data/*.js` 已被引入、目录缩略图 `assets/thumbs/<课号>.jpg`、岗位路径引用与覆盖、`recommended` 路径、重复/缺失元素 id、用户页面边界（不外露 `R03`、审片、内部台账字样）、字体子集字形覆盖（需 `fonttools`、`brotli`） |
| `test_academy.py` | 以上检查与发布核对的离线单元测试（只用临时目录） |
| `ui_smoke.py` | Playwright 交互冒烟：1440 / 1024 / 390 三档无横向溢出、课程目录无裁切、自托管字体与全部缩略图实际加载；倍速、剧场模式、章节当前态、页签与快捷入口、搜索与清除筛选、已学标记、内嵌 `?embed=1`；本地媒体可读时加测进度条、章节跳转与静音播放 |
| `release_check.py` | 发布前核对：按白名单生成 45 个文件的 SHA256 清单与状态 JSON；`--compare` 比对服务器清单；`--previous-state` 在媒体变更但未递增 `mediaVersion` 时报错 |

CI：`.github/workflows/academy-check.yml` 在培训中心或本技能目录变动（PR 与 push 到 main）时安装依赖并依次运行 `check_academy.py --strict`、`test_academy.py`、`ui_smoke.py`（无私有媒体，自动跳过播放项）。

## 本地运行

```sh
cd .agents/skills/totallink-academy/scripts/academy
uv run --with fonttools --with brotli python -B check_academy.py --strict
uv run --with fonttools --with brotli python -B test_academy.py
uv run --with playwright python -B ui_smoke.py --shots /tmp/academy-shots   # 默认 Chrome；也可 --base-url 测线上

# 发布前（本机私有媒体库只读）：
python3 -B release_check.py \
  --media-root "$HOME/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训" \
  --out /tmp/academy-manifest.txt --state-out /tmp/academy-state.json \
  --previous-state /tmp/academy-state-prev.json \
  --compare /tmp/server-manifest.txt
```

服务器清单生成：`cd /opt/totallink-academy/current && find . -type f | sed 's|^\./||' | sort | xargs sha256sum`。

`ui_smoke.py` 在没有私有媒体的机器上（如 CI）跳过播放类断言并在输出中标注 `SKIP`；加 `--require-media` 可强制要求媒体可读。
