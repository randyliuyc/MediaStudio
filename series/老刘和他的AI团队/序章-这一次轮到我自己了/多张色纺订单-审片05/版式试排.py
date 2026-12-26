"""Render three selected excerpts from review 05, leaving all source files intact."""

from functools import lru_cache
from io import BytesIO
from math import ceil, hypot
from pathlib import Path
import json
import subprocess

from fontTools.ttLib import TTCollection
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
OUT = WORK / "版式试排"
MASTER = WORK / "成片/这一次，轮到我自己了·序章·审片05.mp4"
ASSETS = WORK / "素材/影像"
TIMELINE = WORK / "配音/05实际时间轴.json"
OUTPUT = OUT / "序章05·版式试排·37秒.mp4"
SIZE = 1280, 720
FPS = 30
# First and last frame indexes, end exclusive. All offsets refer to review 05.
EXCERPTS = ((662, 904), (1405, 1525), (4475, 5228))
PAIRS = (690, 1440, 4530, 4820, 5010, 5160)

PAPER, INK, MUTED = "#f4f5f0", "#152c33", "#41585d"
LINE, BLUE, TEAL = "#bdcbc5", "#245873", "#174941"
WHITE, YARN = "#fffefa", "#788e95"
TAGS = "甲乙丙丁"
COLORS = ("#17604c", "#82521f", "#2e5877", "#79445c")
WASHES = ("#e2eee5", "#f2e7d4", "#e2ebf4", "#efe2ea")
FACES = ("PingFangSC-Medium", "PingFangSC-Semibold")
SPLITS = {
    "过去，到一家企业，老刘常跟人家坐在一起，梳理业务流程。": "过去，到一家企业，|老刘常跟人家坐在一起，梳理业务流程。",
    "假设这四张单，前纺条件都合得上，需要的粗纱规格也一样。": "假设这四张单，前纺条件都合得上，|需要的粗纱规格也一样。",
    "前面合起来做，交货的时候，每张单做了多少，还得分得清。": "前面合起来做，交货的时候，|每张单做了多少，还得分得清。",
}


def local_faces():
    """Resolve by PostScript name, independent of the local TTC face order."""
    system = Path("/System/Library")
    choices = [system / "Fonts/PingFang.ttc",
               *sorted((system / "AssetsV2").glob("com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc"))]
    for path in choices:
        if not path.is_file():
            continue
        with TTCollection(path, lazy=True) as collection:
            indexes = {face["name"].getDebugName(6): i for i, face in enumerate(collection.fonts)}
            if any(name not in indexes for name in FACES):
                continue
            matched = {}
            for name, weight in zip(FACES, (500, 600), strict=True):
                i = indexes[name]
                face = collection.fonts[i]
                assert face["OS/2"].usWeightClass == weight
                matched[name] = path, i, set(face.getBestCmap())
                print(f"{name} · TTC face {i} · OpenType {weight}", flush=True)
            return matched
    raise RuntimeError("The two PingFang SC faces are required for the typography preview.")


@lru_cache(maxsize=1)
def faces():
    return local_faces()


@lru_cache(maxsize=40)
def font(size, bold=False):
    path, index, _ = faces()[FACES[bold]]
    return ImageFont.truetype(path, size=size, index=index)


def text(d, point, words, size, bold=False, fill=INK, anchor="lt"):
    _, _, cmap = faces()[FACES[bold]]
    missing = {c for c in words if ord(c) not in cmap}
    if missing:
        raise ValueError(f"Missing glyphs in {FACES[bold]}: {sorted(missing)}")
    d.text(point, words, fill=fill, font=font(size, bold), anchor=anchor)


def badge(d, words, *, dark=True):
    width = round(d.textlength(words, font=font(33))) + 28
    d.rounded_rectangle((1218-width, 34, 1218, 87), 4, fill=TEAL if dark else "#f8faf5")
    text(d, (1204, 44), words, 33, fill=WHITE if dark else TEAL, anchor="rt")


@lru_cache(maxsize=12)
def photo(name, size, focal, overscan=1):
    with Image.open(ASSETS / f"{name}.png") as source:
        full = tuple(round(v * overscan) for v in size)
        image = ImageOps.fit(source.convert("RGB"), full, centering=focal)
    x, y = (round((a-b)*f) for a, b, f in zip(full, size, focal, strict=True))
    return image.crop((x, y, x+size[0], y+size[1]))


@lru_cache(maxsize=1)
def shade():
    mask = Image.new("L", (1, 720))
    stops = ((0, 0), (514, 0), (555, 84), (589, 177), (634, 221), (719, 247))
    values = []
    for (top, begin), (bottom, end) in zip(stops, stops[1:]):
        for y in range(top, bottom):
            t = (y-top)/(bottom-top)
            values.append(round(begin+(end-begin)*t*t*(3-2*t)))
    mask.putdata([*values, stops[-1][1]])
    return mask.resize(SIZE)


def cap(d, words, *, on_photo=False):
    if not words:
        return
    scheduled = SPLITS.get(words)
    lines = scheduled.split("|") if scheduled else [words]
    assert "".join(lines) == words
    size = 39 if on_photo else 36
    if any(d.textlength(line, font=font(size)) > 1152 for line in lines):
        raise ValueError(f"Caption exceeds safe width: {words}")
    if not on_photo:
        d.line((64, 607, 1216, 607), fill=LINE, width=1)
    step = 47 if on_photo else 44
    top = 680-size-step*(len(lines)-1)
    for i, line in enumerate(lines):
        text(d, (640, top+i*step), line, size,
             fill=WHITE if on_photo else INK, anchor="mt")


def meeting(frame, words):
    base = photo("meeting", SIZE, (.82, .52), 1.14)
    z = 1 + .052 * (frame-658)/(775-658-1)
    w, h = (value/z for value in SIZE)
    region = ((1280-w)/2, (720-h)/2, (1280+w)/2, (720+h)/2)
    image = base.transform(SIZE, Image.Transform.EXTENT, region, Image.Resampling.BICUBIC)
    image.paste("#13242c", (0, 0, *SIZE), shade())
    d = ImageDraw.Draw(image)
    badge(d, "AI 情境 · 样品盒", dark=False)
    cap(d, words, on_photo=True)
    return image


def title(question, words):
    image = Image.new("RGB", SIZE, "#eff2ec")
    if question:
        image.paste(photo("meeting", (726, 607), (.55, .53)), (554, 0))
    else:
        image.paste(photo("mill", (726, 720), (.76, .52)), (554, 0))
    d = ImageDraw.Draw(image)
    d.line((553, 0, 553, 607 if question else 720), fill="#8fa69d")
    d.line((64, 180, 119, 180), fill=TEAL, width=2)
    badge(d, "AI 情境示意", dark=False)
    if question:
        text(d, (64, 114), "老刘过去常问", 30, True, TEAL)
        for i, line in enumerate(("如何利用新的", "信息技术手段", "帮助企业改善管理？")):
            text(d, (60, 213+75*i), line, 52, True)
        cap(d, words)
    else:
        text(d, (64, 66), "老刘和他的 AI 团队", 27, fill=MUTED)
        text(d, (65, 191), "序章", 22, True, TEAL)
        for y, line in zip((252, 336), ("这一次，", "轮到我自己了"), strict=True):
            x = 60
            for char in line:
                text(d, (round(x), y), char, 68, True)
                x += d.textlength(char, font=font(68, True))-1.8
    return image


def block(d, box, color=WHITE, outline=LINE):
    d.rounded_rectangle(box, 8, fill=color, outline=outline, width=2)


def token(d, order, x, cy, size=40):
    half = size//2 + 8
    block(d, (x, cy-half, x+2*half, cy+half), WASHES[order], WASHES[order])
    text(d, (x+half, cy-size//2), TAGS[order], size, True, COLORS[order], "mt")


def reveal(frame, start, length=20):
    p = min(1, max(0, (frame-start)/length))
    return p*p*(3-2*p)


def wire(d, points, amount, color=BLUE, width=4):
    """Trace the paths progressively, with fixed nodes and readable labels."""
    pairs = list(zip(points, points[1:]))
    lengths = [hypot(b[0]-a[0], b[1]-a[1]) for a, b in pairs]
    budget = sum(lengths)*amount
    for (a, b), length in zip(pairs, lengths, strict=True):
        if budget <= 0:
            break
        part = min(1, budget/length)
        tip = tuple(round(x+(y-x)*part) for x, y in zip(a, b, strict=True))
        d.line((a, tip), fill=color, width=width)
        budget -= length
    if amount >= 1 and points[-1][0] > points[-2][0]:
        x, y = points[-1]
        d.line(((x-13, y-8), (x, y), (x-13, y+8)), fill=color, width=width, joint="curve")


def diagram(frame, words):
    image = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(image)
    if frame < 4779:
        roving = frame >= 4652
        picture = "roving-final" if roving else "fibers"
        heading = "合做到同一批粗纱" if roving else "四张单，共用前纺"
        detail = "四张原单仍随批次保留" if roving else "同色纱线 · 逐单核对前纺条件"
        image.paste(photo(picture, (437, 286), (.55, .51)), (779, 227))
        text(d, (779, 528), "粗纱卷装情境" if roving else "并条 · 棉条情境", 34, fill=MUTED)
        block(d, (404, 247, 741, 499), "#e5efec", "#7d9e96")
        text(d, (433, 292), "共用前纺", 45, True, TEAL)
        text(d, (433, 359), "拌棉 · 梳棉 · 并条", 32, fill=MUTED)
        text(d, (433, 426), "同规格粗纱", 40, True)
        for i, y in enumerate((262, 334, 406, 478)):
            token(d, i, 64, y, 38)
            d.line((145, y, 203, y), fill=YARN, width=5)
            wire(d, ((212, y), (287, y), (287, 373)), reveal(frame, 4477+5*i), COLORS[i])
        wire(d, ((287, 373), (391, 373)), reveal(frame, 4491))
        initial_source = "工序示意 · 含 AI 情境"
    elif frame < 4967:
        heading, detail = "细纱按纱支分三路", "同一前纺批次 · 原单标记随任务保留"
        block(d, (65, 305, 380, 458), "#e5efec", "#7d9e96")
        text(d, (90, 334), "共用前纺", 42, True, TEAL)
        text(d, (90, 396), "同规格粗纱", 36)
        for i, (cy, roman) in enumerate(zip((261, 380, 499), "ⅠⅡⅢ", strict=True)):
            wire(d, ((380, 381), (451, 381), (451, cy), (535, cy)), reveal(frame, 4780+8*i))
            block(d, (553, cy-46, 1215, cy+46))
            text(d, (583, cy-25), f"纱支 {roman}", 47, True)
            token(d, i, 925, cy, 48)
            if i == 2:
                token(d, 3, 1049, cy, 48)
        initial_source = "工序与追溯示意"
    elif frame < 5073:
        heading, detail = "到贴外箱标签，丙丁才分开", "成纱和筒装要求相同"
        block(d, (64, 280, 432, 511), "#e5efec", "#7d9e96")
        text(d, (98, 320), "共用纱支 Ⅲ", 48, True)
        token(d, 2, 117, 443, 48)
        token(d, 3, 246, 443, 48)
        text(d, (734, 211), "外箱标签", 42, True, TEAL)
        for i, cy in enumerate((328, 485), 2):
            wire(d, ((432, 396), (550, 396), (550, cy), (698, cy)),
                 reveal(frame, 4972+(i-2)*4), COLORS[i], 6)
            block(d, (724, cy-55, 1215, cy+55), WASHES[i], WASHES[i])
            text(d, (754, cy-27), f"标签 {TAGS[i]}", 52, True, COLORS[i])
        initial_source = "工序与追溯示意"
    else:
        heading, detail = "交货时回到四张原单", "沿外箱标签核对每张单的数量"
        for i, y in enumerate((241, 330, 419, 508)):
            block(d, (64, y-36, 468, y+36), WASHES[i], WASHES[i])
            block(d, (760, y-36, 1215, y+36), WASHES[i], WASHES[i])
            text(d, (89, y-23), f"外箱标签 {TAGS[i]}", 44, True, COLORS[i])
            text(d, (793, y-23), f"原单 {TAGS[i]}", 44, True, COLORS[i])
            wire(d, ((480, y), (738, y)), reveal(frame, 5076+8*i), COLORS[i])
        initial_source = "工序与追溯示意"
    text(d, (64, 47), "色纺 / 合流与分支", 24, True, TEAL)
    text(d, (64, 96), heading, 52, True)
    text(d, (64, 168), detail, 34, fill=MUTED)
    badge(d, initial_source)
    cap(d, words)
    return image


def render(frame, cues):
    words = next((cue["text"] for cue in cues
                  if ceil(cue["start"]*FPS/1000) <= frame < ceil(cue["end"]*FPS/1000)), "")
    if frame < 775:
        return meeting(frame, words)
    if frame < 904:
        return title(True, words)
    if 1405 <= frame < 1525:
        return title(False, words)
    return diagram(frame, words)


def audio_edit():
    pieces = []
    for i, (a, b) in enumerate(EXCERPTS):
        start, end = a*1600, b*1600
        duration = end-start
        pieces.append(f"[1:a]aresample=48000,atrim=start_sample={start}:end_sample={end},"
                      f"asetpts=PTS-STARTPTS,afade=t=in:ss=0:ns=960,"
                      f"afade=t=out:ss={duration-960}:ns=960[a{i}]")
    return ";".join(pieces) + ";" + "".join(f"[a{i}]" for i in range(len(pieces))) + \
        f"concat=n={len(pieces)}:v=0:a=1[a]"


def decoded_frame(video, frame):
    output = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{frame/FPS:.9f}", "-i", str(video), "-frames:v", "1",
        "-vf", "scale=390:-2:flags=lanczos", "-threads", "1", "-c:v", "png", "-f", "image2pipe", "-"
    ])
    return Image.open(BytesIO(output)).convert("RGB")


def contact_sheet():
    cells = ("亮底字幕", "片名", "共用前纺", "三路细纱", "丙丁分开贴签", "回查原单")
    sheet = Image.new("RGB", (820, len(PAIRS)*258+46), PAPER)
    d = ImageDraw.Draw(sheet)
    text(d, (10, 15), "审片 05 原版 · 390 px", 18, True)
    text(d, (420, 15), "版式试排 · 390 px", 18, True)
    for i, (frame, name) in enumerate(zip(PAIRS, cells, strict=True)):
        a = 0
        for start, stop in EXCERPTS:
            if start <= frame < stop:
                a += frame-start
                break
            a += stop-start
        y = 46+i*258
        seconds = frame/FPS
        text(d, (10, y), f"{int(seconds//60):02d}:{seconds%60:06.3f}  {name}", 16)
        sheet.paste(decoded_frame(MASTER, frame), (10, y+24))
        sheet.paste(decoded_frame(OUTPUT, a), (420, y+24))
    sheet.save(OUT/"手机同帧对照·390px.jpg", quality=94)
    # A stacked view retains about 390 screen pixels per frame on a phone.
    phone = Image.new("RGB", (390, len(PAIRS)*500), PAPER)
    d = ImageDraw.Draw(phone)
    for i, name in enumerate(cells):
        source_y = 46+i*258
        y = i*500
        text(d, (8, y+8), f"{name} · 审片 05 原版", 17, True)
        phone.paste(sheet.crop((10, source_y+24, 400, source_y+244)), (0, y+31))
        text(d, (8, y+259), f"{name} · 版式试排", 17, True)
        phone.paste(sheet.crop((420, source_y+24, 810, source_y+244)), (0, y+280))
    phone.save(OUT/"手机顺看·390px.jpg", quality=94)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads(TIMELINE.read_text())
    assert data["fps"] == FPS
    cues = [cue for section in data["sections"] if section["id"] in {"03", "12", "13"}
            for cue in section["cues"]]
    temporary = OUTPUT.with_suffix(".partial.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgb24",
           "-video_size", "1280x720", "-framerate", str(FPS), "-i", "pipe:0", "-i", str(MASTER),
           "-filter_complex", audio_edit(), "-map", "0:v", "-map", "[a]", "-c:v", "libx264",
           "-preset", "fast", "-threads", "5", "-crf", "18", "-vf", "scale=out_color_matrix=bt709",
           "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a",
           "aac", "-b:a", "192k", "-movflags", "+faststart", str(temporary)]
    faces()
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for start, stop in EXCERPTS:
            for frame in range(start, stop):
                encoder.stdin.write(render(frame, cues).tobytes())
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("FFmpeg could not encode the preview.")
    temporary.replace(OUTPUT)
    contact_sheet()


if __name__ == "__main__":
    main()
