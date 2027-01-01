"""TotalLINK Suite 培训中心静态自检（无网络、无私有媒体依赖）。

检查 data/*.js 课程注册、岗位路径、index.html 与静态资产引用、课程缩略图、
用户页面边界（不外露 R03/审片/内部台账），以及可选的自托管字体字形覆盖。

用法：
  python3 -B check_academy.py [--academy <目录>] [--strict]
  --strict：缺少 fonttools/brotli 时也视为失败（CI 使用）。
退出码：0 通过，1 有错误。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ACADEMY = HERE.parents[4] / "series" / "TotalLINK Suite 培训中心"
LESSON_ID = re.compile(r"^[A-Z]{2,6}(-[A-Z]{2,6})+-\d{3}$")
DURATION = re.compile(r"^(\d{2}):(\d{2})$")
MEDIA_VERSION = re.compile(r"^r\d+$")
REQUIRED_HTML_IDS = [
    "media", "video-frame", "big-play", "vctrl-play", "vctrl-seek", "vctrl-speed",
    "vctrl-theater", "vctrl-fullscreen", "product-tabs", "lessons", "path-content",
    "search", "overall-progress", "toggle-done",
]
FORBIDDEN_USER_TEXT = [r"\bR0\d\b", "审片", "审看", "核验记录", "覆盖矩阵", "制作模板", "视觉规范"]


# ---------- 轻量 JS 对象解析（只针对 data/*.js 的登记格式） ----------

def _skip_string(text: str, i: int) -> int:
    quote = text[i]
    i += 1
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == quote:
            return i + 1
        i += 1
    raise ValueError("unterminated string")


def _block(text: str, start: int, open_ch: str, close_ch: str) -> tuple[str, int]:
    """text[start] 应为 open_ch；返回配对括号内的内容与右括号之后的位置。"""
    if text[start] != open_ch:
        raise ValueError(f"expected {open_ch} at {start}")
    depth = 0
    i = start
    while i < len(text):
        c = text[i]
        if c in "\"'":
            i = _skip_string(text, i)
            continue
        if c == open_ch:
            depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0:
                return text[start + 1:i], i + 1
        i += 1
    raise ValueError(f"unmatched {open_ch}")


def _field(text: str, name: str) -> str | None:
    m = re.search(rf'\b{re.escape(name)}:\s*"((?:[^"\\]|\\.)*)"', text)
    return m.group(1).replace('\\"', '"') if m else None


def _number(text: str, name: str) -> float | None:
    m = re.search(rf"\b{re.escape(name)}:\s*([0-9]+(?:\.[0-9]+)?)", text)
    return float(m.group(1)) if m else None


def _flag(text: str, name: str) -> bool:
    return re.search(rf"\b{re.escape(name)}:\s*true\b", text) is not None


def _string_list(text: str, name: str) -> list[str] | None:
    m = re.search(rf"\b{re.escape(name)}:\s*\[([^\]]*)\]", text)
    if not m:
        return None
    return re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))


def _top_objects(array_text: str) -> list[str]:
    """把 [ {..}, {..} ] 的内容拆成顶层对象文本列表。"""
    out, i = [], 0
    while i < len(array_text):
        c = array_text[i]
        if c in "\"'":
            i = _skip_string(array_text, i)
            continue
        if c == "{":
            body, i = _block(array_text, i, "{", "}")
            out.append(body)
            continue
        i += 1
    return out


def _chapters(lesson_text: str) -> list[tuple[float, str]]:
    m = re.search(r"chapters:\s*\[", lesson_text)
    if not m:
        return []
    body, _ = _block(lesson_text, lesson_text.index("[", m.start()), "[", "]")
    return [(float(a), b) for a, b in re.findall(r'\[\s*([0-9]+(?:\.[0-9]+)?)\s*,\s*"((?:[^"\\]|\\.)*)"\s*\]', body)]


def parse_registry(registry_js: str) -> tuple[dict, list[dict]]:
    types: dict[str, str] = {}
    m = re.search(r"types:\s*\{", registry_js)
    if m:
        body, _ = _block(registry_js, registry_js.index("{", m.start()), "{", "}")
        types = dict(re.findall(r'(\w+):\s*"([^"]*)"', body))
    paths: list[dict] = []
    m = re.search(r"paths:\s*\[", registry_js)
    if m:
        body, _ = _block(registry_js, registry_js.index("[", m.start()), "[", "]")
        for obj in _top_objects(body):
            paths.append({
                "id": _field(obj, "id"),
                "audience": _field(obj, "audience"),
                "role": _field(obj, "role"),
                "recommended": _flag(obj, "recommended"),
                "lessons": _string_list(obj, "lessons") or [],
            })
    return types, paths


def parse_products(data_dir: Path) -> list[dict]:
    products: list[dict] = []
    for path in sorted(data_dir.glob("*.js")):
        if path.name == "registry.js":
            continue
        text = path.read_text(encoding="utf-8")
        pos = 0
        while True:
            idx = text.find("academyRegistry.registerProduct(", pos)
            if idx < 0:
                break
            brace = text.find("{", idx)
            body, pos = _block(text, brace, "{", "}")
            before_lessons = body.split("lessons:", 1)[0]
            product = {
                "file": path.name,
                "id": _field(before_lessons, "id"),
                "code": _field(before_lessons, "code"),
                "name": _field(before_lessons, "name"),
                "subtitle": _field(before_lessons, "subtitle"),
                "mediaPath": _field(before_lessons, "mediaPath"),
                "mediaVersion": _field(before_lessons, "mediaVersion"),
                "reviewFolder": _field(before_lessons, "reviewFolder"),
                "lessons": [],
            }
            lm = re.search(r"lessons:\s*\[", body)
            if lm:
                lessons_body, _ = _block(body, body.index("[", lm.start()), "[", "]")
                for obj in _top_objects(lessons_body):
                    before_chapters = obj.split("chapters:", 1)[0]
                    product["lessons"].append({
                        "id": _field(before_chapters, "id"),
                        "alias": _field(before_chapters, "alias"),
                        "type": _field(before_chapters, "type"),
                        "title": _field(before_chapters, "title"),
                        "duration": _field(before_chapters, "duration"),
                        "seconds": _number(before_chapters, "seconds"),
                        "overview": _flag(before_chapters, "overview"),
                        "mediaVersion": _field(before_chapters, "mediaVersion") or product["mediaVersion"],
                        "roles": _string_list(before_chapters, "roles") or [],
                        "audiences": _string_list(before_chapters, "audiences") or [],
                        "chapters": _chapters(obj),
                    })
            products.append(product)
    return products


# ---------- 检查项 ----------

def _refs(pattern: str, text: str) -> list[str]:
    return [u for u in re.findall(pattern, text) if not u.startswith(("data:", "http:", "https:", "mailto:", "#"))]


def check_assets(academy: Path, html: str, errors: list[str], notes: list[str]) -> None:
    css = academy / "academy.css"
    if not css.exists():
        errors.append("缺少 academy.css")
        return
    css_text = css.read_text(encoding="utf-8")
    refs = _refs(r'<link[^>]+href="([^"]+)"', html) + _refs(r'<script[^>]+src="([^"]+)"', html) + _refs(r'<img[^>]+src="([^"]+)"', html)
    refs += _refs(r'url\(\s*["\']?([^)"\']+)["\']?\s*\)', css_text)
    for ref in sorted(set(refs)):
        if ref.startswith("data:"):
            continue
        target = (academy / ref.split("?")[0].split("#")[0])
        if not target.exists():
            errors.append(f"引用的静态资源不存在: {ref}")
    scripts = _refs(r'<script[^>]+src="([^"]+)"', html)
    data_scripts = [s for s in scripts if s.startswith("data/")]
    if data_scripts and data_scripts[0] != "data/registry.js":
        errors.append("index.html 中 data/registry.js 应先于产品数据脚本引入")
    data_dir = academy / "data"
    on_disk = {f"data/{p.name}" for p in data_dir.glob("*.js")}
    for name in sorted(on_disk - set(data_scripts)):
        errors.append(f"{name} 未在 index.html 引入")
    for name in sorted(set(data_scripts) - on_disk):
        errors.append(f"index.html 引入的 {name} 不存在")


def check_products(academy: Path, types: dict[str, str], products: list[dict], errors: list[str], notes: list[str]) -> list[dict]:
    lessons: list[dict] = []
    seen: set[str] = set()
    if not products:
        errors.append("data/*.js 中没有任何 registerProduct 登记")
    for prod in products:
        label = prod["file"]
        for key in ("id", "name", "subtitle", "mediaPath", "mediaVersion", "reviewFolder"):
            if not prod[key]:
                errors.append(f"[{label}] 缺少产品字段 {key}")
        if prod["mediaVersion"] and not MEDIA_VERSION.match(prod["mediaVersion"]):
            errors.append(f"[{label}] mediaVersion 应形如 r03/r04：{prod['mediaVersion']}")
        if not prod["lessons"]:
            errors.append(f"[{label}] 没有任何课程")
        for lesson in prod["lessons"]:
            lesson["product"] = prod["id"]
            lesson["reviewFolder"] = prod["reviewFolder"]
            lid = lesson["id"] or "(无课号)"
            if not lesson["id"] or not LESSON_ID.match(lesson["id"]):
                errors.append(f"[{label}] 课号格式不符: {lid}")
            elif lesson["id"] in seen:
                errors.append(f"[{label}] 课号重复: {lid}")
            seen.add(lid or "")
            if not lesson["title"]:
                errors.append(f"{lid}: 缺少 title")
            if lesson["type"] not in types:
                errors.append(f"{lid}: type 不在 registry.types 中: {lesson['type']}")
            if not (lesson["roles"] and lesson["audiences"]):
                errors.append(f"{lid}: roles / audiences 不能为空")
            sec = lesson["seconds"]
            if sec is None or sec <= 0:
                errors.append(f"{lid}: seconds 缺失或不大于 0")
                sec = 0
            dm = DURATION.match(lesson["duration"] or "")
            if not dm:
                errors.append(f"{lid}: duration 格式应为 mm:ss: {lesson['duration']}")
            else:
                shown = int(dm.group(1)) * 60 + int(dm.group(2))
                if sec and abs(shown - sec) > 1.0:
                    errors.append(f"{lid}: duration {lesson['duration']} 与 seconds {sec} 不一致")
            chs = lesson["chapters"]
            if not chs:
                errors.append(f"{lid}: 缺少 chapters")
            else:
                times = [t for t, _ in chs]
                if any(t < 0 for t in times):
                    errors.append(f"{lid}: 章节时间不能为负")
                if any(b <= a for a, b in zip(times, times[1:])):
                    errors.append(f"{lid}: 章节时间必须严格递增")
                if sec and max(times) > sec + 0.01:
                    errors.append(f"{lid}: 章节时间 {max(times)} 超过课程时长 {sec}")
                if any(not label.strip() for _, label in chs):
                    errors.append(f"{lid}: 存在空章节名")
            if lesson["mediaVersion"] is None or not MEDIA_VERSION.match(lesson["mediaVersion"] or ""):
                errors.append(f"{lid}: 缺少有效的 mediaVersion")
            thumb = academy / "assets" / "thumbs" / f"{lesson['id']}.jpg"
            if not thumb.is_file() or thumb.stat().st_size == 0:
                errors.append(f"{lid}: 缺少缩略图 assets/thumbs/{lesson['id']}.jpg")
            lessons.append(lesson)
    notes.append(f"products={len(products)} lessons={len(lessons)}")
    return lessons


def check_paths(paths: list[dict], lessons: list[dict], errors: list[str], notes: list[str]) -> None:
    ids = {l["id"] for l in lessons}
    if not paths:
        errors.append("registry.js 没有岗位学习路径 paths")
        return
    seen_paths: set[str] = set()
    covered: set[str] = set()
    for p in paths:
        pid = p["id"] or "(无id)"
        if pid in seen_paths:
            errors.append(f"岗位路径 id 重复: {pid}")
        seen_paths.add(pid)
        if not p["audience"] or not p["role"]:
            errors.append(f"岗位路径 {pid} 缺少 audience / role")
        if not p["lessons"]:
            errors.append(f"岗位路径 {pid} 没有课程")
        for lid in p["lessons"]:
            if lid not in ids:
                errors.append(f"岗位路径 {pid} 引用了不存在的课号: {lid}")
            covered.add(lid)
    missing = sorted(ids - covered)
    if missing:
        errors.append("以下课程没有归入任何岗位路径: " + "、".join(missing))
    if not any(p["recommended"] for p in paths):
        errors.append("至少应有一条岗位路径标记 recommended（普通用户优先）")
    notes.append(f"paths={len(paths)}")


def check_html(html: str, player_js: str, errors: list[str]) -> None:
    ids = re.findall(r'\bid="([^"]+)"', html)
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errors.append("index.html 存在重复 id: " + "、".join(dup))
    for rid in REQUIRED_HTML_IDS:
        if rid not in ids:
            errors.append(f"index.html 缺少必需元素 id={rid}")
    for name, text in (("index.html", html), ("player.js", player_js)):
        for marker in FORBIDDEN_USER_TEXT:
            if re.search(marker, text):
                errors.append(f"{name} 出现不宜出现在用户页面的内部标记: {marker}")


def missing_glyphs(cmap: dict[int, object], chars: set[str]) -> list[str]:
    return sorted(c for c in chars if c >= " " and not c.isspace() and ord(c) not in cmap)


def collect_chars(academy: Path, html: str) -> set[str]:
    chars: set[str] = set(html)
    for rel in ("academy.css", "player.js"):
        p = academy / rel
        if p.exists():
            chars.update(p.read_text(encoding="utf-8"))
    for p in sorted((academy / "data").glob("*.js")):
        chars.update(p.read_text(encoding="utf-8"))
    return chars


def check_fonts(academy: Path, html: str, errors: list[str], notes: list[str], strict_fonts: bool) -> None:
    try:
        from fontTools.ttLib import TTFont  # type: ignore
    except Exception:
        msg = "未安装 fonttools/brotli，跳过字体字形覆盖检查"
        if strict_fonts:
            errors.append(msg + "（--strict 要求执行）")
        else:
            notes.append("SKIP " + msg)
        return
    need = collect_chars(academy, html)
    for weight in ("500", "700"):
        path = academy / "assets" / "fonts" / f"academy-sans-{weight}.woff2"
        if not path.is_file():
            errors.append(f"缺少字体子集 {path.name}")
            continue
        try:
            cmap = TTFont(str(path)).getBestCmap()
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{path.name} 无法读取: {exc}")
            continue
        missing = missing_glyphs(cmap, need)
        if missing:
            shown = "".join(missing[:30])
            errors.append(f"{path.name} 缺 {len(missing)} 个字形（重新裁剪字体子集）: {shown}")
    notes.append("fonts=checked")


def check_academy(academy: Path, strict_fonts: bool = False, skip_fonts: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    academy = academy.resolve()
    index = academy / "index.html"
    if not index.is_file():
        return [f"找不到 {index}"], notes
    html = index.read_text(encoding="utf-8")
    player = academy / "player.js"
    player_js = player.read_text(encoding="utf-8") if player.exists() else ""
    if not player_js:
        errors.append("缺少 player.js")
    registry = academy / "data" / "registry.js"
    if not registry.is_file():
        errors.append("缺少 data/registry.js")
        return errors, notes
    types, paths = parse_registry(registry.read_text(encoding="utf-8"))
    if not types:
        errors.append("registry.js 缺少 types 定义")
    check_assets(academy, html, errors, notes)
    products = parse_products(academy / "data")
    lessons = check_products(academy, types, products, errors, notes)
    check_paths(paths, lessons, errors, notes)
    check_html(html, player_js, errors)
    if skip_fonts:
        notes.append("SKIP fonts (skip_fonts=True)")
    else:
        check_fonts(academy, html, errors, notes, strict_fonts)
    return errors, notes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TotalLINK 培训中心静态自检")
    parser.add_argument("--academy", type=Path, default=DEFAULT_ACADEMY)
    parser.add_argument("--strict", action="store_true", help="缺少 fonttools/brotli 也判失败")
    args = parser.parse_args(argv)
    errors, notes = check_academy(args.academy, strict_fonts=args.strict)
    for n in notes:
        print("·", n)
    if errors:
        print(f"FAIL {len(errors)} 项：")
        for e in errors:
            print("  -", e)
        return 1
    print("PASS check_academy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
