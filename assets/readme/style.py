"""README 그림을 그리는 공통 부분: 사진 배너(webp), 선 그림 배너·단추·숫자 카드(svg).

글자는 모두 도형으로 바꾸거나 그림에 그려 넣어서, 보는 사람의 컴퓨터에 글꼴이 없어도 똑같이 보인다.
글꼴은 Noto Sans CJK KR (SIL Open Font License 1.1). fonttools 와 Pillow 가 필요하다.
"""
import io
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from line_art import DARK, LIGHT, MOTIF, dots, frame, text, width

FD = "/usr/share/fonts/opentype/noto/NotoSansCJK-"
ROOT = Path(__file__).resolve().parents[2]  # 저장소 맨 위
K = 2  # 두 배 크기로 그려 고해상도 화면에서도 또렷하게


def pf(size, w="Regular"):
    return ImageFont.truetype(f"{FD}{w}.ttc", int(size * K), index=1)  # 1 = KR


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def rounded(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def load(spec):
    """(파일, 몇 번째 장면 0~1, 자를 자리 (왼쪽, 위, 오른쪽, 아래) 비율)"""
    path, at, box = (list(spec) + [0, None])[:3] if len(spec) < 3 else spec
    p = ROOT / path
    # 일부만 내려받은 저장소에서는 git 에서 바로 꺼낸다
    im = Image.open(p if p.exists() else io.BytesIO(subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{path}"], capture_output=True, check=True).stdout))
    n = getattr(im, "n_frames", 1)
    if n > 1:
        im.seek(min(n - 1, int(n * (at or 0))))
    im = im.convert("RGB")
    if box:
        w, h = im.size
        x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
        # 그림 밖까지 잡으면 남는 자리는 모서리 색으로 채운다
        cv = Image.new("RGB", (x1 - x0, y1 - y0), im.getpixel((2, 2)))
        cv.paste(im, (-x0, -y0))
        im = cv
    return im


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def tile(cv, spec, x, y, w, h, c, r=14, shadow=True):
    x, y, w, h, r = (int(v * K) for v in (x, y, w, h, r))
    m = rounded((w, h), r)
    if shadow:
        pad = 40 * K
        s = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
        s.paste(m, (pad, pad))
        s = s.filter(ImageFilter.GaussianBlur(14 * K)).point(lambda v: int(v * (.55 if c is DARK else .22)))
        cv.paste(Image.new("RGB", s.size, (0, 0, 0)), (x - pad, y - pad + 8 * K), s)
    cv.paste(cover(load(spec), w, h), (x, y), m)
    ImageDraw.Draw(cv).rounded_rectangle((x, y, x + w - 1, y + h - 1), r, outline=mix(rgb(c["bg1"]), rgb(c["line"]), .45), width=K)


def hero(out, eyebrow, title, sub, chips, pics, layout="one", dark=True, H=360):
    """왼쪽에 글, 오른쪽에 실제 결과 사진. title 과 sub 는 \\n 으로 줄을 나눈다."""
    c = DARK if dark else LIGHT
    W = 1280
    small = Image.new("RGB", (64, 18))
    a, b = rgb(c["bg0"]), rgb(c["bg1"])
    small.putdata([mix(a, b, (x / 63 + y / 17) / 2) for y in range(18) for x in range(64)])
    cv = small.resize((W * K, H * K), Image.BICUBIC)
    # 사진 뒤에 옅은 빛
    glow = Image.new("L", (W * K // 8, H * K // 8), 0)
    ImageDraw.Draw(glow).ellipse((95 * K, -12 * K, 175 * K, 50 * K), fill=70 if dark else 46)
    glow = glow.filter(ImageFilter.GaussianBlur(14 * K)).resize(cv.size, Image.BICUBIC)
    cv.paste(Image.new("RGB", cv.size, rgb(c["acc"])), (0, 0), glow)
    d = ImageDraw.Draw(cv)
    if layout == "one":
        tile(cv, pics[0], 656, 34, 590, H - 68, c, 16)
    elif layout == "two":
        tile(cv, pics[0], 640, 30, 500, H - 96, c, 16)
        tile(cv, pics[1], 1000, H - 172, 246, 146, c, 12)
    elif layout == "tall":
        tile(cv, pics[0], 640, 34, 404, H - 68, c, 16)
        tile(cv, pics[1], 1060, 34, 186, H - 68, c, 16)
    elif layout == "grid":
        n = (len(pics) + 1) // 2
        gw, gh, g = (606 - 12 * (n - 1)) / n, (H - 60 - 12) / 2, 12
        for i, p in enumerate(pics):
            tile(cv, p, 640 + (i % n) * (gw + g), 30 + (i // n) * (gh + g), gw, gh, c, 11, False)
    tl, sl = title.split("\n"), sub.split("\n")
    size = 50 if len(tl) > 1 else 54
    while max(pf(size, "Black").getlength(t) for t in tl) > 556 * K:
        size -= 1
    ssize = 21
    while max(pf(ssize).getlength(t) for t in sl) > 560 * K:
        ssize -= .5
    lh, sh = size * 1.24, ssize * 1.55
    total = 30 + lh * len(tl) + 14 + sh * len(sl) + (54 if chips else 0)
    y = (H - total) / 2
    d.text((56 * K, y * K), eyebrow, font=pf(16, "Bold"), fill=rgb(c["acc"]))
    y += 30
    for t in tl:
        d.text((54 * K, (y + lh / 2) * K), t, font=pf(size, "Black"), fill=rgb(c["ink"]), anchor="lm")
        y += lh
    y += 14
    for t in sl:
        d.text((56 * K, (y + sh / 2) * K), t, font=pf(ssize), fill=rgb(c["sub"]), anchor="lm")
        y += sh
    if chips:
        x, y = 56, y + 20
        for i, t in enumerate(chips):
            w = pf(15, "Medium").getlength(t) / K + 26
            if x + w > 622:
                break
            d.rounded_rectangle((x * K, y * K, (x + w) * K, (y + 32) * K), 16 * K, fill=mix(rgb(c["bg0"]), rgb(c["acc"]), .16 if dark else .10),
                                outline=mix(rgb(c["bg0"]), rgb(c["acc"]), .45), width=K)
            d.text(((x + w / 2) * K, (y + 15.5) * K), t, font=pf(15, "Medium"), fill=rgb(c["ink"]), anchor="mm")
            x += w + 9
    im = cv.convert("RGBA")
    im.putalpha(rounded(cv.size, 18 * K))
    im.save(out, quality=84, method=6)


def banner(eyebrow, title, sub, motif, dark, small=False):
    """사진이 없는 폴더와 문서용: 왼쪽 글, 오른쪽 선 그림."""
    c = DARK if dark else LIGHT
    H = 132 if small else 200
    if small:
        b = text(eyebrow, 40, 38, 15, c["acc"], "medium", .5, maxw=960) + text(title, 39, 79, 32, c["ink"], "bold", maxw=960)
        b += text(sub, 40, 110, 18.5, c["sub"], "regular", maxw=960)
        b += f'<g transform="translate(1066 20) scale(.62)">{MOTIF[motif](c)}</g>'
    else:
        b = text(eyebrow, 56, 56, 18, c["acc"], "bold", .5, maxw=820) + text(title, 54, 114, 47, c["ink"], "bold", maxw=850)
        b += text(sub, 56, 158, 23, c["sub"], "regular", maxw=850)
        b += f'<g transform="translate(968 26)">{MOTIF[motif](c)}</g>'
    return frame(1280, H, c, b, f"{title}: {sub}")


ICON = dict(
    play='<path d="M4,2 L14,8 L4,14 Z"/>', doc='<path d="M3,1 h7 l4,4 v10 h-11 z M5,8 h6 v1.4 h-6 z M5,11 h6 v1.4 h-6 z" fill-rule="evenodd"/>',
    code='<path d="M5.5,3 L1,8 L5.5,13 M10.5,3 L15,8 L10.5,13" fill="none" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="s"/>',
    book='<path d="M1,3 C4,1.6 6,1.8 7.4,3 V14 C6,12.8 4,12.6 1,14 Z M15,3 C12,1.6 10,1.8 8.6,3 V14 C10,12.8 12,12.6 15,14 Z"/>',
    chart='<path d="M2,9 h3 v6 h-3 z M6.5,5 h3 v10 h-3 z M11,1 h3 v14 h-3 z"/>',
    home='<path d="M8,1 L15,7.4 H13 V15 H9.6 V10.5 H6.4 V15 H3 V7.4 H1 Z"/>')


def button(label, icon, dark, main=False):
    c = DARK if dark else LIGHT
    w = round(width(label, 16, "medium") + 58)
    bg, fg, st = (c["acc"], "#ffffff" if not dark else "#0d1117", c["acc"]) if main else (c["bg1"], c["ink"], c["acc"])
    ic = ICON[icon].replace('class="s"', f'stroke="{fg}"')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="40" viewBox="0 0 {w} 40" role="img" aria-label="{label}">'
            f'<rect x="1" y="1" width="{w-2}" height="38" rx="19" fill="{bg}" stroke="{st}" stroke-opacity=".55" stroke-width="1.5"/>'
            f'<g transform="translate(18 12)" fill="{fg}">{ic}</g>{text(label, 41, 25.8, 16, fg, "medium")}</svg>\n'), w


def stats(cards, dark):
    """숫자 카드 한 줄: [(큰 숫자, 무엇, 조건)]"""
    c = DARK if dark else LIGHT
    n, g = len(cards), 16
    w = (1280 - g * (n - 1)) / n
    b = ""
    for i, (num, what, cond) in enumerate(cards):
        x = i * (w + g)
        b += (f'<rect x="{x+1:.1f}" y="1" width="{w-2:.1f}" height="164" rx="14" fill="{c["bg1"] if dark else c["bg0"]}" stroke="{c["line"]}" stroke-opacity=".35" stroke-width="1.5"/>')
        b += text(num, x + w / 2, 66, 44, c["acc"], "bold", 0, "middle", maxw=w - 30)
        b += text(what, x + w / 2, 104, 19, c["ink"], "bold", 0, "middle", maxw=w - 26)
        b += text(cond, x + w / 2, 135, 15.5, c["mute"], "regular", 0, "middle", maxw=w - 22)
    lab = ", ".join(f"{w} {n} ({k})" for n, w, k in cards)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="166" viewBox="0 0 1280 166" role="img" aria-label="{lab}">{b}</svg>\n'


# ---- 휴대폰용 (폭 640): 글자를 크게, 사진은 아래에 ----
def wrap(s, size, maxw, w="medium"):
    out, cur = [], ""
    for word in s.replace("\n", " ").split(" "):
        t = f"{cur} {word}".strip()
        if cur and width(t, size, w) > maxw:
            out.append(cur)
            cur = word
        else:
            cur = t
    return out + [cur]


def banner_m(eyebrow, title, sub, dark):
    c = DARK if dark else LIGHT
    y, b = 50, ""
    for t in wrap(eyebrow, 19, 570):
        b += text(t, 34, y, 19, c["acc"], "medium", maxw=572)
        y += 28
    y += 20
    for t in wrap(title, 38, 570, "bold"):
        b += text(t, 33, y, 38, c["ink"], "bold", maxw=574)
        y += 50
    y -= 4
    for t in wrap(sub, 23, 570):
        b += text(t, 34, y, 23, c["sub"], "regular", maxw=574)
        y += 34
    return frame(640, int(y + 6), c, b, f"{title}: {sub}")


def stats_m(cards, dark):
    c = DARK if dark else LIGHT
    b, w, h, g = "", 312, 178, 16
    for i, (num, what, cond) in enumerate(cards):
        x, y = (i % 2) * (w + g), (i // 2) * (h + g)
        b += f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" rx="14" fill="{c["bg1"] if dark else c["bg0"]}" stroke="{c["line"]}" stroke-opacity=".35" stroke-width="1.5"/>'
        b += text(num, x + w / 2, y + 62, 46, c["acc"], "bold", 0, "middle", maxw=w - 26)
        b += text(what, x + w / 2, y + 102, 22, c["ink"], "bold", 0, "middle", maxw=w - 22)
        for k, t in enumerate(wrap(cond, 18, w - 26)[:2]):
            b += text(t, x + w / 2, y + 131 + 24 * k, 18, c["mute"], "regular", 0, "middle", maxw=w - 20)
    H = ((len(cards) + 1) // 2) * (h + g) - g
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{H}" viewBox="0 0 640 {H}" role="img">{b}</svg>\n'


def hero_m(out, eyebrow, title, sub, chips, pics, dark=True):
    c, W = DARK if dark else LIGHT, 640
    tl, size = title.split("\n"), 50
    while max(pf(size, "Black").getlength(t) for t in tl) > 570 * K:
        size -= 1
    sl = wrap(sub, 24, 566)
    pics = pics[:2] if len(pics) < 4 else pics[:4]
    n = 1 if len(pics) == 1 else 2
    pw = (W - 60 - 14 * (n - 1)) / n
    ph = pw * (.52 if n == 1 else .62)
    rows = (len(pics) + n - 1) // n
    ty = 78 + size * 1.24 * len(tl) + 10 + 36 * len(sl) + 22
    H = int(ty + rows * (ph + 14) + 18)
    a, b = rgb(c["bg0"]), rgb(c["bg1"])
    small = Image.new("RGB", (18, 32))
    small.putdata([mix(a, b, (x / 17 + y / 31) / 2) for y in range(32) for x in range(18)])
    cv = small.resize((W * K, H * K), Image.BICUBIC)
    d = ImageDraw.Draw(cv)
    es = 19
    while pf(es, "Bold").getlength(eyebrow) > 576 * K:
        es -= .5
    d.text((32 * K, 34 * K), eyebrow, font=pf(es, "Bold"), fill=rgb(c["acc"]))
    y = 78
    for t in tl:
        d.text((31 * K, (y + size * .62) * K), t, font=pf(size, "Black"), fill=rgb(c["ink"]), anchor="lm")
        y += size * 1.24
    y += 10
    for t in sl:
        d.text((32 * K, (y + 18) * K), t, font=pf(24), fill=rgb(c["sub"]), anchor="lm")
        y += 36
    for i, p in enumerate(pics):
        tile(cv, p, 30 + (i % n) * (pw + 14), ty + (i // n) * (ph + 14), pw, ph, c, 12, False)
    im = cv.convert("RGBA")
    im.putalpha(rounded(cv.size, 18 * K))
    im.save(out, quality=80, method=6)
