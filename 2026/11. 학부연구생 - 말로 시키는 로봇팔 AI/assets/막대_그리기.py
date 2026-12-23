"""결과 막대 그림 (밝은 화면, 어두운 화면). 숫자는 outputs/stack 의 본 평가 결과 파일에서 센 것이다."""
from math import sqrt
from pathlib import Path

ROWS = [("작업 스택 (이 연구)", 50, 50, 1), ("지시문만 바꾸기 + 다시 시도", 39, 50, 0), ("지시문만 바꾸기", 23, 50, 0)]
INK = {"light": ("#ffffff", "#1f2328", "#59636e", "#e4e7eb", "#2a6ec0", "#a9b4c0"),
       "dark": ("#0d1117", "#e6edf3", "#9198a1", "#262c36", "#4f94e8", "#57616d")}


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, r = (p + z * z / 2 / n) / d, z * sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return max(0, c - r), min(1, c + r)


def draw(mode):
    bg, ink, sub, grid, main, other = INK[mode]
    x0, w = 270, 520
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 262" font-family="-apple-system,\'Segoe UI\',\'Noto Sans KR\',\'Apple SD Gothic Neo\',\'Malgun Gothic\',sans-serif">',
         f'<rect width="900" height="262" rx="8" fill="{bg}"/>',
         f'<text x="24" y="34" font-size="18" font-weight="700" fill="{ink}">일 두 개를 모두 끝낸 장면의 비율</text>',
         f'<text x="24" y="56" font-size="13" fill="{sub}">시뮬레이션 기본 설정, 처음 보는 장면 50개. 가는 선은 95% 신뢰구간</text>']
    for v in (0, 25, 50, 75, 100):
        x = x0 + w * v / 100
        s += [f'<line x1="{x}" y1="74" x2="{x}" y2="226" stroke="{grid}"/>', f'<text x="{x}" y="246" font-size="12" text-anchor="middle" fill="{sub}">{v}%</text>']
    for i, (name, k, n, us) in enumerate(ROWS):
        y, (lo, hi) = 86 + i * 48, wilson(k, n)
        a, b, m = x0 + w * lo, x0 + w * hi, y + 14
        s += [f'<text x="{x0 - 14}" y="{y + 19}" font-size="14.5" text-anchor="end" font-weight="{700 if us else 400}" fill="{ink}">{name}</text>',
              f'<path d="M{x0} {y}h{w * k / n - 4}q4 0 4 4v20q0 4 -4 4h-{w * k / n - 4}z" fill="{main if us else other}"/>',
              f'<path d="M{a:.1f} {m}H{b:.1f}M{a:.1f} {m - 5}v10M{b:.1f} {m - 5}v10" stroke="{ink}" stroke-width="1.5" fill="none"/>',
              f'<text x="{max(b, x0 + w * k / n) + 10:.0f}" y="{y + 19}" font-size="15" font-weight="700" fill="{ink}">{k} / {n}</text>']
    return "\n".join(s + ["</svg>"])


for m in INK:
    Path(__file__).with_name(f"결과_{m}.svg").write_text(draw(m), encoding="utf-8")
print([tuple(round(v * 100) for v in wilson(k, n)) for _, k, n, _ in ROWS])
