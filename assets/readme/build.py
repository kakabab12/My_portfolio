"""README 맨 위(배너와 이동 줄)를 한꺼번에 만든다.

    python3 assets/readme/build.py            # 바뀐 배너만 다시 그리고 모든 README 의 맨 위를 새로 씀
    python3 assets/readme/build.py --redraw   # 배너를 모두 다시 그림
    python3 assets/readme/build.py --draw-only # 그림만 그리고 README 는 그대로 둠

글과 사진은 pages.py 에 있다. README 안에서는 readme-header 표시 사이만 바꾸고 나머지 글은 건드리지 않는다.
"""
import hashlib
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from html import escape
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from pages import HOME, PAGES, STATS  # noqa: E402
import style as st  # noqa: E402

ROOT = HERE.parents[1]
START, END = "<!-- readme-header:start (assets/readme/build.py 가 만듦) -->", "<!-- readme-header:end -->"


def rel(src, dst):
    """src README 에서 dst 로 가는 상대 주소"""
    u = os.path.relpath(ROOT / dst, (ROOT / src).parent)
    return "".join(c if ord(c) > 127 else quote(c, safe="/()+,") for c in u)


def draw(job):
    kind, p = job
    ex = "webp" if kind == "hero" else "svg"
    for dark in (True, False):
        t = "dark" if dark else "light"
        f, m = HERE / f"{p['slug']}_{t}.{ex}", HERE / f"{p['slug']}_m_{t}.{ex}"
        if kind == "hero":
            st.hero(f, p["eyebrow"], p["title"], p["sub"], p.get("chips", []), p["pics"], p.get("layout", "one"), dark)
            st.hero_m(m, p["eyebrow"], p["title"], p["sub"], p.get("chips", []), p["pics"], dark)
        elif kind == "stats":
            f.write_text(st.stats(p["cards"], dark))
            m.write_text(st.stats_m(p["cards"], dark))
        else:
            f.write_text(st.banner(p["eyebrow"], p["title"], p["sub"], p["motif"], dark, kind == "small"))
            m.write_text(st.banner_m(p["eyebrow"], p["title"], p["sub"], dark))
        for i, (label, icon, _, *main) in enumerate(p.get("buttons", [])):
            (HERE / f"btn_{p['slug']}_{i}_{t}.svg").write_text(st.button(label, icon, dark, bool(main))[0])
    return p["slug"]


def picture(src, slug, ex, alt):
    u = lambda n: rel(src, f"assets/readme/{slug}_{n}.{ex}")
    return (f'<p align="center"><picture>\n  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{u("m_dark")}">\n'
            f'  <source media="(max-width: 600px)" srcset="{u("m_light")}">\n'
            f'  <source media="(prefers-color-scheme: dark)" srcset="{u("dark")}">\n'
            f'  <img src="{u("light")}" width="100%" alt="{escape(alt, quote=True)}">\n</picture></p>')


def parent(path):
    d = Path(path).parent
    while str(d) != ".":
        d = d.parent
        q = "README.md" if str(d) == "." else f"{d}/README.md"
        if q in PAGES:
            return q
    return None


def nav(path):
    chain, q = [], parent(path)
    while q:
        chain.insert(0, q)
        q = parent(q)
    if not chain:
        return ""
    name = lambda q: escape(HOME if q == "README.md" else PAGES[q].get("name") or PAGES[q]["title"].replace("\n", " "))
    a = " / ".join(f'<a href="{rel(path, q)}">{name(q)}</a>' for q in chain) + f" / <b>{name(path)}</b>"
    sib = [q for q in PAGES if parent(q) == chain[-1]]
    i = sib.index(path)
    b = []
    if i > 0:
        b.append(f'이전: <a href="{rel(path, sib[i-1])}">{name(sib[i-1])}</a>')
    if i + 1 < len(sib):
        b.append(f'다음: <a href="{rel(path, sib[i+1])}">{name(sib[i+1])}</a>')
    return f'<p align="center"><sub>{a}' + (f'<br>\n{" &nbsp;·&nbsp; ".join(b)}' if b else "") + "</sub></p>"


def buttons(path):
    p, out = PAGES[path], []
    for i, (label, _, url, *_m) in enumerate(p.get("buttons", [])):
        u = lambda t: rel(path, f"assets/readme/btn_{p['slug']}_{i}_{t}.svg")
        href = url if url.startswith(("http", "#")) else rel(path, url)
        out.append(f'<a href="{href}"><picture><source media="(prefers-color-scheme: dark)" srcset="{u("dark")}">'
                   f'<img src="{u("light")}" height="38" alt="{escape(label, quote=True)}"></picture></a>')
    return '<p align="center">\n' + "\n".join(out) + "\n</p>" if out else ""


def stats(path):
    s = PAGES[path].get("stats")
    return picture(path, s, "svg", ", ".join(f"{w} {n} ({k})" for n, w, k in STATS[s])) if s else ""


def header(path):
    p = PAGES[path]
    alt = p["title"].replace("\n", " ") + ". " + p["sub"].replace("\n", " ")
    out = [START, "", picture(path, p["slug"], "webp" if p["kind"] == "hero" else "svg", alt), ""]
    for x in (nav(path), buttons(path), stats(path), p.get("note", "")):
        if x:
            out += [x, ""]
    return "\n".join(out + [END])


def apply(path):
    f = ROOT / path
    t = f.read_text()
    h = header(path)
    if START in t:
        n = t[:t.index(START)] + h + t[t.index(END) + len(END):]
    else:  # 처음 한 번: 제목 줄(# ...)을 배너로 바꾼다
        n, k = re.subn(r"\A(?:\s*\n)*# .*\n", lambda m: h + "\n", t, count=1)
        if not k:  # <div align="center"> 안에 제목이 있으면 배너를 그 앞에 두고 배지는 남긴다
            n, k = re.subn(r'\A<div align="center">\n\n# .*\n\n', lambda m: h + '\n\n<div align="center">\n\n', t, count=1)
        assert k, f"제목 줄이 맨 위에 없음: {path}"
    if n != t:
        f.write_text(n)
    return n != t


if __name__ == "__main__":
    code = (HERE / "style.py").read_text() + (HERE / "line_art.py").read_text()
    log = HERE / ".drawn.json"
    old = {} if "--redraw" in sys.argv or not log.exists() else json.loads(log.read_text())
    jobs = [(p["kind"], p) for p in PAGES.values()] + [("stats", dict(slug=s, cards=c)) for s, c in STATS.items()]
    assert len({p["slug"] for _, p in jobs}) == len(jobs), "slug 가 겹침"
    key = {p["slug"]: hashlib.sha1((code + k + repr({x: y for x, y in p.items() if x not in ("name", "note")})).encode()).hexdigest() for k, p in jobs}
    todo = [j for j in jobs if old.get(j[1]["slug"]) != key[j[1]["slug"]]]
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(draw, todo))
    log.write_text(json.dumps(key, indent=0, sort_keys=True))
    if "--draw-only" in sys.argv:
        sys.exit(f"그림 {len(todo)}/{len(jobs)}개 다시 그림")
    print(f"그림 {len(todo)}/{len(jobs)}개 다시 그림, README {sum(apply(p) for p in PAGES)}/{len(PAGES)}개 바뀜")
