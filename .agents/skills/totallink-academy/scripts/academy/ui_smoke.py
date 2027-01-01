"""TotalLINK 培训中心页面交互冒烟（Playwright，本地 file:// 或线上 URL 均可）。

覆盖静态检查无法覆盖的部分：1440 / 1024 / 390 三档宽度无横向溢出、课程目录无内层裁切、
字体与缩略图实际加载、倍速/剧场/章节/页签/搜索/已学标记交互、内嵌模式；若本地媒体可读，
追加进度条、章节跳转与播放校验（CI 无私有媒体时自动跳过播放项）。

用法：
  uv run --with playwright python -B ui_smoke.py [--academy <目录>] [--shots <截图输出目录>]
  uv run --with playwright python -B ui_smoke.py --base-url https://totallinkroaster.com:9045/
退出码：0 通过，1 有失败项。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import quote

from check_academy import DEFAULT_ACADEMY, parse_products, parse_registry

VIEWPORTS = [(1440, 950, "desktop-1440"), (1024, 900, "tablet-1024"), (390, 844, "mobile-390")]


def launch(pw, args):
    try:
        return pw.chromium.launch(channel="chrome", headless=True, args=args)
    except Exception:
        return pw.chromium.launch(headless=True, args=args)


def page_url(academy: Path, base_url: str | None, suffix: str) -> str:
    if base_url:
        return base_url.rstrip("/") + "/" + suffix.lstrip("/")
    return "file://" + quote(str(academy / "index.html")) + suffix


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="TotalLINK 培训中心页面交互冒烟")
    parser.add_argument("--academy", type=Path, default=DEFAULT_ACADEMY)
    parser.add_argument("--shots", type=Path, help="保存三档宽度与剧场模式截图到该目录")
    parser.add_argument("--base-url", help="改为访问线上/本地 http 地址（默认打开本地 file:// index.html）")
    parser.add_argument("--require-media", action="store_true", help="媒体未加载视为失败")
    parser.add_argument("--headed", action="store_true")
    args = parser.parse_args(argv)

    from playwright.sync_api import sync_playwright

    academy = args.academy.resolve()
    products = parse_products(academy / "data")
    types, paths = parse_registry((academy / "data" / "registry.js").read_text(encoding="utf-8"))
    lessons = [l for p in products for l in p["lessons"]]
    total = len(lessons)
    first = lessons[0]
    overviews = [l for l in lessons if l["overview"]]
    expected = {
        "lessons": total,
        "thumbs": total,
        "path_thumbs": sum(len(p["lessons"]) for p in paths),
        "paths": len(paths),
        "recommended": sum(1 for p in paths if p["recommended"]),
        "tabs": (1 if len(products) > 1 else 0) + len(products) + (1 if len(products) > 1 and overviews else 0),
        "first_chapters": len(first["chapters"]),
        "ticks": sum(1 for sec, _ in first["chapters"] if 0.2 < sec < first["seconds"]),
        "product_tabs": [(p["name"], len(p["lessons"])) for p in products],
    }
    failures: list[str] = []
    notes: list[str] = []

    def check(cond, msg):
        if not cond:
            failures.append(msg)
            print("  FAIL", msg)

    with sync_playwright() as pw:
        browser = launch(pw, ["--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required"])
        try:
            for w, h, name in VIEWPORTS:
                ctx = browser.new_context(viewport={"width": w, "height": h})
                page = ctx.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(page_url(academy, args.base_url, ""), wait_until="load")
                page.wait_for_timeout(1200)
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(300)
                # 逐屏滚到底再回到顶部，触发 loading="lazy" 的缩略图全部加载
                total_h = page.evaluate("() => document.documentElement.scrollHeight")
                for y in range(0, total_h + 1, 600):
                    page.evaluate("(y) => window.scrollTo(0, y)", y)
                    page.wait_for_timeout(120)
                page.wait_for_timeout(500)
                page.evaluate("() => window.scrollTo(0, 0)")
                page.wait_for_timeout(100)
                st = page.evaluate("""() => {
                  const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
                  const card = q('.catalog-card'), list = q('#lessons'), last = qa('.lesson').pop();
                  return {
                    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                    fonts: [...document.fonts].map(f => f.family + ' ' + f.weight + ' ' + f.status),
                    lessons: qa('.lesson').length,
                    clipped: list ? list.scrollHeight > list.clientHeight + 1 : true,
                    lastInside: last && card ? last.getBoundingClientRect().bottom <= card.getBoundingClientRect().bottom + 1 : false,
                    thumbs: qa('.lesson-thumb').filter(i => i.complete && i.naturalWidth > 0).length,
                    thumbTotal: qa('.lesson-thumb').length,
                    pathThumbs: qa('.path-thumb').filter(i => i.complete && i.naturalWidth > 0).length,
                    pathThumbTotal: qa('.path-thumb').length,
                    paths: qa('.path-card').length, badges: qa('.path-badge').length,
                    tabs: qa('.product-tab').length,
                    chapters: qa('#chapters button').length,
                    theaterDisplay: getComputedStyle(q('#vctrl-theater')).display,
                    title: q('#lesson-title') ? q('#lesson-title').textContent : ''
                  };
                }""")
                check(st["sw"] <= st["cw"], f"[{name}] 出现横向溢出 scrollWidth={st['sw']} > {st['cw']}")
                check(len([f for f in st["fonts"] if "Academy Sans" in f and f.endswith("loaded")]) == 2,
                      f"[{name}] 自托管字体未全部加载: {st['fonts']}")
                check(st["lessons"] == expected["lessons"], f"[{name}] 课程目录数量 {st['lessons']} != {expected['lessons']}")
                check(not st["clipped"] and st["lastInside"], f"[{name}] 课程目录被裁切或末行超出卡片")
                check(st["thumbs"] == expected["thumbs"] and st["thumbTotal"] == expected["thumbs"],
                      f"[{name}] 目录缩略图 {st['thumbs']}/{st['thumbTotal']} != {expected['thumbs']}")
                check(st["pathThumbs"] == expected["path_thumbs"] == st["pathThumbTotal"],
                      f"[{name}] 路径缩略图 {st['pathThumbs']}/{st['pathThumbTotal']} != {expected['path_thumbs']}")
                check(st["paths"] == expected["paths"], f"[{name}] 岗位路径卡片 {st['paths']} != {expected['paths']}")
                check(st["badges"] == expected["recommended"], f"[{name}] 推荐标记 {st['badges']} != {expected['recommended']}")
                check(st["tabs"] == expected["tabs"], f"[{name}] 页签数量 {st['tabs']} != {expected['tabs']}")
                check(st["chapters"] == expected["first_chapters"], f"[{name}] 章节按钮 {st['chapters']} != {expected['first_chapters']}")
                check((st["theaterDisplay"] == "none") == (w <= 860), f"[{name}] 剧场按钮显示状态不符合预期: {st['theaterDisplay']}")
                check(not errors, f"[{name}] 页面脚本错误: {errors}")
                if args.shots:
                    args.shots.mkdir(parents=True, exist_ok=True)
                    shot = args.shots / f"{name}.png"
                    page.screenshot(path=str(shot), full_page=(w == 1440))
                    print("  shot", shot)
                print(f"· viewport {name}: ok({len(failures) == 0})")
                ctx.close()

            # ---- 交互（1440） ----
            ctx = browser.new_context(viewport={"width": 1440, "height": 950})
            page = ctx.new_page()
            page_errors: list[str] = []
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.goto(page_url(academy, args.base_url, ""), wait_until="load")
            page.wait_for_timeout(1000)

            r = page.evaluate("""() => { const s = document.getElementById('vctrl-speed'); s.value = '1.5'; s.dispatchEvent(new Event('change', {bubbles:true}));
              return {rate: document.getElementById('media').playbackRate, saved: localStorage.getItem('totallink_academy_speed_v1')}; }""")
            check(abs(r["rate"] - 1.5) < 1e-6 and r["saved"] == "1.5", f"倍速切换失败: {r}")
            page.evaluate("() => { const s = document.getElementById('vctrl-speed'); s.value = '1'; s.dispatchEvent(new Event('change', {bubbles:true})); }")

            page.click("#vctrl-theater")
            page.wait_for_timeout(150)
            t_on = page.evaluate("""() => ({cls: document.getElementById('learning').className,
              cat: getComputedStyle(document.querySelector('.catalog-card')).display,
              pressed: document.getElementById('vctrl-theater').getAttribute('aria-pressed')})""")
            check("theater" in t_on["cls"] and t_on["cat"] == "none" and t_on["pressed"] == "true", f"剧场模式开启异常: {t_on}")
            if args.shots:
                page.screenshot(path=str(args.shots / "theater.png"))
            page.click("#vctrl-theater")
            page.wait_for_timeout(150)
            check(page.evaluate("() => !document.getElementById('learning').classList.contains('theater')"), "剧场模式未能退出")

            check(page.evaluate("() => document.querySelector('#chapters button').getAttribute('aria-current') === 'step'"), "当前章节未高亮")
            check(page.evaluate("() => document.querySelectorAll('#vctrl-ticks i').length") == expected["ticks"],
                  "进度条章节刻度数量不符")

            for name, count in expected["product_tabs"]:
                page.locator(".product-tab", has_text=name).first.click()
                page.wait_for_timeout(120)
                got = page.evaluate("() => document.querySelectorAll('.lesson').length")
                check(got == count, f"切换到「{name}」后课程数 {got} != {count}")
            if overviews:
                page.click(".product-tab.shortcut")
                page.wait_for_timeout(120)
                got = page.evaluate("() => document.querySelectorAll('.lesson').length")
                check(got == len(overviews), f"售前全景导览快捷入口课程数 {got} != {len(overviews)}")
            page.locator(".product-tab", has_text="全部课程").first.click()
            page.wait_for_timeout(120)
            check(page.evaluate("() => document.querySelectorAll('.lesson').length") == total, "回到全部课程后数量不符")

            page.fill("#search", "角色")
            page.wait_for_timeout(150)
            got = page.evaluate("() => document.querySelectorAll('.lesson').length")
            check(0 < got < total, f"搜索结果数量异常: {got}")
            page.click("#reset-filters")
            page.wait_for_timeout(150)
            check(page.evaluate("() => document.querySelectorAll('.lesson').length") == total, "清除筛选后数量不符")

            page.click("#toggle-done")
            page.wait_for_timeout(120)
            check(page.evaluate("() => document.querySelectorAll('.lesson.is-done').length") == 1, "标记已学未生效")
            page.click("#toggle-done")
            page.wait_for_timeout(120)
            check(page.evaluate("() => document.querySelectorAll('.lesson.is-done').length") == 0, "取消已学未生效")

            # 媒体可读时追加进度/章节/播放校验
            try:
                page.wait_for_function("() => document.getElementById('media').readyState >= 1", timeout=6000)
                media_ok = True
            except Exception:
                media_ok = False
            if media_ok:
                dur = page.evaluate("() => document.getElementById('media').duration")
                check(dur > 0, f"媒体 duration 异常: {dur}")
                page.evaluate("""() => { const s = document.getElementById('vctrl-seek'); s.value = '500';
                  s.dispatchEvent(new Event('input', {bubbles:true})); s.dispatchEvent(new Event('change', {bubbles:true})); }""")
                page.wait_for_timeout(350)
                t_mid = page.evaluate("() => document.getElementById('media').currentTime")
                check(abs(t_mid - dur / 2) < 3, f"进度条拖到 50% 后 currentTime={t_mid:.2f}，预期约 {dur/2:.2f}")
                target = first["chapters"][min(2, len(first["chapters"]) - 1)][0]
                page.evaluate("(i) => document.querySelectorAll('#chapters button')[i].click()", min(2, len(first["chapters"]) - 1))
                page.wait_for_timeout(500)
                t_ch = page.evaluate("() => document.getElementById('media').currentTime")
                check(abs(t_ch - target) < 1.5, f"章节跳转 currentTime={t_ch:.2f}，预期约 {target}")
                page.evaluate("() => { const v = document.getElementById('media'); v.muted = true; return v.play(); }")
                page.wait_for_timeout(800)
                adv = page.evaluate("() => ({paused: document.getElementById('media').paused, t: document.getElementById('media').currentTime})")
                check((not adv["paused"]) and adv["t"] > t_ch, f"静音播放未推进: {adv}")
                page.evaluate("() => document.getElementById('media').pause()")
                notes.append(f"media=played(duration={dur:.2f}s)")
            else:
                msg = "媒体未加载，跳过进度/章节/播放校验（CI 无私有媒体时正常）"
                if args.require_media:
                    check(False, msg)
                else:
                    notes.append("SKIP " + msg)

            poster = page.evaluate("() => document.getElementById('media').poster")
            check(all(quote(x) in poster or x in poster for x in [first["id"], "封面.jpg" if not args.base_url else "cover.jpg"]),
                  f"默认课海报路径异常: {poster}")
            check(not page_errors, f"交互过程脚本错误: {page_errors}")
            ctx.close()

            # ---- 内嵌模式 ----
            ctx = browser.new_context(viewport={"width": 1000, "height": 760})
            page = ctx.new_page()
            page.goto(page_url(academy, args.base_url, f"?embed=1#{first['id']}"), wait_until="load")
            page.wait_for_timeout(900)
            emb = page.evaluate("""() => ({mast: getComputedStyle(document.querySelector('.mast')).display,
              theater: getComputedStyle(document.getElementById('vctrl-theater')).display,
              title: document.getElementById('lesson-title').textContent})""")
            check(emb["mast"] == "none" and emb["theater"] == "none" and emb["title"] == first["title"], f"内嵌模式异常: {emb}")
            ctx.close()
        finally:
            browser.close()

    for n in notes:
        print("·", n)
    if failures:
        print(f"FAIL {len(failures)} 项")
        return 1
    print(f"PASS ui_smoke ({len(VIEWPORTS)} viewports + interactions + embed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
