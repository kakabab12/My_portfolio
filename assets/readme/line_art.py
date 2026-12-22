"""배너에 쓰는 선 그림과 색. 글자는 도형(path)으로 바꿔 넣어 글꼴이 없어도 똑같이 보인다.

글꼴: Noto Sans CJK KR (SIL Open Font License 1.1). fonttools 가 필요하다.
"""
from functools import lru_cache
from fontTools.ttLib import TTCollection
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONT_DIR = "/usr/share/fonts/opentype/noto/"
FILES = {"bold": "NotoSansCJK-Bold.ttc", "regular": "NotoSansCJK-Regular.ttc", "medium": "NotoSansCJK-Medium.ttc"}

DARK = dict(bg0="#0d1117", bg1="#132238", ink="#f0f6fc", sub="#c9d1d9", mute="#8b949e", line="#9fb3c8",
            acc="#4fa3ff", acc2="#ffb454", acc3="#3fb99a", grid="#1f2a3a", paper="#1b2636")
LIGHT = dict(bg0="#f6f8fa", bg1="#e6eef7", ink="#1f2328", sub="#30363d", mute="#57606a", line="#3d5a78",
             acc="#1f6feb", acc2="#d97706", acc3="#1a7f64", grid="#dde5ee", paper="#ffffff")


@lru_cache(None)
def font(weight):
    for f in TTCollection(FONT_DIR + FILES[weight], lazy=True).fonts:
        if "KR" in f["name"].getDebugName(1) and "Mono" not in f["name"].getDebugName(1):
            return f, f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm
    raise SystemExit("Noto Sans CJK KR 글꼴이 없습니다")


def width(text, size, weight="regular", spacing=0):
    f, _, cmap, upm = font(weight)
    return sum(f["hmtx"][cmap[ord(c)]][0] for c in text) * size / upm + spacing * max(len(text) - 1, 0)


def text(s, x, y, size, fill, weight="regular", spacing=0, anchor="start", maxw=None):
    """글자를 path 로. maxw 를 넘으면 글자 크기를 줄인다."""
    if maxw:
        while width(s, size, weight, spacing) > maxw and size > 10:
            size -= 0.5
    f, gs, cmap, upm = font(weight)
    k = size / upm
    if anchor == "middle":
        x -= width(s, size, weight, spacing) / 2
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for c in s:
        g = cmap[ord(c)]
        gs[g].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += f["hmtx"][g][0] * k + spacing
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


# ---------------------------------------------------------------- 선 그림 (260 x 150 칸 안에 그림)
def G(c, body, w=4):
    return (f'<g fill="none" stroke="{c["line"]}" stroke-width="{w}" stroke-linecap="round" '
            f'stroke-linejoin="round">{body}</g>')


def J(c, pts, r=7):
    return (f'<g fill="{c["bg0"]}" stroke="{c["acc"]}" stroke-width="3.5">'
            + "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y in pts) + "</g>")


def cube(c, x, y, s=16, col="acc2"):
    return f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="2" fill="{c[col]}"/>'


def ground(c, x0=0, x1=260, y=146):
    return f'<path d="M{x0},{y} H{x1}" stroke="{c["mute"]}" stroke-width="2" opacity=".6"/>'


def one_arm(c, bx, flip=1, held="acc2"):
    f = flip
    p = [(bx, 96), (bx + 62 * f, 36), (bx + 118 * f, 58)]
    tx = bx + 118 * f
    return (G(c, f'<path d="M{bx-24},146 h48 v-12 h-48 z" fill="{c["bg1"]}"/><path d="M{bx},134 V96"/>'
                 f'<path d="M{p[0][0]},{p[0][1]} L{p[1][0]},{p[1][1]} L{p[2][0]},{p[2][1]} V88"/>'
                 f'<path d="M{tx-11},88 h22 M{tx-10},88 v18 M{tx+10},88 v18"/>')
            + cube(c, tx - 8, 92, 16, held) + J(c, p))


def m_arm(c): return ground(c) + one_arm(c, 60) + cube(c, 116, 130, 16, "mute")


def m_two(c):
    a = '<g transform="translate(0 29) scale(.8)">'
    return ground(c) + f'{a}{one_arm(c, 24)}</g><g transform="translate(260 0) scale(-1 1)">{a}{one_arm(c, 24, 1, "acc3")}</g></g>'


HAND = {0: (62, 146), 1: (36, 126), 2: (18, 104), 3: (5, 86), 4: (-7, 70), 5: (36, 74), 6: (28, 46), 7: (24, 26), 8: (20, 8),
        9: (56, 68), 10: (52, 38), 11: (50, 17), 12: (48, -2), 13: (76, 72), 14: (78, 44), 15: (79, 25), 16: (80, 8),
        17: (94, 84), 18: (102, 62), 19: (107, 47), 20: (111, 32)}
BONES = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12), (9, 13), (13, 14),
         (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]


def hand(c, nine=False, tx=0, ty=0, s=1.0, mirror=False):
    ids = range(9) if nine else range(21)
    b = [x for x in BONES if x[0] in ids and x[1] in ids]
    t = f'translate({tx} {ty}) scale({-s if mirror else s} {s})'
    ln = "".join(f'<path d="M{HAND[a][0]},{HAND[a][1]} L{HAND[z][0]},{HAND[z][1]}"/>' for a, z in b)
    faint = "" if not nine else ('<g opacity=".28">' + G(c, "".join(
        f'<path d="M{HAND[a][0]},{HAND[a][1]} L{HAND[z][0]},{HAND[z][1]}"/>' for a, z in BONES if (a, z) not in b), 3) + "</g>")
    dots = "".join(f'<circle cx="{HAND[i][0]}" cy="{HAND[i][1]}" r="{5 if i in (4,8,12,16,20) else 4}" '
                   f'fill="{c["acc2"] if i == 4 or i == 8 else c["acc3"] if i in (12,16,20) else c["ink"]}"/>' for i in ids)
    return (f'<g transform="{t}">{faint}<g stroke="{c["acc"]}" stroke-width="3" stroke-linecap="round">{ln}</g>{dots}</g>')


def flow(c, d):
    return (f'<path d="{d}" fill="none" stroke="{c["acc"]}" stroke-width="2" stroke-dasharray="6 7" opacity=".8">'
            f'<animate attributeName="stroke-dashoffset" from="26" to="0" dur="1.6s" repeatCount="indefinite"/></path>')


def m_hand_arm(c):
    return hand(c, True, 14, 14, .82) + flow(c, "M104,70 H140") + f'<g transform="translate(128 26) scale(.8)">{one_arm(c, 30)}{ground(c, 2, 160)}</g>'


def m_points(c):
    return hand(c, True, 14, 14, .85) + flow(c, "M108,74 H150") + J(c, [(180, 50), (212, 34), (212, 66), (240, 50), (196, 100)], 6) + \
        G(c, '<path d="M180,50 L212,34 L240,50 L212,66 Z M196,100 L212,66"/>', 2.5) + J(c, [(180, 50), (212, 34), (212, 66), (240, 50), (196, 100)], 6)


def m_book(c):
    return G(c, f'<path d="M130,34 C100,16 60,16 30,26 V128 C60,118 100,118 130,136 C160,118 200,118 230,128 V26 C200,16 160,16 130,34 Z" fill="{c["paper"]}"/>'
                '<path d="M130,34 V136"/>') + G(c, '<path d="M52,50 C72,45 92,46 110,53 M52,72 C72,67 92,68 110,75 M52,94 C72,89 92,90 110,97" opacity=".55"/>', 3) + \
        f'<path d="M152,54 C170,46 190,45 208,50 M152,76 C170,68 190,67 208,72" fill="none" stroke="{c["acc"]}" stroke-width="3" stroke-linecap="round"/>'


def sheet(c, x, y, w=92, h=116, acc="acc"):
    return G(c, f'<path d="M{x},{y} h{w-22} l22,22 v{h-22} h-{w} z" fill="{c["paper"]}"/><path d="M{x+w-22},{y} v22 h22"/>') + \
        f'<path d="M{x+16},{y+40} h{w-34} M{x+16},{y+58} h{w-32} M{x+16},{y+76} h{w-48}" stroke="{c[acc]}" stroke-width="3.5" stroke-linecap="round"/>'


def m_papers(c): return f'<g opacity=".55">{sheet(c, 44, 8)}</g>' + sheet(c, 96, 24)


def m_calendar(c):
    cells = ""
    for r in range(3):
        for k in range(6):
            col = {(0, 3): "acc", (1, 1): "acc", (1, 4): "acc3", (2, 2): "acc2"}.get((r, k), "grid")
            cells += f'<rect x="{62+k*24}" y="{66+r*24}" width="16" height="16" rx="3" fill="{c[col]}"/>'
    return G(c, f'<rect x="46" y="20" width="168" height="124" rx="10" fill="{c["paper"]}"/><path d="M46,52 H214 M84,10 V30 M176,10 V30"/>') + cells


def m_terminal(c):
    return G(c, f'<rect x="34" y="16" width="196" height="126" rx="10" fill="{c["paper"]}"/><path d="M34,44 H230"/>') + \
        "".join(f'<circle cx="{52+i*16}" cy="30" r="4.5" fill="{c[k]}"/>' for i, k in enumerate(("acc2", "acc3", "acc"))) + \
        f'<path d="M56,66 l16,12 l-16,12" fill="none" stroke="{c["acc"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>' \
        f'<path d="M84,90 h52 M56,112 h96" stroke="{c["mute"]}" stroke-width="4" stroke-linecap="round"/>'


def m_ruler(c):
    ticks = "".join(f'<path d="M{24+i*16},146 v{-18 if i % 4 == 0 else -10}"/>' for i in range(14))
    return f'<g transform="translate(22 -10)">{one_arm(c, 60)}</g>' + G(c, f'<path d="M16,146 H244"/>{ticks}', 3)


def m_bars(c):
    v = [38, 52, 70, 88, 112]
    return ground(c, 20, 240) + "".join(f'<rect x="{44+i*38}" y="{146-h}" width="24" height="{h}" rx="4" fill="{c["acc" if i == 4 else "line"]}" opacity="{1 if i == 4 else .55}"/>' for i, h in enumerate(v)) + \
        G(c, '<path d="M56,92 L94,76 L132,58 L170,40 L208,16" />', 3).replace(c["line"], c["acc2"])


def iso(c, x, y, s, col):
    h = s * .5
    return (f'<g stroke="{c["bg0"]}" stroke-width="2" stroke-linejoin="round" fill="{c[col]}">'
            f'<path d="M{x},{y} l{s},{h} l{-s},{h} l{-s},{-h} z"/><path opacity=".8" d="M{x-s},{y+h} l{s},{h} v{s} l{-s},{-h} z"/>'
            f'<path opacity=".6" d="M{x+s},{y+h} l{-s},{h} v{s} l{s},{-h} z"/></g>')


def m_cubes(c): return iso(c, 90, 66, 38, "acc") + iso(c, 176, 66, 38, "acc3") + iso(c, 133, 10, 38, "acc2")


def bin_(c, x, y, col="acc"):
    return G(c, f'<path d="M{x},{y} h52 l-6,40 h-40 z" fill="{c["paper"]}"/>', 4).replace(c["line"], c[col])


def m_stack(c):
    return ground(c) + f'<g transform="translate(-14 0)">{one_arm(c, 40)}</g>' + bin_(c, 176, 104) + bin_(c, 176, 60, "acc3") + bin_(c, 118, 104)


def m_slides(c):
    return G(c, f'<rect x="38" y="14" width="184" height="104" rx="8" fill="{c["paper"]}"/><path d="M130,118 V134 M100,146 L130,132 L160,146"/>') + \
        f'<path d="M58,40 h70 M58,58 h54 M58,76 h62" stroke="{c["mute"]}" stroke-width="4" stroke-linecap="round"/>' + \
        "".join(f'<rect x="{148+i*18}" y="{98-h}" width="12" height="{h}" rx="2" fill="{c[k]}"/>' for i, (h, k) in enumerate(((22, "line"), (38, "acc3"), (58, "acc"))))


def m_folder(c):
    return f'<g transform="translate(20 -8)">{sheet(c, 66, 6, 84, 90, "acc")}</g>' + \
        G(c, f'<path d="M46,56 h58 l14,16 h96 v70 h-168 z" fill="{c["bg1"]}"/>')


def m_can(c):
    return G(c, f'<rect x="20" y="52" width="74" height="48" rx="8" fill="{c["paper"]}"/><path d="M94,76 C124,76 118,34 148,34 S172,76 196,76"/>'
                f'<path d="M36,100 v14 M78,100 v14"/><rect x="196" y="48" width="46" height="56" rx="8" fill="{c["paper"]}"/>') + \
        J(c, [(210, 64), (228, 64), (210, 88), (228, 88)], 4) + text("CAN", 57, 83, 20, c["acc"], "bold", 0, "middle") + flow(c, "M94,90 C130,90 124,122 154,122 S176,90 196,90")


def m_camera_stand(c):
    return ground(c, 10, 250) + G(c, f'<path d="M70,146 V34 M46,146 h48"/><rect x="58" y="12" width="44" height="24" rx="6" fill="{c["paper"]}" transform="rotate(24 80 24)"/>') + \
        f'<path d="M150,134 l72,0 l14,12 l-72,0 z" fill="{c["paper"]}" stroke="{c["mute"]}" stroke-width="2"/>' + \
        flow(c, "M100,38 L158,134") + flow(c, "M104,34 L226,134") + f'<circle cx="100" cy="35" r="5" fill="{c["acc"]}"/>'


def m_face(c):
    return G(c, f'<rect x="30" y="10" width="90" height="132" rx="10" fill="{c["paper"]}"/><path d="M58,126 h34"/>') + \
        f'<path d="M66,44 l0,34 l9,-8 l7,14 l8,-4 l-7,-13 l12,-1 z" fill="{c["acc"]}"/>' + flow(c, "M168,72 H124") + \
        G(c, f'<ellipse cx="204" cy="74" rx="36" ry="46" fill="{c["bg1"]}"/>') + \
        f'<g fill="{c["acc3"]}"><circle cx="190" cy="62" r="4"/><circle cx="218" cy="62" r="4"/></g><circle cx="204" cy="78" r="5" fill="{c["acc2"]}"/>' + \
        G(c, '<ellipse cx="204" cy="98" rx="10" ry="6"/>', 3)


def m_rover(c):
    return ground(c) + G(c, f'<rect x="30" y="96" width="84" height="28" rx="6" fill="{c["paper"]}"/><rect x="40" y="70" width="64" height="26" rx="4" fill="{c["paper"]}"/><path d="M58,70 v-12 h28 v12"/>') + \
        J(c, [(48, 130), (98, 130)], 12) + flow(c, "M126,110 L164,40 L236,40 L236,118 L166,118") + \
        "".join(f'<circle cx="{x}" cy="{y}" r="6" fill="{c[k]}"/>' for x, y, k in ((164, 40, "acc2"), (236, 40, "acc3"), (236, 118, "acc2"), (166, 118, "acc3")))


def m_pulse(c):
    return G(c, f'<rect x="24" y="16" width="212" height="122" rx="10" fill="{c["paper"]}"/>') + \
        f'<path d="M40,80 h40 l12,-26 l18,58 l16,-44 l10,12 h26" fill="none" stroke="{c["acc"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>' + \
        f'<path d="M176,102 a28,28 0 1 1 46,0" fill="none" stroke="{c["grid"]}" stroke-width="9" stroke-linecap="round"/><path d="M176,102 a28,28 0 0 1 28,-46" fill="none" stroke="{c["acc2"]}" stroke-width="9" stroke-linecap="round"/>'


def m_server(c):
    return G(c, "".join(f'<rect x="28" y="{18+i*42}" width="88" height="32" rx="6" fill="{c["paper"]}"/>' for i in range(3))) + \
        "".join(f'<circle cx="46" cy="{34+i*42}" r="5" fill="{c[k]}"/>' for i, k in enumerate(("acc3", "acc", "acc2"))) + flow(c, "M122,76 H160") + \
        G(c, f'<path d="M168,40 v72 c0,18 66,18 66,0 v-72" fill="{c["paper"]}"/><ellipse cx="201" cy="40" rx="33" ry="13" fill="{c["bg1"]}"/><path d="M168,64 c0,18 66,18 66,0 M168,88 c0,18 66,18 66,0"/>')


def m_browser(c):
    return G(c, f'<rect x="30" y="16" width="200" height="126" rx="10" fill="{c["paper"]}"/><path d="M30,44 H230"/>') + \
        "".join(f'<circle cx="{48+i*16}" cy="30" r="4.5" fill="{c[k]}"/>' for i, k in enumerate(("acc2", "acc3", "acc"))) + \
        f'<path d="M50,66 h84 M50,86 h120 M50,106 h104 M50,124 h70" stroke="{c["mute"]}" stroke-width="4" stroke-linecap="round"/><rect x="184" y="62" width="30" height="30" rx="4" fill="{c["acc"]}"/>'


def m_webrobot(c):
    return G(c, f'<rect x="22" y="16" width="140" height="126" rx="10" fill="{c["paper"]}"/><path d="M22,42 H162"/>') + \
        flow(c, "M46,120 L80,74 L128,96") + f'<circle cx="46" cy="120" r="6" fill="{c["acc3"]}"/><circle cx="128" cy="96" r="6" fill="{c["acc2"]}"/>' + flow(c, "M168,80 H192") + \
        G(c, f'<rect x="196" y="66" width="48" height="36" rx="6" fill="{c["paper"]}"/>') + J(c, [(206, 108), (234, 108)], 8)


def m_board(c):
    pins = "".join(f'<path d="M{52+i*14},28 v-10"/>' for i in range(9))
    return G(c, f'<rect x="36" y="28" width="136" height="104" rx="8" fill="{c["paper"]}"/>{pins}<rect x="82" y="58" width="44" height="44" rx="4"/>') + \
        flow(c, "M176,80 H204") + iso(c, 226, 58, 20, "acc2") + f'<circle cx="54" cy="116" r="5" fill="{c["acc3"]}"/>'


def m_delivery(c):
    return ground(c) + G(c, f'<rect x="24" y="20" width="52" height="30" rx="6" fill="{c["paper"]}"/><path d="M50,50 v14"/>') + f'<circle cx="68" cy="35" r="6" fill="{c["acc"]}"/>' + \
        flow(c, "M78,38 L236,62") + flow(c, "M78,44 L130,146") + G(c, f'<rect x="150" y="84" width="76" height="60" rx="4" fill="{c["paper"]}"/><path d="M188,84 v20 M150,104 h76"/>') + \
        f'<path d="M140,96 v-22 h22 M236,96 v-22 h-22" fill="none" stroke="{c["acc3"]}" stroke-width="4" stroke-linecap="round"/>'


def m_gauge(c):
    return f'<path d="M58,130 a78,78 0 1 1 144,0" fill="none" stroke="{c["grid"]}" stroke-width="16" stroke-linecap="round"/>' \
        f'<path d="M58,130 a78,78 0 0 1 116,-100" fill="none" stroke="{c["acc"]}" stroke-width="16" stroke-linecap="round"/>' + G(c, '<path d="M130,104 L166,56"/>', 6) + J(c, [(130, 104)], 9)


def m_vla(c):
    return G(c, f'<rect x="8" y="20" width="58" height="40" rx="8" fill="{c["paper"]}"/>') + f'<circle cx="37" cy="40" r="10" fill="{c["acc"]}"/>' + \
        G(c, f'<path d="M8,86 h58 v34 h-36 l-12,14 v-14 h-10 z" fill="{c["paper"]}"/>') + f'<path d="M20,102 h34" stroke="{c["acc2"]}" stroke-width="4" stroke-linecap="round"/>' + \
        flow(c, "M72,40 L104,66") + flow(c, "M72,104 L104,80") + f'<g transform="translate(92 8) scale(.92)">{one_arm(c, 40)}{ground(c, 6, 182)}</g>'


MOTIF = {k[2:]: v for k, v in list(globals().items()) if k.startswith("m_")}


def dots(w, h, c):
    return f'<g fill="{c["grid"]}">' + "".join(f'<circle cx="{x}" cy="{y}" r="1.2"/>' for x in range(w // 2 + 60, w, 28) for y in range(18, h, 28)) + "</g>"


def frame(w, h, c, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<defs><linearGradient id="b" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["bg0"]}"/><stop offset="1" stop-color="{c["bg1"]}"/></linearGradient></defs>'
            f'<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="16" fill="url(#b)" stroke="{c["grid"]}" stroke-width="1.5"/>{dots(w, h, c)}{body}</svg>\n')
