"""TotalLINK 培训中心发布前核对（白名单清单、SHA256、与服务器比对、媒体版本号防缓存）。

用法（本地仓库 + 本机私有媒体库）：
  python3 -B release_check.py --media-root "/Users/liuyongchao/Library/Application Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK Suite 操作培训" \
      --out /tmp/academy-manifest.txt --state-out /tmp/academy-state.json
  # 与服务器 `cd <release> && find . -type f | sed 's|^\\./||' | sort | xargs sha256sum` 输出比对：
  python3 -B release_check.py --media-root ... --compare /tmp/server-manifest.txt
  # 替换单课后检查 mediaVersion 是否递增（与上一次的 state 比对）：
  python3 -B release_check.py --media-root ... --previous-state /tmp/academy-state-prev.json --out ...
退出码：0 通过，1 有错误。媒体目录只读，不写入私有库。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from check_academy import DEFAULT_ACADEMY, parse_products, parse_registry

MEDIA_SUFFIX = {"mp4": "video", "srt": "srt", "cover.jpg": "cover"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def frontend_files(academy: Path) -> list[str]:
    """按发布白名单列出前端文件（相对 academy 目录）。"""
    files = {"index.html", "academy.css", "player.js"}
    registry = academy / "data" / "registry.js"
    if registry.is_file():
        files.add("data/registry.js")
    else:
        files.add("data/registry.js")
    for p in sorted((academy / "data").glob("*.js")):
        files.add(f"data/{p.name}")
    for sub in ("assets/fonts", "assets/thumbs"):
        d = academy / sub
        if d.is_dir():
            for p in sorted(d.iterdir()):
                if p.is_file() and not p.name.startswith("."):
                    files.add(f"{sub}/{p.name}")
    if (academy / "assets" / "totallink-logo.png").exists():
        files.add("assets/totallink-logo.png")
    return sorted(files)


def media_sources(academy: Path, media_root: Path) -> tuple[list[dict], list[str]]:
    """为每课映射三件白名单媒体：本地源 → 线上相对路径。"""
    errors: list[str] = []
    items: list[dict] = []
    products = parse_products(academy / "data")
    for prod in products:
        if not prod["mediaPath"] or not prod["reviewFolder"]:
            errors.append(f"[{prod['file']}] 缺少 mediaPath 或 reviewFolder，无法定位媒体")
            continue
        for lesson in prod["lessons"]:
            lid = lesson["id"]
            version = lesson["mediaVersion"] or prod["mediaVersion"]
            local_dir = media_root / prod["reviewFolder"] / lid
            remote_dir = f"media/{prod['mediaPath']}/{lid}"
            mapping = [
                (local_dir / f"{lid}.mp4", f"{remote_dir}/{lid}.mp4", "mp4"),
                (local_dir / f"{lid}.srt", f"{remote_dir}/{lid}.srt", "srt"),
                (local_dir / "封面.jpg", f"{remote_dir}/cover.jpg", "cover"),
            ]
            files = {}
            for src, dst, kind in mapping:
                if not src.is_file() or src.stat().st_size == 0:
                    errors.append(f"{lid}: 私有库缺少 {kind} 源文件 {src}")
                    continue
                if src.name.endswith("-master.mp4") or src.parent.name == "分轨":
                    errors.append(f"{lid}: 白名单命中禁止上云的素材 {src}")
                    continue
                files[dst] = {"src": src, "kind": kind, "sha256": sha256(src), "bytes": src.stat().st_size}
            items.append({"id": lid, "product": prod["id"], "mediaVersion": version, "files": files})
    return items, errors


def build_release(academy: Path, media_root: Path) -> tuple[list[tuple[str, str, int]], dict, list[str]]:
    errors: list[str] = []
    entries: list[tuple[str, str, int]] = []  # (path, sha256, bytes)
    state = {"lessons": {}, "files": {}}
    for rel in frontend_files(academy):
        p = academy / rel
        if not p.is_file():
            errors.append(f"缺少前端发布文件: {rel}")
            continue
        digest = sha256(p)
        entries.append((rel, digest, p.stat().st_size))
        state["files"][rel] = digest
    items, media_errors = media_sources(academy, media_root)
    errors += media_errors
    for item in items:
        lesson_state = {"mediaVersion": item["mediaVersion"], "files": {}}
        for dst, meta in item["files"].items():
            entries.append((dst, meta["sha256"], meta["bytes"]))
            state["files"][dst] = meta["sha256"]
            lesson_state["files"][dst] = meta["sha256"]
        state["lessons"][item["id"]] = lesson_state
    entries.sort(key=lambda e: e[0])
    return entries, state, errors


def parse_manifest(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        digest, path = parts[0], parts[-1]
        if path.startswith("./"):
            path = path[2:]
        if path.startswith("*"):
            path = path[1:]
        out[path] = digest.lower()
    return out


def compare_manifests(local: dict[str, str], remote: dict[str, str]) -> list[str]:
    errors: list[str] = []
    missing = sorted(set(local) - set(remote))
    extra = sorted(set(remote) - set(local))
    mismatch = sorted(p for p in set(local) & set(remote) if local[p] != remote[p])
    if missing:
        errors.append("服务器缺少: " + ", ".join(missing))
    if extra:
        errors.append("服务器多出白名单之外的文件: " + ", ".join(extra))
    if mismatch:
        errors.append("哈希不一致: " + ", ".join(mismatch))
    return errors


def check_version_bumps(previous: dict, current: dict) -> list[str]:
    errors: list[str] = []
    prev_lessons = previous.get("lessons", {})
    for lid, cur in current.get("lessons", {}).items():
        prev = prev_lessons.get(lid)
        if not prev:
            continue
        changed = sorted(p for p in cur["files"] if prev.get("files", {}).get(p) != cur["files"].get(p))
        if not changed:
            continue
        if cur.get("mediaVersion") == prev.get("mediaVersion"):
            errors.append(
                f"{lid}: 媒体已变更（{', '.join(changed)}）但 mediaVersion 仍为 {cur.get('mediaVersion')}，"
                "请在 data/<产品>.js 递增 mediaVersion 以刷新长缓存"
            )
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TotalLINK 培训中心发布前核对")
    parser.add_argument("--academy", type=Path, default=DEFAULT_ACADEMY)
    parser.add_argument("--media-root", type=Path, required=True, help="本地私有媒体库根目录（含各 reviewFolder）")
    parser.add_argument("--out", type=Path, help="写出 sha256 清单（<sha>  <path> 每行一条）")
    parser.add_argument("--state-out", type=Path, help="写出发布状态 JSON（含 mediaVersion 映射）")
    parser.add_argument("--compare", type=Path, help="与服务器 sha256sum 清单比对")
    parser.add_argument("--previous-state", type=Path, help="上一次发布状态 JSON，用于检查 mediaVersion 递增")
    args = parser.parse_args(argv)

    entries, state, errors = build_release(args.academy, args.media_root)
    manifest = {path: digest for path, digest, _ in entries}
    if args.previous_state and args.previous_state.is_file():
        previous = json.loads(args.previous_state.read_text(encoding="utf-8"))
        errors += check_version_bumps(previous, state)
    if args.compare:
        if not args.compare.is_file():
            errors.append(f"找不到服务器清单 {args.compare}")
        else:
            errors += compare_manifests(manifest, parse_manifest(args.compare.read_text(encoding="utf-8")))
    if args.out:
        args.out.write_text("".join(f"{digest}  {path}\n" for path, digest, _ in entries), encoding="utf-8")
    if args.state_out:
        args.state_out.write_text(json.dumps(state, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    front = sum(1 for p, _, _ in entries if not p.startswith("media/"))
    media = len(entries) - front
    total = sum(b for _, _, b in entries)
    print(f"· 白名单 {len(entries)} 个文件：前端 {front} + 媒体 {media}，共 {total} 字节")
    print(f"· 课程 {len(state['lessons'])} 门：" + "、".join(f"{k}@{v['mediaVersion']}" for k, v in state["lessons"].items()))
    if errors:
        print(f"FAIL {len(errors)} 项：")
        for e in errors:
            print("  -", e)
        return 1
    print("PASS release_check")
    return 0


if __name__ == "__main__":
    sys.exit(main())
