"""밝기 자동 · 마커 빼기 시험 (2026-12-03, 사용자 "너무 밝아", "자동으로 잘 탐지되게"). 카메라 없이:
  1) AutoBright: 가짜 카메라 (Brightness 를 더한 만큼 화면이 밝아지고 255 에서 잘림) 에서 하얀 종이가 날아가지 않을 때까지 낮추는지,
     원래 어두운 장면은 그대로 두는지, -40 아래로는 안 가는지
  2) best_markers / find_paper: 종이 한 모서리가 들떠 한 마커의 두 모서리가 10~18 px 어긋나도 그 마커만 빼고 종이를 찾는지
     (렌즈 값이 있으면 마커 2개로도), 다른 마커 자리는 그대로인지
  .venv/bin/python test_bright.py
"""
import time

import cv2
import numpy as np

import intrinsics
import markers
from paper import find_paper
from test_markers import render

CHECKS = []


def check(name, ok, info=""):
    CHECKS.append(bool(ok))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


class FakeCap:
    """Brightness 만큼 더하고 255 에서 잘리는 카메라."""

    def __init__(self, base):
        self.base, self.b = base.astype(np.float32), 0.0

    def set(self, prop, v):
        if prop == cv2.CAP_PROP_BRIGHTNESS:
            self.b = float(v)

    def frame(self):
        return np.clip(self.base + 1.0 * (self.b + 7) * 1.0, 0, 255).astype(np.uint8)


def run_auto(base, secs=8.0):
    cap = FakeCap(base)
    ab = intrinsics.AutoBright(cap, "fake", secs=1.0)
    t0 = time.monotonic()
    while not ab.done and time.monotonic() - t0 < secs:
        ab(cap.frame())
        time.sleep(0.02)
    return ab, cap


def main():
    print("[밝기 자동]")
    rng = np.random.default_rng(0)
    scene = rng.normal(120, 30, (240, 320, 3))
    scene[60:140, 100:220] = 262                                  # 하얀 종이: 기본 밝기에서 255 로 날아감 (실제 -7 → -30 에서 안 날아감)
    ab, cap = run_auto(scene)
    f = cap.frame()
    paper = f[60:140, 100:220]
    check("날아간 종이 → 밝기를 낮춰 종이가 250 아래", ab.done and paper.max() < 250 and ab.val < -7, f"밝기 {ab.val}, 종이 {paper.max()}")
    dark = np.clip(scene * 0.6, 0, 200)
    ab2, _ = run_auto(dark)
    check("원래 안 날아간 장면은 그대로 (-7)", ab2.done and ab2.val == -7, f"밝기 {ab2.val}")
    lamp = scene.copy()
    lamp[:, :60] = 400                                            # 창문·전등처럼 아무리 낮춰도 하얀 곳
    ab3, _ = run_auto(lamp)
    check("아무리 낮춰도 하얀 곳이 있으면 -40 에서 멈춤", ab3.done and ab3.val == intrinsics.AutoBright.FLOOR, f"밝기 {ab3.val}")

    print("[들뜬 모서리 마커 빼기]")
    big = cv2.imread("aruco_a4.png", 0)
    sheet = cv2.resize(big, (big.shape[1] // 4, big.shape[0] // 4), interpolation=cv2.INTER_AREA)
    pos = np.array([0.52, 0.28, 0.53])                            # 12/3 카메라 0 이 실제로 있던 자리
    frame, _, (R, t, K) = render(sheet, pos)
    dist = np.zeros(5)
    fd = markers.detect(frame)
    check("마커 4개 찾음", sorted(fd) == list(markers.IDS), str(sorted(fd)))
    bad = {k: v.copy() for k, v in fd.items()}
    bad[10][0] += (9.0, -6.0)                                     # 실제 12/3 카메라 0: 마커 10 의 바깥 두 모서리가 9.5 · 18.2 px
    bad[10][3] += (-12.0, -14.0)
    pc, err = markers.paper_corners(bad)
    sub, e2 = markers.best_markers(bad, 3, 2.0)
    check("전부로는 어긋남이 커서 예전엔 종이를 버림", err > 6.0, f"{err:.1f} px")
    check("마커 10 만 빼고 나머지 셋", sorted(sub) == [11, 12, 13] and e2 < 1.0, f"{sorted(sub)}, {e2:.2f} px")
    three = {k: bad[k] for k in (10, 11, 12)}                     # 실제 카메라 2: 마커 13 은 반사로 못 찾고 10 은 들뜸
    sub3, e3 = markers.best_markers(three, 2, 3.0, K, dist)
    check("셋 중 하나가 틀리면 렌즈 값으로 둘만", sorted(sub3) == [11, 12] and e3 < 1.0, f"{sorted(sub3)}, {e3:.2f} px")

    def fake_detect(img, _d=bad):
        return {k: v.copy() for k, v in _d.items()}
    real = markers.detect
    try:
        markers.detect = fake_detect
        r = find_paper(frame, None, (K, dist))
        check("find_paper: 들뜬 마커가 있어도 종이 찾음 (렌즈 값 있음)", r is not None and r[1].markers_used == [11, 12, 13],
              "" if r is None else f"{r[1].markers_used}, 카메라 자리 오차 {np.linalg.norm(r[1].cam_pos - pos) * 100:.1f} cm")
        if r is not None:
            check("카메라 자리 1 cm 안", np.linalg.norm(r[1].cam_pos - pos) < 0.01)
        markers.detect = lambda img: {k: v.copy() for k, v in three.items()}
        r = find_paper(frame, None, (K, dist))
        check("find_paper: 마커 둘만 맞아도 (렌즈 값 있음)", r is not None and r[1].markers_used == [11, 12],
              "" if r is None else f"{r[1].markers_used}, 카메라 자리 오차 {np.linalg.norm(r[1].cam_pos - pos) * 100:.1f} cm")
        r = find_paper(frame, None, None)
        check("렌즈 값이 없으면 마커 둘로는 안 냄 (흰 종이 찾기로)", r is None or getattr(r[1], "markers_used", None) is None)
    finally:
        markers.detect = real
    print(f"\n{sum(CHECKS)}/{len(CHECKS)} 통과")
    return all(CHECKS)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
