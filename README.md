# MediaStudio · 古物是怎么做出来的

[TotalLINK Suite 培训中心](series/TotalLINK%20Suite%20培训中心/README.md) · [打开课程中心](series/TotalLINK%20Suite%20培训中心/index.html)

首集位于 [EP001-瓷瓶里的鱼为什么会游](series/古物是怎么做出来的/EP001-瓷瓶里的鱼为什么会游/)。`成片` 保留原交付，`原始素材/npm.png` 是馆图，`文案` 含分句、字幕时间和 SRT，`动画` 含画面与抽帧脚本。两版音源、混音和配乐在 `配音`，来源和复建记录见 `授权记录`、`验收/复建`。历史证据保留旧路径，脚本只读本项目素材。

## 从已选录音复建

在项目根目录运行。验证环境为 Apple Silicon、Python 3.15.2、FFmpeg / ffprobe 8.0.1（libx264、AAC）。画面依赖 macOS 苹方、宋体、AdobeRGB1998.icc。不同字体或编码器版本可能改变文件哈希。每次输出到新的 `build/` 子目录。

```sh
python3 scripts/build.py verify
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build.py full
```

`verify` 核对归档及原片解码。将 `full` 换成 `preview` 可看封面和分镜，换成 `mix` 可单独重混两版。`full` 另生成 `review.mp4` 和 `male/male.mp4` 并检查字幕、画面和音轨。复用时按集复制目录并调整 `scripts/build.py` 的 EP、片名及对应脚本。首集为 45 秒、18 句，改稿后要同步调整 lines.json、cue.json、男声 plan.py 和动画时间。

## 在 MediaStudio 里选通道

在 Orca 打开本项目根目录的 Codex 对话，每次只提一个生成请求。例如「用百炼套餐给我写一份 15 秒的竹编工艺文字分镜」。也可以直接输入 `$mediastudio-token-plan 用套餐让龙辉焱杏试听一句“清晨，阳光照进了小院。”`。这些请求会消耗套餐额度。仅询问用法不触发生成。

| 通道 | 任务和模型 | 如何辨认 |
| --- | --- | --- |
| Token Plan | 选题、文案或文字分镜用 `qwen3.8-flash`，一张文生图用 `qwen-image-3.0-pro`，一句试听用 `qwen-audio-3.0-tts-plus` | 显示 Token Plan、套餐专属域名和模型，文件在 `build/token-plan-*/` |
| 普通百炼（北京，按量） | 龙三叔 `longsanshu_v3.1` 配 `qwen-audio-3.1-tts-flash` | 脚本显示普通百炼（按量），文件在 `build/longsanshu-*/` |

套餐出错直接停止，绝不自动转按量。详见[套餐使用、通道隔离和实测记录](TOKEN_PLAN.md)及[套餐男声试听](build/token-plan-i0sx1avy/试听.wav)。本项目的两条通道都只从项目根目录 `.env` 取对应配置，格式见 [.env.example](.env.example)。不会使用终端环境变量覆盖项目配置。不要用示例覆盖已有的 `.env`。

## 龙三叔试听（普通百炼，按量）

1. 在本地编辑器打开根目录 `.env`（权限 600），等号后填入北京的 `DASHSCOPE_API_KEY` 和业务空间 ID `DASHSCOPE_WORKSPACE_ID`，每行一项，无需引号。别将密钥贴入聊天、命令行、日志或共享文件。
2. `python3 scripts/longsanshu.py` 离线预览。确认允许向北京百炼发送 [试听稿](voices/龙三叔试听.txt) 和 [指令](config/longsanshu.json) 并接受可能的费用后，执行 `python3 scripts/longsanshu.py --send`。成功后打印本地 WAV 位置。前六句原版约 14.14 秒，实长以生成结果为准。

仅需 Python 3.11+ 标准库。`python3 -B scripts/test_longsanshu.py` 执行离线模拟。接口核对和限制见 [配音说明](voices/README.md)。

## 可选重录与许可

归档复建无需模型或联网。系统 Tingting 重录用 `python3 scripts/build.py tingting`。男声 Uncle_Fu 的固定权重与指令见 [配音说明](voices/README.md)。重录另存，需重新听校和对时。

目前仅供私下审看。馆图署名、CC BY 4.0 链接和改动说明见成片目录发布配文。该许可仅适用于所述馆藏资料。发布前须分别确认系统音色、模型输出或百炼音色的使用条件及合成标识要求，不能将模型仓库许可视为声音商用授权。
