"""렌즈 종이(lens_a4, ChArUco) 시험 (2026-12-03, 카메라 고정 + 종이를 손에 들고). 카메라 없이:
  1) 렌즈가 휜 가짜 카메라 앞에 종이를 여러 자세로 들었을 때 화면을 실제로 그려서 detect_lens 가 모서리를 찾는지, 얼마나 정확한지
  2) Collector(멈춤 확인 + 자세 다양성) → calibrate(모서리 하나씩 빼기) 가 초점·휨을 되찾는지
  3) 화면 전체에서 휨 펴기 차이 (k1·k2·초점은 서로 바꿔 먹을 수 있어서 숫자보다 펴진 결과가 중요)
  .venv/bin/python test_lens_sheet.py
"""
import cv2
import numpy as np

import intrinsics
import markers
from test_lens import TRUE, W, H, true_cam

RNG = np.random.default_rng(11)
CHECKS = []


def check(name, ok, info=""):
    CHECKS.append(bool(ok))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def sheet_and_map():
    """종이 그림(1/4 크기)과 종이 좌표(m) → 그림 화소 호모그래피 (평평한 그림에서 직접 찾아 방향 약속에 안 묶임)."""
    big = cv2.imread("lens_a4.png", 0)
    T, U, ids = markers.detect_lens(big)
    Hs, _ = cv2.findHomography(T[:, :2], U / 4.0)
    sheet = cv2.resize(big, (big.shape[1] // 4, big.shape[0] // 4), interpolation=cv2.INTER_AREA)
    return sheet, Hs


def render(sheet, Hs, K, dist, R, t, blur=0.0):
    uu, vv = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    und = cv2.undistortPoints(np.stack([uu, vv], -1).reshape(-1, 1, 2), K, dist).reshape(H, W, 2)
    Hn = np.linalg.inv(np.c_[R[:, :2], t])                        # 정규 좌표 → 종이 평면 (m)
    q = np.concatenate([und, np.ones((H, W, 1), np.float32)], -1) @ (Hs @ Hn).T
    behind = q[..., 2] <= 0
    mapx = (q[..., 0] / q[..., 2]).astype(np.float32)
    mapy = (q[..., 1] / q[..., 2]).astype(np.float32)
    mapx[behind] = -1
    img = cv2.remap(sheet, mapx, mapy, cv2.INTER_LINEAR, borderValue=110)
    if blur:
        img = cv2.GaussianBlur(img, (0, 0), blur)
    img = np.clip(img.astype(np.float32) * RNG.uniform(0.6, 1.0) + RNG.normal(0, 2.5, img.shape), 0, 255).astype(np.uint8)
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)


def poses(n):
    """손에 든 종이: 40~80 cm, ±40° 기울기, 화면 여기저기. 앞면이 카메라를 보는 것만."""
    b, _ = markers.lens_board()
    obj = b.getChessboardCorners().astype(np.float64)
    ctr = obj.mean(0)
    out = []
    while len(out) < n:
        R = cv2.Rodrigues(RNG.normal(0, 0.4, 3))[0]
        z = RNG.uniform(0.4, 0.8)
        t = np.array([RNG.uniform(-0.45, 0.45) * z, RNG.uniform(-0.33, 0.33) * z, z]) - R @ ctr
        if R[2, 2] < 0.35:                                        # 종이 앞면 (종이 z 가 카메라에서 멀어지는 쪽)
            continue
        out.append((R, t))
    return out


def main():
    K, dist = true_cam()
    sheet, Hs = sheet_and_map()
    print("[휜 화면에서 렌즈 종이 찾기]")
    col = intrinsics.Collector(W, H)
    found, errs, tries = 0, [], 0
    for R, t in poses(60):
        tries += 1
        img = render(sheet, Hs, K, dist, R, t, blur=RNG.uniform(0, 0.8))
        r = markers.detect_lens(img)
        if r is None:
            continue
        found += 1
        T, U, ids = r
        truth = cv2.projectPoints(T, cv2.Rodrigues(R)[0], t, K, dist)[0].reshape(-1, 2)
        errs.append(np.linalg.norm(U - truth, axis=1))
        for _ in range(4):                                       # 0.5초 멈춤 (같은 자리 + 0.2 px 흔들림)
            col.offer((T, U + RNG.normal(0, 0.2, U.shape), ids))
        if col.ready():
            break
    e = np.concatenate(errs)
    check("종이가 화면에 들어온 자세 대부분에서 찾음", found >= 0.7 * tries, f"{found}/{tries}")
    check("찾은 모서리 오차 가운데 0.3 px, 99% 1 px 아래", np.median(e) < 0.3 and np.percentile(e, 99) < 1.0,
          f"가운데 {np.median(e):.2f}, 99% {np.percentile(e, 99):.2f}, 최대 {e.max():.2f} px")
    check(f"멈춘 장면 {intrinsics.NEED}장 모임", col.ready(), f"{len(col.views)}장, 칸마다 점 {col.cells.ravel().tolist()}")

    print("[움직이는 중 (멈추지 않음)은 안 받음]")
    c2 = intrinsics.Collector(W, H)
    T, U, ids = r
    took = sum(c2.offer((T, U + k * 3.0, ids)) for k in range(10))   # 장면마다 3 px 씩 움직임
    check("계속 움직이는 종이는 0장", took == 0, f"{took}장")

    print("[렌즈 재기]")
    rms, Ke, de, per = intrinsics.calibrate(col.views, W, H, group=1, min_keep=6)
    check("초점 1% 안, k1 0.03 안", abs(Ke[0, 0] / TRUE["f"] - 1) < 0.01 and abs(de[0] - TRUE["k1"]) < 0.03,
          f"초점 {Ke[0, 0]:.0f} (참 {TRUE['f']:.0f}), 가운데 ({Ke[0, 2]:.0f}, {Ke[1, 2]:.0f}) (참 ({K[0, 2]:.0f}, {K[1, 2]:.0f})), "
          f"k1 {de[0]:+.3f} (참 {TRUE['k1']:+.3f}), k2 {de[1]:+.3f} (참 {TRUE['k2']:+.3f}), 오차 {rms:.2f} px")
    gu, gv = np.meshgrid(np.linspace(0, W - 1, 33), np.linspace(0, H - 1, 25))
    g = np.stack([gu, gv], -1).reshape(-1, 1, 2)
    def rays(K_, d_):
        x = cv2.undistortPoints(g, K_, d_).reshape(-1, 2)
        r = np.c_[x, np.ones(len(x))]
        return r / np.linalg.norm(r, axis=1, keepdims=True)
    ra, rb = rays(K, dist), rays(Ke, de)
    u_, _, vt = np.linalg.svd(rb.T @ ra)                         # 카메라 돌림 차이는 책상 종이 보정이 흡수하므로 맞춘 뒤 비교
    Rk = u_ @ np.diag([1, 1, np.linalg.det(u_ @ vt)]) @ vt
    ang = np.arccos(np.clip(np.sum((rb @ Rk) * ra, 1), -1, 1)) * TRUE["f"]   # 각도 차이를 화소로
    # 종이가 거의 안 간 맨 구석(빨간 칸)은 더 틀린다 → 화면에서 빨간 칸을 채우라고 안내
    check("화면 전체 광선 방향 차이 99% 1 px, 최대 2 px 아래", np.percentile(ang, 99) < 1.0 and ang.max() < 2.0,
          f"가운데값 {np.median(ang):.2f}, 99% {np.percentile(ang, 99):.2f}, 최대 {ang.max():.2f} px")
    print(f"\n{sum(CHECKS)}/{len(CHECKS)} 통과")
    return all(CHECKS)


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
