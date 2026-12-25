# 首集旁白

## 龙三叔 · 北京百炼

2026-12-22 对照阿里云 [音色列表](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list)、[模型地域](https://help.aliyun.com/zh/model-studio/qwen-audio-3-1-tts-flash)、[HTTP API](https://help.aliyun.com/zh/model-studio/qwen-audio-tts-http-api) 和 [指令控制](https://help.aliyun.com/zh/model-studio/non-realtime-tts-user-guide)。`qwen-audio-3.1-tts-flash` 支持北京的 `longsanshu_v3.1`，官方描述为沉稳质感男，支持指令。人文纪录片男中低音是本项目的目标听感，尚未实听。

- 北京端点为 `https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer`，以 JSON POST，使用 Bearer 鉴权。业务空间 ID 取自百炼控制台北京业务空间。
- `config/longsanshu.json` 中的模型与 input 参数配合试听文件的 text。单数 `instruction` 控制表达，WAV 24 kHz，语速和音调 1.0，音量 50，启用 AIGC 隐性标识。普通话省略 language_hints。
- [龙三叔首集试听 WAV](../build/longsanshu-32l6_v8e/龙三叔-瓷瓶里的鱼-试听.wav) 已完成。2026-12-22 首次调用在下载校验阶段停止，经另行授权后仅重新提交一次，收到 29 块音频及完成标记。服务返回的 WAV 使用流式占位长度，已按实际字节数修正 RIFF 和 data 长度，PCM 和 AIGC 标识均保持原样。
- 完整解码和听校通过。15.36 秒，24 kHz、16 bit 单声道，综合响度 −20.3 LUFS，真峰 −0.5 dBTP。声音沉稳温暖，问句克制，瓶颈、转心瓶和镂空未听出明显错读，句尾完整。句间停顿约 0.4–0.5 秒，长于原六句的 14.14 秒时段。用于正片前需重新对时并预留混音峰值余量。
- 若调用前已开通且模型支持[推理日志](https://help.aliyun.com/zh/model-studio/model-log)，在北京百炼「运维管理 → 模型日志 → 推理日志」找到本次响应。链接有效期为 24 小时。在本机项目根目录运行 `python3 scripts/longsanshu.py --recover`，按提示在终端内粘贴该响应中的 `output.audio.url`，输入不回显。只下载已有音频，无合成请求。不要把签名链接发到聊天或放入命令参数。默认审计日志不含响应，事后开启推理日志无法追溯。
- 合成采用 SSE 直接接收音频块，在 stop 事件后校验 WAV。如需下载，只使用同一次返回的北京 OSS 地址，强制 HTTPS，禁止重定向，不附带密钥。12 项离线测试已通过。试听不改变原片。外发前按百炼服务条款及目标平台规则核实授权与标识。

## 本机预设男声

`配音/男声版` 的 4 段 G 开头 WAV 是入选原声。`plan.py` 保存切点、目标起点和时长、增益，`master.py` 输出 18 条浮点干声分句及最终混音。分句为限幅前信号，峰值可超过 0 dBFS，试听宜降低增益。`配音/music.wav` 是未做旁白闪避的原配乐，原始数组为 `男声版/music.npy`。

如需重新生成录音，在项目根目录另建 Apple Silicon 原生 Python 3.13 环境，预留约 2.31 GB 权重及安装空间。以下下载仅用于主动重录，正常复建不需要。

```sh
python3.13 -m venv .venv-mlx
.venv-mlx/bin/python -m pip install -r voices/requirements-mlx.txt
.venv-mlx/bin/hf download mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-4bit --revision f35faf19b0cc2160865af64ecf0f22f83d335135 --local-dir voices/model
.venv-mlx/bin/python scripts/build.py uncle
```

脚本按 `授权记录/model-hashes.log` 校验两份权重后离线推理。固定组合、提示和种子不能保证重新生成的停顿和音色完全一致，须重校切点。原仓库信息及许可标记在 `授权记录/model.json`，历史听校说明在 `验收/男声版/男声版验收.txt`。本次未重新下载模型或重录。
