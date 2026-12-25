from math import ceil, sin
from pathlib import Path
from functools import lru_cache
import sys

from PIL import ImageDraw, Image

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / 'ep01-bread-sodium-455'))
from film import (W, H, FPS, PAPER, INK, WHITE, GREEN, MINT, PEACH, MUTED, RED, LINE,
                  font, text, line, roundbox, ellipse, layer, paste, table_art, toast,
                  frame, title, introduction, portrait_at, package_panel, ease)

GOLD = '#f4d56e'
DARK_GOLD = '#88581e'


@lru_cache
def breakfast():
    im = table_art().copy()
    # A porcelain cup of soy milk and two chopsticks on the breakfast table.
    ellipse(im, (723, 51, 902, 222), '#edf1e8', '#6b8f86', 4)
    ellipse(im, (742, 68, 883, 201), '#f7e3b6', '#c2aa7e', 5)
    line(im, [(98, 570), (342, 707)], '#97583c', 13)
    line(im, [(111, 558), (365, 695)], '#a96344', 13)
    return im


@lru_cache
def bag(side):
    im = layer(396, 575)
    green = side == '左边'
    face, pale = (GREEN, '#d2e2d0') if green else (RED, '#f1c6a6')
    ImageDraw.Draw(im).polygon([(110, 38), (282, 38), (269, 88), (349, 158), (366, 504),
                                (343, 540), (54, 540), (27, 503), (48, 159), (130, 88)],
                               fill=pale, outline=face, width=4)
    roundbox(im, (112, 29, 282, 55), 12, face)
    line(im, [(132, 76), (262, 76)], face, 8)
    for x in range(142, 260, 24):
        line(im, [(x, 92), (x - 8, 111), (x - 35, 132)], '#fcf0d6', 3)
    roundbox(im, (54, 154, 342, 518), 38, '#f5e6c5')
    paste(im, toast(242, -12, 459 if green else 460), 70, 171)
    paste(im, toast(218, 6, 456 if green else 457), 96, 202)
    roundbox(im, (38, 378, 357, 516), 26, face)
    text(im, 197, 404, '原味切片面包', 37, WHITE, True, 'mt')
    text(im, 197, 463, side + '这袋', 29, WHITE, True, 'mt')
    for x in range(72, 344, 19):
        line(im, [(x, 522), (x - 2, 533)], face, 2)
    return im


def note(im, y=1433):
    text(im, 84, y, '中文标签示例 · 食品产品库收录版本', 33, MUTED, True)
    text(im, 84, y + 56, '买时以手中包装为准', 40, INK, True)


@lru_cache
def opening():
    im = frame()
    text(im, 84, 274, '面包里的钠', 45, MUTED, True)
    text(im, 84, 349, '哪袋钠更多？', 108, INK, True)
    roundbox(im, (84, 509, 394, 593), 40, GOLD)
    text(im, 239, 529, '中文标签示例', 42, INK, True, 'mt')
    paste(im, breakfast(), 43, 677)
    text(im, 84, 1505, '包装示意 · 买时以手中包装为准', 35, INK, True)
    return im


@lru_cache
def label():
    im = frame()
    title(im, '翻到包装背面')
    roundbox(im, (97, 507, 997, 1348), 40, '#e2d3b7')
    roundbox(im, (84, 494, 983, 1335), 40, WHITE)
    text(im, 133, 555, '营养成分表', 72, INK, True)
    text(im, 134, 673, '左边这袋', 40, GREEN, True)
    line(im, [(131, 758), (936, 758)], INK, 4)
    text(im, 136, 809, '项目', 43, MUTED, True)
    text(im, 914, 809, '每100克', 51, INK, True, 'rt')
    for row, (name, value) in enumerate((('能量', '1241千焦'), ('蛋白质', '8.9克'), ('钠', '239毫克'))):
        y = 901 + row * 122
        line(im, [(131, y), (936, y)], LINE, 2)
        text(im, 139, y + 32, name, 53, INK, name == '钠')
        text(im, 914, y + 32, value, 55, INK, name == '钠', 'rt')
    note(im, 1408)
    return im


@lru_cache
def comparison():
    im = frame()
    title(im, '把两袋放一起看')
    roundbox(im, (84, 495, 996, 600), 23, GOLD)
    text(im, 540, 517, '两袋都是每100克', 56, INK, True, 'mt')
    note(im, 1420)
    return im


@lru_cache
def data_card(side, show):
    green = side == '左边'
    face, pale = (GREEN, MINT) if green else (RED, PEACH)
    im = layer(436, 506)
    roundbox(im, (0, 0, 435, 500), 34, WHITE)
    roundbox(im, (0, 0, 435, 121), 34, pale)
    roundbox(im, (0, 87, 435, 121), 0, pale)
    text(im, 218, 32, side + '这袋', 52, face, True, 'mt')
    text(im, 218, 156, '原味切片面包', 37, MUTED, True, 'mt')
    text(im, 218, 218, '每100克', 41, INK, True, 'mt')
    roundbox(im, (29, 304, 406, 461), 23, '#f8e7a6')
    text(im, 56, 326, '钠', 41, INK, True)
    if show:
        text(im, 57, 382, '239' if green else '354', 83, face, True, latin=True)
        text(im, 216, 402, '毫克', 46, face, True)
    return im


@lru_cache
def scale():
    im = frame()
    title(im, '右边这袋', '吃50克怎么算？')
    text(im, 84, 548, '每100克含钠354毫克', 43, MUTED, True)
    ellipse(im, (211, 994, 865, 1121), '#e7cca5')
    roundbox(im, (260, 835, 820, 1059), 58, '#9cad9e', GREEN, 3)
    roundbox(im, (252, 824, 827, 1032), 59, '#d6e3d2', GREEN, 4)
    ellipse(im, (226, 760, 852, 900), '#a9bda9', GREEN, 4)
    ellipse(im, (226, 739, 852, 882), '#e2ebdc', GREEN, 4)
    roundbox(im, (359, 912, 720, 1001), 21, INK)
    ellipse(im, (299, 940, 329, 970), '#8fa593')
    ellipse(im, (750, 940, 780, 970), '#8fa593')
    text(im, 540, 925, '50克', 55, '#e6f5d0', True, 'mt')
    note(im, 1416)
    return im


@lru_cache
def recap():
    im = frame(True)
    title(im, '重量一样，', '再比钠', True)
    for y, name, value in ((673, '先找同一列', '每100克'), (945, '再看同一行', '钠（毫克）')):
        roundbox(im, (84, y, 996, y + 220), 33, '#31584a', '#5b7f6d', 3)
        text(im, 131, y + 39, name, 42, '#e5ead7', True)
        text(im, 131, y + 110, value, 68, WHITE, True)
    text(im, 84, 1352, '买时以手中包装为准', 43, '#e5ead7', True)
    return im


@lru_cache
def outro():
    im = frame()
    title(im, '下期想听什么？')
    paste(im, breakfast(), 43, 543)
    paste(im, bag('左边').resize((236, 343), Image.Resampling.LANCZOS), 99, 650)
    paste(im, bag('右边').resize((236, 343), Image.Resampling.LANCZOS), 748, 789)
    roundbox(im, (222, 590, 858, 1374), 49, WHITE)
    portrait_at(im, 375, 673, 330, '#b38855')
    text(im, 540, 1067, '宋医生', 78, INK, True, 'mt')
    return im


def cover():
    im = frame(True)
    text(im, 84, 300, '买面包，', 122, WHITE, True)
    text(im, 84, 470, '先看这一行', 155, '#f5c18a', True)
    line(im, [(89, 664), (964, 664)], '#c08150', 7)
    roundbox(im, (86, 803, 996, 1618), 49, '#ead4ab')
    roundbox(im, (108, 827, 972, 1594), 40, PAPER, '#f8edcf', 3)
    text(im, 149, 916, '面包里的钠', 46, MUTED, True)
    paste(im, toast(324, -17, 479), 116, 1081)
    paste(im, toast(296, 19, 480), 127, 1111)
    portrait_at(im, 472, 904, 421, '#b28154')
    roundbox(im, (522, 1390, 844, 1503), 52, GREEN)
    text(im, 683, 1416, '宋医生', 62, WHITE, True, 'mt')
    im.save(ROOT / '面包里的钠-全中文版封面.png', optimize=True)


def captions(im, t, cues):
    cue = next((cue for cue in cues if cue['start'] - .025 <= t < cue['end']), None)
    if cue is None:
        return
    words = cue['text'].replace('‘', '“').replace('’', '”')
    rows = [words]
    if font(58, True).getlength(words) > 818:
        splits = [i + 1 for i, char in enumerate(words) if char == '，' and 3 < i < len(words)-4]
        cut = min(splits, key=lambda k: abs(k-len(words)/2)) if splits else ceil(len(words)/2)
        rows = [words[:cut], words[cut:]]
    length = ceil(max(font(58, True).getlength(row) for row in rows)) + 62
    assert length <= 912, rows
    x = (W - length) // 2
    y = 1711 - (38 + 76 * len(rows))
    roundbox(im, (x, y, x + length, 1711), 25, '#18382f')
    for i, row in enumerate(rows):
        text(im, W // 2, y + 22 + 76 * i, row, 58, WHITE, True, 'mt')


def animation(t, schedule):
    starts, cues, duration = schedule['starts'], schedule['cues'], schedule['duration']
    index = max(index for index, start in enumerate(starts) if start <= t)
    phase = t - starts[index]
    hit = lambda k, lag=0: t >= cues[k]['start'] + lag
    if index == 0:
        im = opening().copy()
        for i, side in enumerate(('左边', '右边')):
            y = 759 + 26*i + 61*(1-ease((phase-.13*i)/.68)) + 5*sin(t*2.3+i)
            ellipse(im, (151 + i*422, 1265 + i*23, 453 + i*422, 1322 + i*23), '#c29262')
            paste(im, bag(side), 105 + i*422, y)
    elif index == 1:
        im = introduction().copy()
        if hit(2, .4):
            width = max(8, round(162 * abs(1 - 2*ease((t - cues[2]['start'] - .4)/.6))))
            image = package_panel(hit(2, .64)).resize((width, 160), Image.Resampling.BICUBIC)
            paste(im, image, (W-width)//2, 1350)
    elif index == 2:
        im = label().copy()
        for cue, lag, coords in ((3, .50, (115, 530, 554, 659)), (4, .12, (114, 1138, 951, 1240)),
                                  (4, .76, (663, 785, 945, 883))):
            if hit(cue, lag):
                sweep = round(360*ease((t - cues[cue]['start'] - lag)/.48))
                ImageDraw.Draw(im).arc(coords, -92, -92+sweep, fill='#c88319', width=9)
    elif index == 3:
        im = comparison().copy()
        for i, side in enumerate(('左边', '右边')):
            paste(im, data_card(side, hit(6+i, .18)), 84 + 477*i,
                  654 + 48*(1-ease((phase-.12*i)/.47)))
        if hit(8, .24):
            roundbox(im, (84, 652, 518, 1155), 33, None, GREEN, 7)
            roundbox(im, (84, 1211, 996, 1333), 28, MINT)
            text(im, 540, 1244, '同样重，左边钠更少', 54, GREEN, True, 'mt')
    elif index == 4:
        im = scale().copy()
        paste(im, toast(278, -10), 404, 600 - 72*(1-ease(phase/.65)))
        if hit(10, .47):
            roundbox(im, (84, 1174, 996, 1367), 32, WHITE)
            text(im, 123, 1204, '50克是100克的一半', 44, MUTED, True)
            text(im, 123, 1282, '354毫克 ÷ 2 ＝', 53, INK, True)
            if hit(11, .04):
                roundbox(im, (578, 1260, 945, 1351), 18, GOLD)
                text(im, 760, 1275, '177毫克', 63, INK, True, 'mt')
    elif index == 5:
        im = recap().copy()
        for cue_index, y in ((12, 729), (13, 1004)):
            if hit(cue_index, .30):
                ellipse(im, (825, y, 930, y+105), GOLD)
                line(im, [(848, y+54), (869, y+71), (906, y+35)], GREEN, 9)
    else:
        im = outro().copy()
        if hit(15):
            roundbox(im, (290, 1204, 552, 1284), 39, MINT)
            text(im, 421, 1226, '评论区留言', 38, INK, True, 'mt')
        if hit(17):
            roundbox(im, (573, 1204, 783, 1284), 39, GREEN)
            text(im, 678, 1226, '关注我', 38, WHITE, True, 'mt')
    captions(im, t, cues)
    roundbox(im, (84, 1794, 996, 1800), 3, '#708577' if index in (1, 5) else LINE)
    roundbox(im, (84, 1794, 84 + max(7, round(912*t/duration)), 1800), 3,
             GOLD if index in (1, 5) else GREEN)
    return im
