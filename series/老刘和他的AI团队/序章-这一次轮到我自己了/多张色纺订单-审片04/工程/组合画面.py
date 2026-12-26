"""保留上一版的字幕渲染和业务动画，在 04 中替换影像入口和场景。"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRST = HERE.parents[1] / "多张色纺订单-完整私密样片"

ALIASES = {
    "blue-tote:0":"cart-final", "blue-tote:1":"cart-final", "blue-tote:2":"logistics", "blue-tote:3":"logistics",
    "keyboard":"screen", "notebook":"meeting", "desk-night":"screen", "desk":"office",
    "old-office:0":"office", "old-office:1":"screen", "old-office:2":"screen",
    "spindles":"roving-final", "mill-wide":"mill", "old-mill:1":"carding", "mill-lit":"fibers",
    "yarn-hands:0":"meeting", "yarn-hands:1":"roving-final", "yarn-hands:2":"closing", "yarn-hands:3":"fibers",
    "warehouse":"cart-final", "dusk":"closing", "roving":"roving-final", "denim-detail":"review",
}

PALETTE = {
    "ink":(243, 249, 250), "charcoal":(37,59,71), "slate":(219,235,240),
    "paper":(253,251,244), "white":(22,47,62), "mist":(49,79,93),
    "brass":(11,91,119), "blue":(51,104,152), "burgundy":(74,109,139),
}


def between(source, start, end, replacement):
    a = source.index(start)
    b = source.index(end,a+len(start))
    return source[:a]+replacement.rstrip()+"\n"+source[b:]


def assemble_swift(path):
    source = (FIRST/"工程/画面.swift").read_text()
    import re
    for key, rgb in PALETTE.items():
        values = ", ".join(map(str,rgb))
        source, times = re.subn(rf"^let {key} = color\([^\n]+\)",f"let {key} = color({values})",
                                source,flags=re.MULTILINE)
        assert times == 1, key
    declared = ", ".join(f'"{a}":"{b}"' for a,b in ALIASES.items())
    source = between(source,"var images:", "func photo(", f"""
let files = [{declared}]
var images: [String: CGImage] = [:]
func image(_ id: String) -> CGImage {{
    let key = files[id] ?? id
    if let cached = images[key] {{ return cached }}
    let file = assets.appendingPathComponent(key + ".png")
    guard let source = CGImageSourceCreateWithURL(file as CFURL, nil),
          let still = CGImageSourceCreateImageAtIndex(source, 0, nil) else {{
        fatalError("缺少 04 素材 \\(file.path)")
    }}
    images[key] = still
    return still
}}
""")
    source = between(source,"func scene(","func enter(", """
func scene(_ id: String, _ progress: CGFloat, crop: CGFloat = 0, travel: CGFloat = 1) {
    photo(id, progress, crop, travel)
}
func field(_ image: String, _ p: CGFloat, _ mark: String) {
    photo(image, p, 0.06)
    grad(point(69,0),point(1228,0),[fade(ink,1),fade(ink,0.95),fade(ink,0.79)],[0,0.70,1])
    badge(mark)
}
""")
    source = source.replace("color(43, 58, 61)", "color(222, 236, 240)")
    source = source.replace("rule(80, 557, 1200, 557", "rule(80, 540, 1200, 540")
    source = source.replace("81, 596, 25", "81, 573, 25")
    source = source.replace("size*0.66, ink", "size*0.66, white")
    source = source.replace("y+116, 29, ink", "y+116, 29, white")
    source = source.replace("y+83,28,ink","y+83,28,white").replace("y+114,23,ink","y+114,23,white")
    source = source.replace("y+28, 23, paint", "y+28, 23, white")
    source = between(source, "    if !distributing {", '    title("按细纱任务分配粗纱卷装")', "")
    source = source.replace("_ p: CGFloat, distributing: Bool)", "_ p: CGFloat)")
    source = source.replace('scene(question ? "yarn-hands:0" : "yarn-hands:2", p, crop:0.10)',
                            'scene("closing", p, crop:0.045)')
    source = source.replace("[fade(ink,0.97),fade(ink,0.79),fade(ink,0.29)],[0,0.59,1]",
                            "[fade(ink,1),fade(ink,0.96),fade(ink,0.12)],[0,0.59,1]")
    source = source.replace('photo("dusk", p)','photo("mill", p)')
    source = source.replace("[fade(ink,0.98),fade(ink,0.41)]","[fade(ink,1),fade(ink,0.20)]")
    source = source.replace('box(0,0,1280,720,ink)\n        layer(appear(elapsed,0.09,0.23))',
                            'box(0,0,1280,720,ink)\n        box(124,178,8,332,brass,4)\n'
                            '        box(146,178,1003,332,color(226,238,242),9)\n'
                            '        layer(appear(elapsed,0.09,0.23))')
    for a,b in (("128, 241","181, 241"),("128, 298","181, 298"),("124, 400","179, 400"),
                ("124, 476","179, 476")):
        source = source.replace(a,b)
    source = between(source,'    case "team":','    case "orders":','''
    case "team":
        teamFlow(p,elapsed)
    case "why":
        openingQuestion(p,elapsed)
    case "fibers":
        scene("fibers",p)
        badge("AI 画面 · 并条棉条情境")
    case "roving":
        scene("roving",p)
        badge("AI 画面 · 粗纱卷装情境")
    ''')
    source = between(source,'    case "preflight", "dispatch-roving":','    case "trace", "plan":','''
    case "preflight":
        spinningFlow(elapsed,p,length)
    case "dispatch-roving":
        stages(elapsed,p)
    ''')
    source = source.replace('case "tools", "worksite":\n        building(mode,p,elapsed)',
                            'case "tools":\n        building(mode,p,elapsed)\n'
                            '    case "worksite","handoff":\n        constructionCut(p,elapsed,close:mode == "handoff")')
    source = source.replace('kind == "tools" ? CGFloat(i)*0.92 : CGFloat(i)*0.23',
                            'CGFloat(i)*0.33')
    source = source.replace('case "review", "decisions", "orca":',
                            'case "decisions", "review-wide", "review-detail":\n'
                            '        retrospective(p,elapsed,mode)\n    case "review", "orca":')
    source = source.replace('    case "end-title", "end-question":',
                            '    case "outro-orders","outro-plan","outro-team","outro-desk","outro-pause":\n'
                            '        concludingWitness(mode,p,elapsed)\n    case "end-title", "end-question":')
    source = source.replace('if [3,19,23].contains(shot.section) {',
                            'if [3,19,23].contains(shot.section) && !mode.hasPrefix("outro-") {')
    source = source.replace("fade(ink,0.91),6", "fade(ink,0.95),6")
    source = source.replace("[fade(ink,0), fade(ink,0.82)]", "[fade(ink,0), fade(ink,0.47)]")
    source = source.replace("fade(ink,0.86), 10", "fade(ink,0.96), 10")
    extra = (HERE/"明亮场景.swift").read_text()
    source = source.replace("func present(",extra+"\nfunc present(")
    path.write_text(source)
