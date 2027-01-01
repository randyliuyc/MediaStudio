"""Archive process files after an episode is finalized: manifest, move to Trash, verify.

Subcommands:
  manifest  Hash every untracked file under the target directories into MANIFEST.tsv.
  move      Move target directories into a quarantine folder under ~/.Trash, keeping
            relative paths, and leave git-tracked files in place.
  verify    Check that source paths are gone, quarantine copies match the manifest,
            tracked files remain, and the repository working tree is unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HEADER = "组\t原路径\t类型\t字节\tSHA256或链接指向\n"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as src:
        while True:
            chunk = src.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def git_lines(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", *args],
        capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"git failed: {result.stderr.strip()}")
    return result.stdout


def git_tracked(repo, directory):
    rel = os.path.relpath(directory, repo)
    out = subprocess.run(
        ["git", "-C", str(repo), "-c", "core.quotepath=false", "ls-files", "-z", "--", rel],
        capture_output=True)
    if out.returncode != 0:
        raise SystemExit("git ls-files failed: " + out.stderr.decode("utf-8", "replace"))
    return [os.path.join(str(repo), p.decode()) for p in out.stdout.split(b"\0") if p]


def git_status(repo):
    if not repo:
        return ""
    return git_lines(repo, "status", "--short")


def walk_target(root):
    """Yield (path, kind) for files and links under root without following links."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in list(dirnames):
            path = os.path.join(dirpath, name)
            if os.path.islink(path):
                entries.append((path, "link"))
                dirnames.remove(name)
        for name in filenames:
            path = os.path.join(dirpath, name)
            entries.append((path, "link" if os.path.islink(path) else "file"))
    return entries


def parse_target(value):
    if "=" not in value:
        raise SystemExit(f"--target must be 组=路径, got {value!r}")
    group, path = value.split("=", 1)
    group, path = group.strip(), path.strip()
    if not group or not path:
        raise SystemExit(f"--target must be 组=路径, got {value!r}")
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.islink(path) or not os.path.isdir(path):
        raise SystemExit(f"target must be a real directory (not a symlink): {path}")
    return group, path


def parse_map(value):
    if "=" not in value:
        raise SystemExit(f"--map must be 原前缀=隔离前缀, got {value!r}")
    src, dst = value.split("=", 1)
    src = os.path.abspath(os.path.expanduser(src.strip())).rstrip(os.sep) + os.sep
    dst = dst.strip().strip(os.sep)
    if not dst or dst.startswith("..") or os.path.isabs(dst):
        raise SystemExit(f"quarantine prefix must be a relative path: {value!r}")
    return src, dst


def mapped_path(path, mappings):
    matches = [(src, dst) for src, dst in mappings if path.startswith(src)]
    if len(matches) != 1:
        raise ValueError(f"路径没有唯一匹配的 --map 前缀: {path}")
    src, dst = matches[0]
    return os.path.join(dst, os.path.relpath(path, src))


def load_meta(work):
    meta_path = Path(work) / "meta.json"
    if not meta_path.is_file():
        raise SystemExit(f"missing {meta_path}; run manifest first")
    return json.loads(meta_path.read_text(encoding="utf-8"))


def cmd_manifest(args):
    work = Path(args.work).expanduser().resolve()
    work.mkdir(parents=True, exist_ok=True)
    if (work / "manifest.tsv").exists() or (work / "meta.json").exists():
        raise SystemExit(f"{work} already has a manifest; use a new work directory")
    repo = os.path.abspath(os.path.expanduser(args.repo)) if args.repo else None
    if repo and not (Path(repo) / ".git").exists():
        raise SystemExit(f"--repo is not a git repository: {repo}")
    targets = []
    seen = set()
    for raw in args.target:
        group, path = parse_target(raw)
        if path in seen:
            raise SystemExit(f"duplicate target: {path}")
        seen.add(path)
        targets.append((group, path))
    if not targets:
        raise SystemExit("at least one --target 组=路径 is required")
    # targets must not overlap
    for i, (_, a) in enumerate(targets):
        for _, b in targets[i + 1:]:
            if a.startswith(b + os.sep) or b.startswith(a + os.sep):
                raise SystemExit(f"targets overlap: {a} / {b}")

    tracked = {}
    if repo:
        for _, path in targets:
            if path.startswith(repo + os.sep):
                files = git_tracked(repo, path)
                if files:
                    tracked[path] = files
    tracked_set = {f for files in tracked.values() for f in files}
    status_before = git_status(repo)

    entries = []
    for group, root in targets:
        for path, kind in walk_target(root):
            if path in tracked_set:
                continue
            if kind == "link":
                entries.append((group, path, "link", 0, os.readlink(path)))
            else:
                entries.append((group, path, "file", os.stat(path).st_size, None))

    files = [(g, p, sz) for g, p, t, sz, _ in entries if t == "file"]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        hashes = list(pool.map(lambda e: sha256_file(e[1]), files))
    hash_by_path = {p: h for (_, p, _), h in zip(files, hashes)}

    manifest = work / "manifest.tsv"
    with manifest.open("w", encoding="utf-8") as out:
        out.write(HEADER)
        for group, path, kind, size, detail in entries:
            if kind == "file":
                out.write(f"{group}\t{path}\tfile\t{size}\t{hash_by_path[path]}\n")
            else:
                out.write(f"{group}\t{path}\tlink\t0\t{detail}\n")

    meta = {
        "batch": args.batch,
        "date": args.date or "",
        "authorization": args.authorization or "",
        "repo": repo or "",
        "targets": [{"group": g, "path": p} for g, p in targets],
        "tracked": tracked,
        "git_status_before": status_before,
        "mappings": [],
    }
    (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    file_count = sum(1 for e in entries if e[2] == "file")
    link_count = sum(1 for e in entries if e[2] == "link")
    total = sum(e[3] for e in entries if e[2] == "file")
    print(f"targets={len(targets)} files={file_count} links={link_count} bytes={total} "
          f"MiB={total / 1048576:.1f} tracked_kept={len(tracked_set)}")
    return 0


def cmd_move(args):
    work = Path(args.work).expanduser().resolve()
    meta = load_meta(work)
    quarantine = os.path.abspath(os.path.expanduser(args.quarantine))
    if os.path.lexists(quarantine):
        raise SystemExit(f"quarantine already exists: {quarantine}")
    mappings = [parse_map(m) for m in args.map]
    if not mappings:
        raise SystemExit("at least one --map 原前缀=隔离前缀 is required")
    # every target must map uniquely before touching anything
    dests = []
    for target in meta["targets"]:
        try:
            rel = mapped_path(target["path"], mappings)
        except ValueError as err:
            raise SystemExit(str(err))
        dest = os.path.join(quarantine, rel)
        if os.path.lexists(dest):
            raise SystemExit(f"destination exists: {dest}")
        dests.append((target["path"], dest))

    manifest = work / "manifest.tsv"
    rows = manifest.read_text(encoding="utf-8").splitlines()[1:]
    if args.dry_run:
        for src, dest in dests:
            print(f"would move {src} -> {dest}")
        print(f"entries={len(rows)} tracked_dirs={len(meta['tracked'])}")
        return 0

    # stage tracked files, move directories, restore tracked files
    stage = work / "staging"
    tracked = meta["tracked"]
    repo = meta["repo"] or None
    staged = []
    for target_path, files in tracked.items():
        for path in files:
            if not os.path.isfile(path) or os.path.islink(path):
                continue
            slot = os.path.join(str(stage), path.lstrip(os.sep))
            os.makedirs(os.path.dirname(slot), exist_ok=True)
            os.rename(path, slot)
            staged.append((slot, path))

    for src, dest in dests:
        if os.path.islink(src) or not os.path.isdir(src):
            raise SystemExit(f"source is not a real directory: {src}")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            os.rename(src, dest)
        except OSError:
            shutil.move(src, dest)

    for slot, path in staged:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        os.rename(slot, path)
    if stage.exists():
        shutil.rmtree(stage)

    # README, MANIFEST inside quarantine
    os.makedirs(quarantine, exist_ok=True)
    shutil.copyfile(manifest, os.path.join(quarantine, "MANIFEST.tsv"))
    lines = [
        "MediaStudio 清理隔离目录",
        f"批次：{meta['batch']}　日期：{meta['date']}　事项/执行：李冰 · 运维",
        f"授权与范围说明：{meta['authorization']}",
        "",
        "目标目录：",
    ]
    for target in meta["targets"]:
        lines.append(f"- [{target['group']}] {target['path']}")
    if meta["tracked"]:
        lines.append("")
        lines.append("仓库中 git 跟踪的文字/工程文件未移出，原位保留：")
        for target_path, files in meta["tracked"].items():
            lines.append(f"- {target_path}（{len(files)} 个）")
    lines += [
        "",
        "恢复：按 MANIFEST.tsv 的“原路径”把对应条目整体移回原位（保持相对路径）；"
        "符号链接按链接本体移动，不跟随链接。未清空废纸篓，实际释放 0 字节，待回收量即移出字节数。",
        "",
    ]
    with open(os.path.join(quarantine, "README.txt"), "w", encoding="utf-8") as out:
        out.write("\n".join(lines))

    meta["mappings"] = [[src, dst] for src, dst in mappings]
    meta["quarantine"] = quarantine
    (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"moved={len(dests)} dirs entries={len(rows)} tracked_restored={len(staged)} quarantine={quarantine}")
    return 0


def cmd_verify(args):
    work = Path(args.work).expanduser().resolve()
    meta = load_meta(work)
    quarantine = os.path.abspath(os.path.expanduser(args.quarantine))
    mappings = [tuple(m) for m in meta.get("mappings", [])]
    if not mappings:
        raise SystemExit("meta.json has no mappings; run move first")
    if meta.get("quarantine") and meta["quarantine"] != quarantine:
        raise SystemExit(f"quarantine mismatch: meta has {meta['quarantine']}, got {quarantine}")

    errors = []
    rows = []
    with open(work / "manifest.tsv", encoding="utf-8") as src:
        header = src.readline()
        if header != HEADER:
            raise SystemExit("unexpected MANIFEST header")
        for lineno, line in enumerate(src, start=2):
            parts = line.rstrip("\n").split("\t")
            if len(parts) != 5:
                errors.append(f"line {lineno}: wrong column count")
                continue
            group, path, kind, size, detail = parts
            rows.append((group, path, kind, int(size), detail))

    missing_source = [p for _, p, _, _, _ in rows if os.path.lexists(p)]
    for p in missing_source:
        errors.append(f"source still exists: {p}")

    hash_rows = []
    for group, path, kind, size, detail in rows:
        try:
            rel = mapped_path(path, mappings)
        except ValueError as err:
            errors.append(str(err))
            continue
        qpath = os.path.join(quarantine, rel)
        if not os.path.lexists(qpath):
            errors.append(f"missing in quarantine: {qpath}")
            continue
        if kind == "link":
            if not os.path.islink(qpath) or os.readlink(qpath) != detail:
                errors.append(f"link mismatch: {qpath}")
        elif kind == "file":
            if os.path.islink(qpath) or not os.path.isfile(qpath):
                errors.append(f"not a regular file: {qpath}")
            elif os.stat(qpath).st_size != size:
                errors.append(f"size mismatch: {qpath}")
            elif not args.skip_hash:
                hash_rows.append((qpath, detail))

    if hash_rows:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            results = list(pool.map(lambda r: sha256_file(r[0]) == r[1], hash_rows))
        for (qpath, _), ok in zip(hash_rows, results):
            if not ok:
                errors.append(f"sha256 mismatch: {qpath}")

    # tracked files preserved and repository working tree unchanged
    for target_path, files in meta["tracked"].items():
        for path in files:
            if not os.path.lexists(path):
                errors.append(f"tracked file missing: {path}")
    repo = meta["repo"] or None
    if repo:
        now = git_status(repo)
        if now != meta.get("git_status_before", ""):
            errors.append("git status changed after cleanup")

    for name in ("README.txt", "MANIFEST.tsv"):
        if not os.path.isfile(os.path.join(quarantine, name)):
            errors.append(f"missing quarantine file: {name}")

    total = sum(sz for _, _, t, sz, _ in rows if t == "file")
    file_count = sum(1 for r in rows if r[2] == "file")
    link_count = sum(1 for r in rows if r[2] == "link")
    print(f"entries={len(rows)} files={file_count} links={link_count} bytes={total} "
          f"MiB={total / 1048576:.1f} hashed={len(hash_rows)}")
    if errors:
        for err in errors[:50]:
            print("FAIL:", err, file=sys.stderr)
        if len(errors) > 50:
            print(f"... and {len(errors) - 50} more", file=sys.stderr)
        return 1
    print("OK: sources gone, quarantine matches manifest, tracked files and git status intact")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    m = sub.add_parser("manifest", help="hash targets into work/manifest.tsv")
    m.add_argument("--work", required=True)
    m.add_argument("--batch", required=True)
    m.add_argument("--target", action="append", default=[], metavar="组=路径")
    m.add_argument("--repo", help="git repository whose tracked files must stay in place")
    m.add_argument("--date", default="")
    m.add_argument("--authorization", default="")
    m.add_argument("--workers", type=int, default=4)
    m.set_defaults(func=cmd_manifest)

    mv = sub.add_parser("move", help="move targets into quarantine (recoverable)")
    mv.add_argument("--work", required=True)
    mv.add_argument("--quarantine", required=True)
    mv.add_argument("--map", action="append", default=[], metavar="原前缀=隔离前缀")
    mv.add_argument("--dry-run", action="store_true")
    mv.set_defaults(func=cmd_move)

    v = sub.add_parser("verify", help="verify sources gone, quarantine complete, tracked intact")
    v.add_argument("--work", required=True)
    v.add_argument("--quarantine", required=True)
    v.add_argument("--workers", type=int, default=4)
    v.add_argument("--skip-hash", action="store_true")
    v.set_defaults(func=cmd_verify)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
