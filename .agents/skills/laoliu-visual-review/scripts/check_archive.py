"""Check this series' approved exports, with optional offline verification of the private archive."""
import argparse
import csv
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys

from check_subtitles import read_srt

ROOT = Path(__file__).resolve().parents[4]
SERIES = ROOT / "series/老刘的AI团队"
PLAN = SERIES / "系列策划"
R11 = SERIES / "序章-这一次轮到我自己了/定稿-R11"
PORTRAIT = R11 / "竖屏"
STEM = "序章·这一次轮到我自己了·R11·竖屏1080p"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def hashes(path):
    result = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        sha, name = line.split("  ", 1)
        require(re.fullmatch("[0-9a-f]{64}", sha) and name and name not in result
                and not Path(name).is_absolute() and ".." not in Path(name).parts,
                f"摘要或路径异常 {line}")
        result[name] = sha
    require(result, f"空清单 {path}")
    return result


class LibraryIndex(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = set()
        self.images = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "img":
            self.images.append(attrs.get("src", ""))
        elif tag == "a":
            self.links.append(attrs.get("href", ""))


def check_library_index(root, names):
    page = LibraryIndex()
    page.feed((root/"index.html").read_text(encoding="utf-8"))
    page.close()
    require(sorted(page.images) == sorted(names), "定稿缩览与清单不符")
    require(set(names) <= set(page.links), "缺少原图链接")
    for link in page.links:
        if link.startswith("#"):
            require(link[1:] in page.anchors, f"离线锚点无效 {link}")
            continue
        target = (root/link).resolve()
        require(not Path(link).is_absolute() and target.is_relative_to(root.resolve())
                and target.is_file(), f"离线链接无效 {link}")


def check_characters(root):
    # Only the digest of the approved manifest is stored in Git.
    manifest = root/"清单.tsv"
    require(digest(manifest) == "e12080dac4f870b86dbbc98ff23cbbbafa5344c6d1144d19f5bce9ed3266427d",
            "V2.0 定稿清单不符")
    with manifest.open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source, delimiter="\t"))
    for row in rows:
        image = root/row["文件"]
        require(image.resolve().is_relative_to(root.resolve())
                and digest(image) == row["SHA256"], f"原图不符 {image.name}")
    check_library_index(root, [row["文件"] for row in rows])
    print(f"人物形象库 V2.0 已核验 {len(rows)} 张原图和离线入口。")


def check_text(srt, header):
    cues = read_srt(srt, 501500)
    entries = re.findall(r'^\{(\d+),(\d+),"([^"]*)","([^"]*)"\},?$', header, re.M)
    require(len(cues) == len(entries) == 116, "字幕表与画内源应各有 116 条")
    for i, (cue, (start, end, first, second)) in enumerate(zip(cues, entries), 1):
        require(cue == (int(start), int(end), tuple(filter(None, (first, second)))),
                f"画内外字幕时码、断行或字词不一致，第 {i} 条")
    require("C 和 D 这两张订单" in "".join(cues[45][2]), "46 条须核对订单")
    require(all("工单" in "".join(cues[i - 1][2]) for i in [33, 35]), "保留生产工单语境")


def check_notes(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    expected = {f"{batch}-{i}" for batch, count in [(1, 9), (2, 3)] for i in range(1, count + 1)}
    require(len(rows) == len(expected) and {r["编号"] for r in rows} == expected, "审片批注缺号或重复")
    for r in rows:
        require(r["处理"] and r["复核"] and r["原话"], f"批注未闭环 {r['编号']}")
        mm, ss = map(int, r["定位"].split(":"))
        require(0 <= mm and 0 <= ss < 60 and (mm*60+ss)*30 == int(r["定位帧"]) < 15045,
                f"定位帧不匹配 {r['编号']}")
    return {f"原审片批注/R09-{int(r['定位'][:2])}_{r['定位'][3:]}.png" for r in rows}


def check_portrait_text(landscape, portrait, header):
    cues = read_srt(portrait, 501500)
    entries = re.findall(r'^\{(\d+),(\d+),\{(.+)\}\},?$', header, re.M)
    require(len(cues) == len(entries) == len(landscape) == 116, "竖版字幕条数异常")
    for i, (cue, original, entry) in enumerate(zip(cues, landscape, entries), 1):
        start, end, lines = entry
        require(cue == (int(start), int(end), tuple(json.loads("[" + lines + "]"))),
                f"竖屏画内外字幕不符，第 {i} 条")
        require(cue[:2] == original[:2] and
                "".join("".join(cue[2]).split()) == "".join("".join(original[2]).split()),
                f"横竖屏时码或文字不符，第 {i} 条")


def check_portrait_frames(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    require(len(rows) == 117, "竖屏检查段数异常")
    cursor = 0
    for n, row in enumerate(rows, 1):
        start, mid, last = (int(row[k]) for k in ("R11首帧=竖屏首帧", "中帧", "末帧"))
        require(int(row["检查段"]) == n and start == cursor and start <= mid <= last
                and round(float(row["首时刻秒"])*30) == start
                and round(float(row["尾止秒（不含）"])*30) == last+1, f"竖屏对时表第 {n} 段异常")
        cursor = last+1
    require(cursor == 15045, "竖屏逐镜检查未覆盖全片")


def check_portrait(srt):
    manifest = hashes(PORTRAIT/"竖屏校验.txt")
    require(len(manifest) == 30 and STEM+".mp4" in manifest, "竖屏定稿清单异常")
    sources = [name for name in manifest if name.startswith("工程/")]
    require(len(sources) == 9, "竖屏源文件数异常")
    for name in [*sources, "重建.zsh"]:
        require((PORTRAIT/name).is_file(), f"缺少竖屏工程 {name}")
    require(digest(PORTRAIT/(STEM+".srt")) == manifest[STEM+".srt"], "竖屏定稿字幕变化")
    check_portrait_text(read_srt(srt, 501500), PORTRAIT/(STEM+".srt"), (PORTRAIT/"工程/cues.hpp").read_text())
    check_portrait_frames(PORTRAIT/"逐镜对时.csv")


def check_docs():
    for page in [SERIES/"README.md", PLAN/"先看这里.md", PLAN/"系列总规划.md",
                 PLAN/"首季选集.html", PLAN/"序章-R11-审片案例.md", PLAN/"series-visual-v1.md"]:
        text = page.read_text()
        require("定稿-R11/README.md" in text, f"定稿入口缺失 {page.name}")
        require("R11 的片头、订单和停工段已经主编抽核，待老刘终审" not in text,
                f"终审状态过时 {page.name}")
    skill = Path(__file__).resolve().parents[1]
    character = skill/"references/character.md"
    require("标准形象库V2.0-定稿/index.html" in character.read_text(), "人物定稿目录缺失")
    for page in [SERIES/"README.md", PLAN/"先看这里.md", PLAN/"系列总规划.md",
                 PLAN/"series-visual-v1.md", PLAN/"series-visual-checklist.html", skill/"SKILL.md"]:
        links = re.findall(r'[("]([^()"\s]*references/character\.md)[)"]', page.read_text())
        require(links and all((page.parent/name).resolve() == character for name in links),
                f"人物取图入口错误 {page.name}")
    for page in [skill/"SKILL.md", *sorted((skill/"references").glob("*.md")),
                 R11.parent/"README.md", PORTRAIT/"README.md", R11/"README.md",
                 R11/"制作复盘.md", PLAN/"series-visual-checklist.html"]:
        for link in re.findall(r'\]\(([^)]+)\)|href="([^"]+)"', page.read_text()):
            url = (link[0] or link[1]).strip("<>")
            if ":" in url:
                continue
            name, _, anchor = url.partition("#")
            target = (page.parent/name).resolve() if name else page
            require(target.is_file(), f"{page.name} 缺少 {name}")
            if anchor:
                text = target.read_text()
                require(f'id="{anchor}"' in text or re.search(
                    rf"^#+ {re.escape(anchor)}\s*$", text, re.M), f"{page.name} 缺少锚点 {url}")


def check_source():
    srt = R11/"序章·R11.srt"
    locked = hashes(R11/"定稿校验.txt")
    require(len(locked) == 9 and locked[srt.name] == digest(srt), "锁定清单或 SRT 与定稿不符")
    code = R11/"工程"
    check_text(srt, (code/"fulltext.hpp").read_text())
    for name, phrases in {"yarn.hpp": ["色纺订单", "调出订单，再对照同一栏"],
                          "plates.hpp": ["我要全面整改！", "据当晚记录改写"]}.items():
        body = (code/name).read_text()
        require(all(t in body for t in phrases), f"缺少关键画面文字 {name}")
    for path in code.iterdir():
        if path.is_file():
            body = path.read_text()
            require("/Users/" not in body and "chat-scratch" not in body, f"工程引用个人路径 {path.name}")
    notes = check_notes(R11/"批注对照.csv")
    inventory = hashes(R11/"私有档案校验.txt")
    require(notes <= inventory.keys() and len(notes) == 11, "原批注图清单不全")
    for name, sha in locked.items():
        require(inventory.get("序章R11/"+name) == sha, f"成片与清单不符 {name}")
    check_portrait(srt)
    check_docs()
    print("通过｜入口、横竖屏各 116 条字幕、117 段对时、12 条批注与 11 张原图索引、横竖屏定稿摘要")
    return inventory


def check_media(root, inventory):
    for name, sha in inventory.items():
        path = root / name
        require(path.resolve().is_relative_to(root.resolve()) and digest(path) == sha,
                f"文件变化 {name}")
    print(f"通过｜私有库 {len(inventory)} 项 SHA-256")


def check_portrait_sources(root):
    def normalized(path):
        return [line.rstrip() for line in path.read_text().rstrip().splitlines()]

    for name in hashes(PORTRAIT/"竖屏校验.txt"):
        if name.startswith("工程/") or name == "重建.zsh":
            require(normalized(root/name) == normalized(PORTRAIT/name), f"竖屏工程偏离定稿 {name}")
    require((root/"检查/对时表.csv").read_text() == (PORTRAIT/"逐镜对时.csv").read_text(),
            "竖屏对时表偏离私有档案")


def check_movies(root):
    audio = []
    for video, profile, width, height in [
        (root/"序章R11/序章·R11·1080p.mp4", "High", 1920, 1080),
        (root/"序章R11/序章·R11·Mac兼容1080p.mp4", "Main", 1920, 1080),
        (root.with_name(root.name+"-竖屏")/(STEM+".mp4"), "High", 1080, 1920),
    ]:
        label = video.name
        data = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
                                                   "-of", "json", video]))
        v, a = data["streams"]
        require((v["codec_name"], v["profile"], v["width"], v["height"], v["r_frame_rate"],
                 int(v["nb_frames"])) == ("h264",profile,width,height,"30/1",15045), f"画面规格 {label}")
        require((a["codec_name"], a["channels"], int(a["sample_rate"])) == ("aac",2,48000)
                and all(float(s["duration"]) == 501.5 and float(s["start_time"]) == 0 for s in (v,a)),
                f"音轨或时长 {label}")
        cmd = ["ffmpeg","-nostdin","-v","error","-xerror","-i",video]
        subprocess.run(cmd+["-map","0:v:0","-map","0:a:0","-f","null","-"],check=True)
        audio.append(subprocess.check_output(cmd+["-map","0:a:0","-c:a","copy","-f","hash","-hash","sha256","-"]))
    require(len(set(audio)) == 1, "三个成片 AAC 载荷不一致")
    print("通过｜三个成片 1080p、全流解码、音轨相同",audio[0].decode().strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", type=Path, help="私有库中的序章-R11 目录")
    parser.add_argument("--characters", type=Path, help="私有库中的标准形象库V2.0-定稿目录")
    args = parser.parse_args()
    if args.characters:
        check_characters(args.characters)
    inventory = check_source()
    if args.media:
        check_media(args.media, inventory)
        portrait = args.media.with_name(args.media.name+"-竖屏")
        check_media(portrait, hashes(PORTRAIT/"竖屏校验.txt"))
        check_portrait_sources(portrait)
        check_movies(args.media)
    elif not args.characters:
        print("仅核仓库。用 --media 核序章，用 --characters 核人物库。")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
