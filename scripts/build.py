"""在独立目录复建 EP001，所有源文件只读。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EP = ROOT / "series/古物是怎么做出来的/EP001-瓷瓶里的鱼为什么会游"
FIRST = EP / "配音/首版"
MALE = EP / "配音/男声版"
ART = EP / "动画"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify_archive():
    entries = (EP / "验收/迁移.sha256").read_text().splitlines()
    for entry in entries:
        expected, name = entry.split("  ", 1)
        if digest(EP / name) != expected:
            raise SystemExit(f"归档文件已变化或损坏 {name}")
    print(f"{len(entries)} 个归档文件 SHA-256 与源文件相符")


def inspect(video):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", video
    ]))
    v, a = info["streams"]
    if (v["width"], v["height"], v["nb_frames"], v["r_frame_rate"], v["codec_name"],
        a["codec_name"], a["sample_rate"], a["channels"]) != (
        1080, 1920, "1125", "25/1", "h264", "aac", "48000", 1
    ) or any(float(s["duration"]) != 45 for s in (v, a)):
        raise SystemExit(f"规格不符 {video.name}")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", video,
                    "-map", "0:v", "-map", "0:a", "-f", "null", "-"], check=True)
    stream = subprocess.check_output(["ffmpeg", "-v", "error", "-i", video,
                                      "-map", "0:v:0", "-c", "copy", "-f", "hash",
                                      "-hash", "sha256", "-"], text=True).strip()
    print(f"{video.name} 1080×1920 H.264 1125 帧 25fps AAC 单声道 48kHz 双轨 45s 全解码通过 {stream}")
    return stream


def export_subtitles(path):
    # 与 film.sub 一样在第一个满足条件的帧切换。
    def stamp(t):
        # 直接比较帧时间，避免小数乘以帧率后舍入到前一帧。
        ms = next(k for k in range(1126) if k / 25 >= t) * 40
        return f"00:00:{ms // 1000:02},{ms % 1000:03}"

    lines = json.loads((path.parent / "cue.json").read_text())
    with path.open("x", encoding="utf-8") as out:
        for i, (start, end, text) in enumerate(lines):
            stop = min(end + .23, lines[i + 1][0] - .06 if i + 1 < len(lines) else 45)
            print(i + 1, f"{stamp(start - .06)} --> {stamp(stop)}", text.rstrip("。，"), "", sep="\n", file=out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["preview", "mix", "full", "verify", "tingting", "uncle"])
    args = p.parse_args()
    if args.mode == "verify":
        verify_archive()
        hashes = [inspect(EP / "成片" / f"瓷瓶里的鱼为什么会游{x}.mp4") for x in ("", "-男声版")]
        if hashes[0] != hashes[1]:
            raise SystemExit("两版视频流不同")
        return

    base = ROOT / "build"
    base.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=args.mode + "-", dir=base))
    male = work / "male"
    male.mkdir()
    print(work, flush=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    env.pop("DASHSCOPE_API_KEY", None)

    def run(script, *params, cwd=work):
        subprocess.run([sys.executable, "-B", script, *params], cwd=cwd, check=True, env=env)

    def compare(path, old):
        h = digest(path)
        print(path.name, h, "完全一致" if h == digest(old) else "与原件不同，请复核")

    shutil.copyfile(EP / "文案/lines.json", work / "lines.json")
    shutil.copyfile(EP / "文案/cue.json", work / "cue.json")
    export_subtitles(work / "字幕.srt")
    if args.mode == "tingting":
        run(FIRST / "speak.py")
        return
    if args.mode == "uncle":
        run(MALE / "perform.py", ROOT / "voices/model", cwd=male)
        return
    if args.mode in ("preview", "full"):
        shutil.copyfile(EP / "原始素材/npm.png", work / "npm.png")
        run(ART / "film.py")
        compare(work / "cover.png", EP / "成片/瓷瓶里的鱼会游.png")
        if args.mode == "preview":
            return

    for i in range(18):
        shutil.copy(FIRST / f"v{i}.aiff", work)
    run(FIRST / "score.py")
    for name in ("sound.wav", "vo.wav"):
        compare(work / name, FIRST / name)
    if json.loads((work / "cue.json").read_text()) != json.loads((EP / "文案/cue.json").read_text()):
        raise SystemExit("分句时间与归档字幕不一致，请核对 lines.json 与原声")
    for path in MALE.glob("G*.wav"):
        shutil.copy(path, male)
    run(MALE / "music.py", cwd=male)
    run(MALE / "master.py", cwd=male)
    for name in ("master.wav", "master-times.json", "music.npy"):
        compare(male / name, MALE / name)
    run(ROOT / "scripts/check_exports.py", work)
    if args.mode == "mix":
        return

    run(ART / "film.py", "render")
    orig = work / "review.mp4"
    dub = male / "male.mp4"
    subprocess.run(["ffmpeg", "-n", "-nostdin", "-v", "error", "-i", orig,
                    "-i", male / "master.wav", "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", dub], check=True, env=env)
    if inspect(orig) != inspect(dub):
        raise SystemExit("重建两版视频流不同")
    compare(orig, EP / "成片/瓷瓶里的鱼为什么会游.mp4")
    compare(dub, EP / "成片/瓷瓶里的鱼为什么会游-男声版.mp4")
    run(ART / "check.py")
    run(ART / "windowcheck.py")
    run(MALE / "sync.py", cwd=male)


if __name__ == "__main__":
    main()
