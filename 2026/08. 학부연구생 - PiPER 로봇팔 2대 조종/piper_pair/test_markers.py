"""ArUco 보정 종이 시험 (2026-12-03). 카메라 없이: 인쇄용 그림을 가짜 카메라로 찍어 마커 → 종이 모서리 → 카메라 자세가 맞는지.
  .venv/bin/python test_markers.py
"""
import os

import cv2
import numpy as np

import markers
from geometry import CORNERS_TABLE, intrinsics
from paper import PaperFinder, find_paper
from test_geometry import look_at

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1280, 960
CHECKS = []


def check(name, ok, info=""):
    CHECKS.append(bool(ok))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def render(sheet, cam_pos, f=1050.0, tgt=(0.0, 0.0, 0.0), desk=205, cover=None, noise=2.0, seed=0):
    """책상(밝은 회색) 위 종이를 카메라로 찍은 사진. cover = 가릴 마커 번호들 (손 흉내: 검은 원)."""
    R, t = look_at(np.array(cam_pos, float), np.array(tgt, float))
    K = intrinsics(f, W, H)
    hs, ws = sheet.shape
    mm = ws / (markers.A4_W * 1000)
    # 종이 화소 (u, v) → 책상 (x = 위쪽, y = 왼쪽) → 카메라 화면: 호모그래피
    src = np.float32([[0, 0], [ws, 0], [ws, hs], [0, hs]])
    tab = np.array([[(hs / 2 - v) / mm / 1000, -(u - ws / 2) / mm / 1000, 0.0] for u, v in src])
    img_pts = cv2.projectPoints(tab, cv2.Rodrigues(R)[0], t, K, None)[0].reshape(-1, 2).astype(np.float32)
    M = cv2.getPerspectiveTransform(src, img_pts)
    frame = np.full((H, W), desk, np.uint8)
    warp = cv2.warpPerspective(sheet, M, (W, H), flags=cv2.INTER_AREA, borderValue=desk)
    mask = cv2.warpPerspective(np.full_like(sheet, 255), M, (W, H))
    frame[mask > 0] = warp[mask > 0]
    if cover:
        tabc = markers.marker_corners_table()
        for i in cover:
            c = cv2.projectPoints(tabc[i].mean(0, keepdims=True), cv2.Rodrigues(R)[0], t, K, None)[0].reshape(2)
            cv2.circle(frame, tuple(int(v) for v in c), 45, 60, -1)
    rng = np.random.default_rng(seed)
    frame = np.clip(frame + rng.normal(0, noise, frame.shape), 0, 255).astype(np.uint8)
    true_corners = cv2.projectPoints(CORNERS_TABLE, cv2.Rodrigues(R)[0], t, K, None)[0].reshape(-1, 2)
    return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR), true_corners, (R, t, K)


def main():
    png = os.path.join(HERE, "aruco_a4.png")
    if not os.path.exists(png):
        markers.make_sheet(os.path.join(HERE, "aruco_a4.pdf"))
    big = cv2.imread(png, 0)
    sheet = cv2.resize(big, (big.shape[1] // 4, big.shape[0] // 4), interpolation=cv2.INTER_AREA)

    print("[인쇄용 종이]")
    mm = big.shape[1] / (markers.A4_W * 1000)
    fd = markers.detect(big)
    tabc = markers.marker_corners_table()
    err = max(np.abs(np.c_[(big.shape[0] / 2 - c[:, 1]) / mm / 1000, -(c[:, 0] - big.shape[1] / 2) / mm / 1000] - tabc[i][:, :2]).max()
              for i, c in fd.items()) * 1000 if fd else 99
    check("인쇄용 그림에서 마커 4개, 모서리 자리가 설계와 같음", sorted(fd) == list(markers.IDS) and err < 0.1, f"{sorted(fd)}, 최대 {err:.3f} mm")

    print("[가짜 카메라로 찍기]")
    # 연구실 12/1 보정과 비슷한 두 자리 + 높은 자리
    for name, pos in (("왼쪽 앞 (12/1 카메라 1 자리)", (0.51, 0.24, 0.49)), ("오른쪽 앞 (12/1 카메라 2 자리)", (0.65, -0.35, 0.60)),
                      ("가운데 높이 80 cm", (0.60, 0.0, 0.80))):
        frame, true_c, (R, t, K) = render(sheet, pos)
        r = find_paper(frame)
        e = np.inf if r is None else float(np.max(np.linalg.norm(r[0] - true_c, axis=1)))
        pos_err = np.inf if r is None else float(np.linalg.norm(r[1].cam_pos - np.array(pos)) * 100)
        check(f"{name}: 종이 모서리 1 px 안, 카메라 자리", e < 1.0, f"모서리 {e:.2f} px, 카메라 자리 {pos_err:.1f} cm, 초점 {r[1].f if r else 0:.0f} (참 1050)")
    frame, true_c, _ = render(sheet, (0.55, 0.1, 0.6), cover=[11])
    r = find_paper(frame)
    e = np.inf if r is None else float(np.max(np.linalg.norm(r[0] - true_c, axis=1)))
    check("마커 하나를 손이 가려도 (나머지 셋으로)", e < 1.5, f"{e:.2f} px")
    frame, true_c, _ = render(sheet, (0.55, 0.1, 0.6), cover=[11, 12])
    check("마커 둘을 가리면 마커로는 안 냄 (흰 종이 찾기로 넘어감)", markers.paper_corners(markers.detect(frame))[0] is None)
    pf = PaperFinder(need=6, every=1)
    out = None
    for k in range(6):
        frame, true_c, _ = render(sheet, (0.51, 0.24, 0.49), seed=k)
        out = pf.feed(frame)
    check("PaperFinder 가 마커 종이를 6장면 만에 내줌", out is not None and np.max(np.linalg.norm(out - true_c, axis=1)) < 1.0)
    print(f"\n{sum(CHECKS)}/{len(CHECKS)} 통과")
    return all(CHECKS)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
