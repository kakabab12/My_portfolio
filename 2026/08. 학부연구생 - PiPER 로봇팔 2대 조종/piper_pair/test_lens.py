"""렌즈 보정 시험 (2026-12-03). 카메라 없이: 렌즈가 휜 가짜 카메라 두 대로
  1) intrinsics.calibrate 가 마커 종이 20장면에서 초점·휨을 되찾는지
  2) 렌즈가 휜 화면을 실제로 그려도 마커를 찾는지
  3) 손 삼각측량: 예전(종이 네 모서리로 초점 짐작, 휨 없음) vs 새(렌즈 보정 + 마커 점) — A4 안과 밖에서 오차, 버리는 비율
  .venv/bin/python test_lens.py
"""
import cv2
import numpy as np

import intrinsics
import markers
from geometry import CORNERS_TABLE, HAND_SPACE, StereoHand, TableCalib, intrinsics as kmat
from test_geometry import look_at

W, H = 1280, 960
RNG = np.random.default_rng(3)
CHECKS = []
TRUE = {"f": 1060.0, "k1": -0.22, "k2": 0.06}       # ABKO 값은 모름 — 흔한 광각 웹캠 정도로 가정 (측정 아님)


def check(name, ok, info=""):
    CHECKS.append(bool(ok))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def true_cam():
    K = kmat(TRUE["f"], W, H)
    K[0, 2] += 9
    K[1, 2] -= 6                                     # 가운데도 조금 어긋남
    return K, np.array([TRUE["k1"], TRUE["k2"], 0, 0, 0.0])


def proj(K, dist, R, t, P, noise=0.0):
    u = cv2.projectPoints(np.asarray(P, float).reshape(-1, 3), cv2.Rodrigues(R)[0], t, K, dist)[0].reshape(-1, 2)
    return u + RNG.normal(0, noise, u.shape) if noise else u


def sheet_views(K, dist, n=20):
    """손에 든 종이를 카메라 앞에서 기울이며 화면 여기저기로 (점 0.25 px 흔들림)."""
    tab = np.vstack([markers.marker_corners_table()[i] for i in markers.IDS])
    views = []
    while len(views) < n:
        R = cv2.Rodrigues(RNG.normal(0, 0.45, 3))[0]
        t = np.array([RNG.uniform(-0.25, 0.25), RNG.uniform(-0.18, 0.18), RNG.uniform(0.45, 0.8)])
        Xc = (R @ tab.T).T + t
        if (Xc[:, 2] < 0.2).any() or (R @ np.array([0, 0, 1.0]))[2] > -0.2:     # 종이 앞면이 카메라를 봐야 함
            continue
        u = proj(K, dist, R, t, tab, 0.25)
        if (u < 5).any() or (u[:, 0] > W - 5).any() or (u[:, 1] > H - 5).any():
            continue
        views.append((tab, u))
    return views


def render_distorted(K, dist, R, t):
    """책상 위 종이를 렌즈 휨이 있는 카메라로 찍은 사진 (화소마다 휨을 펴서 종이 그림에서 가져옴)."""
    big = cv2.imread("aruco_a4.png", 0)
    sheet = cv2.resize(big, (big.shape[1] // 4, big.shape[0] // 4), interpolation=cv2.INTER_AREA)
    hs, ws = sheet.shape
    mm = ws / (markers.A4_W * 1000)
    uu, vv = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    und = cv2.undistortPoints(np.stack([uu, vv], -1).reshape(-1, 1, 2), K, dist).reshape(H, W, 2)   # 정규 좌표
    Rt = np.c_[R[:, :2], t]                                                          # 책상 평면(z=0) → 카메라
    Hn = np.linalg.inv(Rt)                                                           # 정규 좌표 → 책상 평면
    q = np.concatenate([und, np.ones((H, W, 1), np.float32)], -1) @ Hn.T
    x, y = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
    mapx = (-y * 1000 * mm + ws / 2).astype(np.float32)
    mapy = (hs / 2 - x * 1000 * mm).astype(np.float32)
    img = cv2.remap(sheet, mapx, mapy, cv2.INTER_LINEAR, borderValue=200)
    return cv2.cvtColor(np.clip(img + RNG.normal(0, 2, img.shape), 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)


def main():
    K, dist = true_cam()
    print("[렌즈 재기]")
    rms, Ke, de, per = intrinsics.calibrate(sheet_views(K, dist), W, H)
    check("마커 종이 20장면 → 초점 1% 안, k1 0.03 안", abs(Ke[0, 0] / TRUE["f"] - 1) < 0.01 and abs(de[0] - TRUE["k1"]) < 0.03,
          f"초점 {Ke[0, 0]:.0f} (참 {TRUE['f']:.0f}), k1 {de[0]:+.3f} (참 {TRUE['k1']:+.3f}), k2 {de[1]:+.3f}, 오차 {rms:.2f} px")

    print("[휜 화면에서 마커 찾기]")
    cams_pos = ((0.51, 0.24, 0.49), (0.65, -0.35, 0.60))            # 12/1 연구실 두 자리
    cals_old, cals_new, poses = [], [], []
    for pos in cams_pos:
        R, t = look_at(np.array(pos), np.array([0.0, 0.0, 0.0]))
        poses.append((R, t))
        frame = render_distorted(K, dist, R, t)
        fd = markers.detect(frame)
        pc, err = markers.paper_corners(fd)
        true_c = proj(K, dist, R, t, CORNERS_TABLE)
        check(f"카메라 {pos}: 휜 화면에서 마커 4개", sorted(fd) == list(markers.IDS), f"{sorted(fd)}, 평면 어긋남 {err:.1f} px")
        # 예전: 종이 네 모서리만으로 (휨 없음, 초점 짐작). 흰 종이 찾기가 잘 됐다고 치고 참 모서리 + 0.7 px 흔들림
        cals_old.append(TableCalib(true_c + RNG.normal(0, 0.7, true_c.shape), W, H))
        T, U = markers.point_pairs(fd)
        cals_new.append(TableCalib(pc, W, H, K=Ke, dist=de, obj_pts=T, obj_img=U))
        print(f"        예전 보정 초점 {cals_old[-1].f:.0f}, 카메라 자리 오차 {np.linalg.norm(cals_old[-1].cam_pos - pos) * 100:.1f} cm / "
              f"새 보정 초점 {cals_new[-1].f:.0f}, 자리 오차 {np.linalg.norm(cals_new[-1].cam_pos - pos) * 100:.1f} cm")

    print("[손 삼각측량: A4 안 vs 밖]")
    old, new = StereoHand(*cals_old), StereoHand(*cals_new)
    rows = []
    for _ in range(3000):
        x = RNG.uniform(-0.25, 0.30)
        y = RNG.uniform(-0.45, 0.45)
        z = RNG.uniform(0.0, 0.25)
        X = np.array([x, y, z]) + RNG.normal(0, 0.03, (21, 3))       # 손 크기 흩어진 21점
        u1, u2 = (proj(K, dist, R, t, X, 3.0) for R, t in poses)      # MediaPipe 흔들림 3 px
        if any((u < 0).any() or (u[:, 0] > W).any() or (u[:, 1] > H).any() for u in (u1, u2)):
            continue
        inside = abs(x) < CORNERS_TABLE[2, 0] and abs(y) < CORNERS_TABLE[0, 1]
        row = [inside]
        for st in (old, new):
            r = st(u1, u2)
            Xs, _ = (None, None) if r is None else (r["tab21"], 0)
            row.append(np.nan if r is None else float(np.median(np.linalg.norm(r["tab21"] - X, axis=1))) * 1000)
        rows.append(row)
    rows = np.array(rows, float)
    for name, m in (("A4 안", rows[:, 0] == 1), ("A4 밖", rows[:, 0] == 0)):
        o, n = rows[m, 1], rows[m, 2]
        print(f"   {name} ({m.sum()}곳): 예전 버림 {np.isnan(o).mean() * 100:.0f}%, 오차 가운데 {np.nanmedian(o):.1f} mm · 90% {np.nanpercentile(o, 90):.1f}"
              f"  |  새 버림 {np.isnan(n).mean() * 100:.0f}%, 오차 가운데 {np.nanmedian(n):.1f} mm · 90% {np.nanpercentile(n, 90):.1f}")
    out = rows[:, 0] == 0
    check("A4 밖: 새 보정이 버리는 손이 2% 아래", np.isnan(rows[out, 2]).mean() < 0.02, f"{np.isnan(rows[out, 2]).mean() * 100:.1f}%")
    check("A4 밖: 새 보정 오차 가운데 1 cm 아래", np.nanmedian(rows[out, 2]) < 10, f"{np.nanmedian(rows[out, 2]):.1f} mm")
    print(f"\n{sum(CHECKS)}/{len(CHECKS)} 통과")
    return all(CHECKS)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
