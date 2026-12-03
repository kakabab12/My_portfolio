"""ArUco 마커 A4 보정 종이 (2026-12-03, 사용자: "a4용지에 모서리마다 qr코드 같은 거로 자동 탐지되게").

흰 종이 윤곽을 찾는 paper.py 는 책상이 흰색이거나 손·물건이 종이 가장자리를 가리면 못 찾고, 모서리 네 점만 써서 1~2 px 틀린다.
이 종이는 네 모서리에 ArUco 마커(4X4, 번호 10~13)를 찍어 두었다. 마커 하나에 모서리 4개라 한 화면에서 점 16개를
0.1 px 단위로 찾고, 마커 하나만 가려져도 나머지 셋(점 12개)으로 된다. 어느 마커가 어느 모서리인지 번호로 알기 때문에
paper.py 처럼 모서리 순서를 여덟 가지로 짐작할 필요도 없다.

책상 좌표는 geometry.py 와 같다: 원점 = 종이 한가운데 +, x = 앞 (사람에게서 멀어지는 쪽, 카메라 쪽), y = 사람의 왼쪽, z = 위.
종이는 가로로 놓고 "사람 쪽" 글자가 사람 앞에 오게 둔다.

  python markers.py --make             # 인쇄용 aruco_a4.pdf, aruco_a4.png 만들기 (실제 크기 100% 로 인쇄)
  python markers.py --check 사진.jpg    # 사진에서 마커를 찾아 그려 보기
"""
import argparse
import os

import cv2
import numpy as np

from geometry import A4_D, A4_W, CORNERS_TABLE

HERE = os.path.dirname(os.path.abspath(__file__))

DICT = cv2.aruco.DICT_4X4_50
IDS = (10, 11, 12, 13)          # CORNERS_TABLE 순서: 사람 쪽-왼쪽, 사람 쪽-오른쪽, 먼 쪽-오른쪽, 먼 쪽-왼쪽
SIZE = 0.060                    # 마커 한 변 (m). 검은 테두리 포함, 칸 6개 × 10 mm
MARGIN = 0.010                  # 종이 끝에서 마커까지 (m). 프린터가 못 찍는 가장자리(보통 3~5 mm)보다 넓게
CELLS = 6                       # 4X4 무늬 + 테두리 한 칸씩


def marker_centers():
    """마커 가운데의 책상 좌표 {번호: (x, y)} (m)."""
    cx = A4_D / 2 - MARGIN - SIZE / 2          # 앞뒤
    cy = A4_W / 2 - MARGIN - SIZE / 2          # 좌우
    sign = [(-1, +1), (-1, -1), (+1, -1), (+1, +1)]   # CORNERS_TABLE 과 같은 순서
    return {i: (sx * cx, sy * cy) for i, (sx, sy) in zip(IDS, sign)}


def marker_corners_table():
    """마커마다 네 모서리의 책상 좌표 {번호: (4,3)} — OpenCV 가 돌려주는 순서(인쇄된 마커의 왼쪽 위, 오른쪽 위, 오른쪽 아래, 왼쪽 아래).
    마커는 종이 위쪽(먼 쪽, +x)이 마커 위쪽이 되게 찍는다. 종이를 위에서 볼 때 오른쪽은 사람의 오른쪽(−y)."""
    h = SIZE / 2
    out = {}
    for i, (x, y) in marker_centers().items():
        # (종이 위쪽 = +x, 종이 오른쪽 = −y)
        out[i] = np.array([[x + h, y + h, 0.0],     # 왼쪽 위
                           [x + h, y - h, 0.0],     # 오른쪽 위
                           [x - h, y - h, 0.0],     # 오른쪽 아래
                           [x - h, y + h, 0.0]])    # 왼쪽 아래
    return out


_DET = None
CLAHE = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
GAMMA = (np.linspace(0, 1, 256) ** 2.2 * 255).astype(np.uint8)        # 밝은 쪽을 눌러 반사로 하얗게 뜬 데를 살림


def _detector():
    global _DET
    if _DET is None:
        p = cv2.aruco.DetectorParameters()
        p.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX       # 모서리를 0.1 px 단위로 다듬음
        p.cornerRefinementWinSize = 5
        # 12/3 테이프 빛 반사: 문턱 창을 더 여러 크기로, 칸 몇 개가 틀려도 번호를 알아보게 (4X4_50 은 번호끼리 많이 달라 0.8 도 안전)
        p.adaptiveThreshWinSizeMin, p.adaptiveThreshWinSizeMax, p.adaptiveThreshWinSizeStep = 3, 63, 6
        p.errorCorrectionRate = 0.8
        p.perspectiveRemoveIgnoredMarginPerCell = 0.2                   # 칸 가장자리(반사·번짐)는 덜 봄
        _DET = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(DICT), p)
    return _DET


def _variants(gray):
    """원래 사진 → CLAHE (작은 구역마다 대비, 11/18 흰 책상에서도 씀) → 감마로 밝은 데 누른 뒤 CLAHE (테이프 반사, 12/3)."""
    yield gray
    yield CLAHE.apply(gray)
    yield CLAHE.apply(cv2.LUT(gray, GAMMA))


def detect(img):
    """사진 → 찾은 보정 마커 {번호: 화면 모서리 (4,2) px}. 이 종이의 번호(10~13)만 돌려준다.
    원래 사진에서 다 못 찾으면 대비를 바꾼 사진으로 더 찾는다 (먼저 찾은 것을 그대로 둠)."""
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    out = {}
    for g in _variants(gray):
        corners, ids, _ = _detector().detectMarkers(g)
        if ids is not None:
            for c, i in zip(corners, ids.ravel()):
                i = int(i)
                if i in IDS and i not in out:                            # 모서리는 찾은 사진에서 이미 다듬음 (대비만 바꿔 자리는 같음)
                    out[i] = c.reshape(4, 2).astype(np.float64)
        if len(out) == len(IDS):
            break
    return out


def point_pairs(found):
    """찾은 마커 → (책상 점 (n,3), 화면 점 (n,2)). 마커 하나에 점 4개."""
    tab = marker_corners_table()
    T = [tab[i] for i in sorted(found)]
    U = [found[i] for i in sorted(found)]
    if not T:
        return np.zeros((0, 3)), np.zeros((0, 2))
    return np.vstack(T), np.vstack(U)


def _ideal(U, K, dist):
    """렌즈가 휜 화면 점 → 휨을 편 화면 점 (같은 K). 렌즈 값이 없으면 그대로."""
    if K is None or len(U) == 0:
        return U
    return cv2.undistortPoints(U.reshape(-1, 1, 2), K, dist, P=K).reshape(-1, 2)


def _redistort(P, K, dist):
    """휨을 편 화면 점 → 실제(휜) 화면 점."""
    if K is None:
        return P
    x = cv2.undistortPoints(P.reshape(-1, 1, 2), K, None).reshape(-1, 2)          # 정규 좌표
    X = np.c_[x, np.ones(len(x))]
    return cv2.projectPoints(X, np.zeros(3), np.zeros(3), K, dist)[0].reshape(-1, 2)


def paper_corners(found, min_markers=3, K=None, dist=None):
    """찾은 마커로 종이 평면의 호모그래피를 풀어, A4 네 모서리(CORNERS_TABLE 순서)가 화면 어디에 오는지 (4,2) 와
    마커 점들이 호모그래피에서 어긋난 거리 (px, 가장 큰 값). 마커가 min_markers 개보다 적으면 (None, inf).
    이 네 점을 paper.py 가 찾던 종이 모서리 대신 TableCalib 에 그대로 넣는다 (같은 평면, 점 12~16개로 푼 것이라 더 정확).
    렌즈 값(K, dist)을 주면 휨을 편 점으로 풀어서 어긋남이 렌즈 휨이 아니라 종이·검출 탓만 남는다."""
    if len(found) < min_markers:
        return None, float("inf")
    T, U = point_pairs(found)
    Ui = _ideal(U, K, dist)
    H, _ = cv2.findHomography(T[:, :2], Ui, 0)
    if H is None:
        return None, float("inf")
    proj = cv2.perspectiveTransform(T[:, None, :2], H).reshape(-1, 2)
    err = float(np.max(np.linalg.norm(proj - Ui, axis=1)))
    pc = cv2.perspectiveTransform(CORNERS_TABLE[:, None, :2].astype(np.float64), H).reshape(-1, 2)
    return _redistort(pc, K, dist), err


def best_markers(found, min_markers=3, tol=2.0, K=None, dist=None):
    """12/3 종이 한 모서리가 들떠서(책상 끝) 그 마커만 10~18 px 어긋나면 종이 전체를 버리던 문제:
    전부로 맞춰 보고 tol 을 넘으면 마커를 하나씩 빼 보며 가장 잘 맞는 묶음을 고른다 (min_markers 개까지).
    → (고른 마커 dict, 어긋남 px). 어떤 묶음도 tol 안에 안 들면 가장 나은 것과 그 어긋남을 낸다."""
    import itertools
    ids = sorted(found)
    best = (found, paper_corners(found, min_markers, K, dist)[1])
    if best[1] <= tol:
        return best
    for n in range(len(ids) - 1, min_markers - 1, -1):
        for sub in itertools.combinations(ids, n):
            d = {i: found[i] for i in sub}
            e = paper_corners(d, min_markers, K, dist)[1]
            if e < best[1]:
                best = (d, e)
        if best[1] <= tol:
            break
    return best


# ── 인쇄용 종이 ──

def _font(size_px, bold=False):
    from PIL import ImageFont
    names = ["/usr/share/fonts/truetype/nanum/NanumSquareB.ttf" if bold else "/usr/share/fonts/truetype/nanum/NanumSquareR.ttf",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size_px)
    return ImageFont.load_default()


def make_sheet(path_pdf, dpi=600):
    """A4 가로 인쇄용 종이 (PDF, PNG). 칸 경계를 mm → 화소로 바로 바꿔 그려서 마커 크기가 반올림으로 밀리지 않게 한다."""
    from PIL import Image, ImageDraw
    mm = dpi / 25.4
    W, H = int(round(A4_W * 1000 * mm)), int(round(A4_D * 1000 * mm))
    img = Image.new("L", (W, H), 255)
    dr = ImageDraw.Draw(img)

    def px(page_x_mm, page_y_mm):
        """종이 가운데 기준 mm (오른쪽 +, 위쪽 +) → 화소."""
        return page_x_mm * mm + W / 2, H / 2 - page_y_mm * mm

    d = cv2.aruco.getPredefinedDictionary(DICT)
    cell = SIZE * 1000 / CELLS
    for i, (x, y) in marker_centers().items():
        bits = cv2.aruco.generateImageMarker(d, i, CELLS)              # 6×6, 한 칸 = 한 화소
        left, top = -y * 1000 - SIZE * 500, x * 1000 + SIZE * 500     # 종이 mm (책상 y → 종이 왼쪽, 책상 x → 종이 위쪽)
        for r in range(CELLS):
            for c in range(CELLS):
                if bits[r, c] == 0:
                    x0, y0 = px(left + c * cell, top - r * cell)
                    x1, y1 = px(left + (c + 1) * cell, top - (r + 1) * cell)
                    dr.rectangle([round(x0), round(y0), round(x1) - 1, round(y1) - 1], fill=0)
        # 마커 번호 (작게, 마커 안쪽 옆)
        tx, ty = px(-y * 1000 + (SIZE * 500 + 2) * (1 if y < 0 else -1), x * 1000)
        f = _font(int(3.0 * mm))
        dr.text((tx, ty), str(i), fill=120, font=f, anchor="lm" if y < 0 else "rm")

    # 가운데 + (원점)
    lw = max(1, int(round(0.6 * mm)))
    for a, b in (((-12, 0), (12, 0)), ((0, -12), (0, 12))):
        dr.line([px(*a), px(*b)], fill=0, width=lw)
    cx, cy = px(0, 0)
    r = 4 * mm
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], outline=0, width=lw)

    # 10 cm 자 (인쇄 배율 확인)
    y_bar = -66
    dr.line([px(-50, y_bar), px(50, y_bar)], fill=0, width=lw)
    for k in range(0, 11):
        h_t = 3 if k % 5 else 5
        dr.line([px(-50 + 10 * k, y_bar), px(-50 + 10 * k, y_bar + h_t)], fill=0, width=lw)
    f_s = _font(int(3.2 * mm))
    dr.text(px(0, y_bar - 2.5), "이 선이 정확히 10 cm 인지 자로 확인 (인쇄: 실제 크기 / 100%)", fill=0, font=f_s, anchor="mt")

    # 방향 글자
    f_b = _font(int(5.0 * mm), bold=True)
    dr.text(px(0, -A4_D * 500 + 12), "▼ 사람 쪽 (이 글자가 내 앞에 오게)", fill=0, font=f_b, anchor="ms")
    dr.text(px(0, A4_D * 500 - 12), "▲ 카메라 쪽", fill=0, font=f_b, anchor="mt")
    f_t = _font(int(3.0 * mm))
    dr.text(px(0, 22), "PiPER 웹캠 보정 종이 · ArUco 4X4 10~13 · 마커를 손으로 가리지 않기", fill=90, font=f_t, anchor="mb")
    dr.text(px(0, -22), "+ = 로봇팔 기준점 · 손은 종이 밖에서 움직여도 됨", fill=90, font=f_t, anchor="mt")

    png = os.path.splitext(path_pdf)[0] + ".png"
    img.save(png, dpi=(dpi, dpi))
    img.convert("RGB").save(path_pdf, "PDF", resolution=dpi)
    return path_pdf, png


def draw(img, found):
    """찾은 마커를 화면에 그림 (확인용)."""
    for i, c in found.items():
        p = c.astype(int)
        cv2.polylines(img, [p.reshape(-1, 1, 2)], True, (0, 255, 0), 2)
        cv2.circle(img, tuple(p[0]), 5, (0, 0, 255), -1)              # 마커의 왼쪽 위 모서리
        cv2.putText(img, str(i), tuple(p.mean(0).astype(int)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    return img



# ── 렌즈 보정 종이 (12/3 사용자: "그냥 카메라 고정으로 하면 안될까") ──
# 카메라는 그대로 두고 이 종이를 손에 들고 움직인다. 체스판 + 마커(ChArUco): 체스판 모서리라 0.1 px 단위로 정확하고,
# 일부가 가려지거나 화면 밖으로 나가도 보이는 모서리만 쓴다. 마커는 5X5 사전이라 책상 종이(4X4, 10~13)와 섞이지 않는다.
# 렌즈 값(초점·휨)은 종이 크기와 상관없어서 인쇄 배율이 조금 달라도 된다.
LENS_DICT = cv2.aruco.DICT_5X5_100
LENS_SQ, LENS_MK = 700, 520                     # 600 dpi 화소: 칸 29.6 mm, 마커 22.0 mm
LENS_GRID = (9, 6)                              # 칸 9 × 6 → 안쪽 모서리 8 × 5 = 40개
_LENS = None


def lens_board():
    global _LENS
    if _LENS is None:
        b = cv2.aruco.CharucoBoard(LENS_GRID, LENS_SQ * 25.4 / 600 / 1000, LENS_MK * 25.4 / 600 / 1000,
                                   cv2.aruco.getPredefinedDictionary(LENS_DICT))
        p = cv2.aruco.DetectorParameters()
        p.adaptiveThreshWinSizeMin, p.adaptiveThreshWinSizeMax, p.adaptiveThreshWinSizeStep = 3, 63, 6
        det = cv2.aruco.CharucoDetector(b, cv2.aruco.CharucoParameters(), p)
        _LENS = (b, det)
    return _LENS


def detect_lens(img, min_corners=8):
    """렌즈 보정 종이 → (종이 점 (n,3) m, 화면 점 (n,2) px, 모서리 번호 (n,)) 또는 None. 반사가 있으면 CLAHE 로 한 번 더."""
    b, det = lens_board()
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    best = None
    for g in (gray, CLAHE.apply(gray)):
        cc, ci, _, _ = det.detectBoard(g)
        if ci is not None and len(ci) >= min_corners and (best is None or len(ci) > len(best[2])):
            ids = ci.ravel().astype(int)
            best = (b.getChessboardCorners()[ids].astype(np.float64), cc.reshape(-1, 2).astype(np.float64), ids)
        if best is not None and len(best[2]) == (LENS_GRID[0] - 1) * (LENS_GRID[1] - 1):
            break
    return best


def make_lens_sheet(path_pdf, dpi=600):
    """A4 가로 렌즈 보정 종이 (PDF, PNG)."""
    from PIL import Image, ImageDraw
    b, _ = lens_board()
    mm = dpi / 25.4
    W, H = int(round(A4_W * 1000 * mm)), int(round(A4_D * 1000 * mm))
    bw, bh = LENS_GRID[0] * LENS_SQ, LENS_GRID[1] * LENS_SQ
    board = b.generateImage((bw, bh), marginSize=0, borderBits=1)
    img = Image.new("L", (W, H), 255)
    x0, y0 = (W - bw) // 2, (H - bh) // 2 + int(2 * mm)
    img.paste(Image.fromarray(board), (x0, y0))
    dr = ImageDraw.Draw(img)
    f = _font(int(3.2 * mm))
    dr.text((W / 2, y0 - int(1.5 * mm)), "렌즈 보정용 · 카메라는 그대로 두고 이 종이를 들고 기울이며, 자세마다 0.5초 멈추기 · 평평하게 (판지에 붙이면 좋음)",
            fill=0, font=f, anchor="ms")
    png = os.path.splitext(path_pdf)[0] + ".png"
    img.save(png, dpi=(dpi, dpi))
    img.convert("RGB").save(path_pdf, "PDF", resolution=dpi)
    return path_pdf, png


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--make", action="store_true", help="인쇄용 aruco_a4.pdf / .png 만들기")
    ap.add_argument("--make-lens", action="store_true", help="렌즈 보정용 lens_a4.pdf / .png 만들기")
    ap.add_argument("--out", default=os.path.join(HERE, "aruco_a4.pdf"))
    ap.add_argument("--check", default=None, metavar="사진", help="사진에서 마커 찾아 보기")
    a = ap.parse_args()
    if a.make:
        print("만듦:", *make_sheet(a.out))
    if a.make_lens:
        print("만듦:", *make_lens_sheet(os.path.join(HERE, "lens_a4.pdf")))
    if a.check:
        im = cv2.imread(a.check)
        fd = detect(im)
        pc, err = paper_corners(fd)
        print("찾은 마커:", sorted(fd), "호모그래피 어긋남 %.2f px" % err if pc is not None else "")
        out = os.path.splitext(a.check)[0] + "_aruco.jpg"
        cv2.imwrite(out, draw(im, fd))
        print("그림:", out)
