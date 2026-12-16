"""12/16 해상도 올리기 시험 (사용자 "화질 높이자", 기본 1280x960 → 2048x1536).   webcam_piper/.venv/bin/python test_res.py

px 로 적은 기준값은 모두 가로 1280 화면 기준이고 해상도만큼 키워 쓴다 (geometry.px_scale). 같은 카메라 자리·화각을 두 크기 화면으로 보면
  1) 렌즈 값: 1280 에서 잰 K 를 2048 에서 1.6배로 늘려 쓰고, 가로세로 비가 다르면 쓰지 않는다
  2) 두 화면 어긋남(err_px): 같은 흔들림이면 두 크기에서 같은 값 (1280 화면 px)
  3) 두 손 자리가 두 카메라에 같이 보이는 비율: 두 크기에서 같음
"""
import json
import math
import os
import tempfile

import numpy as np

import intrinsics
import test_pair as T
from geometry import CORNERS_TABLE, StereoHand, TableCalib, hand_space_coverage, px_scale
from test_geometry import hand_model

ok_all, n = True, 0


def check(name, ok, info=""):
    global ok_all, n
    ok_all &= bool(ok)
    n += 1
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def scaled(c, w, h):
    k = w / c.w
    return TableCalib((c.project(CORNERS_TABLE) + 0.5) * k - 0.5, w, h, hfov=math.degrees(2 * math.atan(c.w / 2 / c.f)))


# 1) 렌즈 값
K0 = np.array([[1080.0, 0, 640.3], [0, 1080.0, 481.2], [0, 0, 1]])
tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
json.dump({"usbX": {"w": 1280, "h": 960, "K": K0.tolist(), "dist": [0.13, -0.2, 0, 0, 0], "focus": 300}}, tmp)
tmp.close()
old_file, old_key = intrinsics.FILE, intrinsics.cam_key
intrinsics.FILE, intrinsics.cam_key = tmp.name, (lambda i: "usbX")
try:
    K1, d1 = intrinsics.load(0, 1280, 960)
    K2, d2 = intrinsics.load(0, 2048, 1536)
    K3, _ = intrinsics.load(0, 1920, 1080)
    check("같은 해상도는 그대로", np.allclose(K1, K0) and np.allclose(d1, [0.13, -0.2, 0, 0, 0]))
    check("2048x1536 은 초점·가운데를 1.6배 (휨은 그대로)", np.isclose(K2[0, 0], 1728) and np.isclose(K2[0, 2], (640.3 + .5) * 1.6 - .5)
          and np.allclose(d2, d1), f"초점 {K2[0, 0]:.0f}, 가운데 {K2[0, 2]:.1f}")
    check("가로세로 비가 다르면 (16:9) 쓰지 않음", K3 is None)
    check("초점 위치도 같은 화각이면 씀", intrinsics.focus(0, 2592, 1944) == 300 and intrinsics.focus(0, 1920, 1080) is None)
finally:
    intrinsics.FILE, intrinsics.cam_key = old_file, old_key
    os.unlink(tmp.name)

# 2) 두 화면 어긋남은 1280 화면 px
rng = np.random.default_rng(0)
X = hand_model("flat") + np.array([0.05, 0.10, 0.10])
errs = {}
for w, h in ((1280, 960), (2048, 1536), (2592, 1944)):
    c1, c2 = (scaled(c, w, h) for c in T.CAMS)
    noise = rng.normal(0, 3.0, (2, 21, 2)) if w == 1280 else noise                 # 1280 화면에서 3 px 흔들림, 같은 흔들림을 키움
    s = StereoHand(c1, c2, "pinch", 25.0, "all21")
    r = s(c1.project(X) + noise[0] * px_scale(w), c2.project(X) + noise[1] * px_scale(w))
    errs[w] = s.last_err
check("같은 흔들림이면 해상도가 달라도 어긋남이 같음", max(errs.values()) - min(errs.values()) < 0.05 * errs[1280],
      ", ".join(f"{w}: {e:.2f} px" for w, e in errs.items()))

# 3) 두 카메라에 같이 보이는 비율
cov = {w: hand_space_coverage(*(scaled(c, w, h) for c in T.CAMS)) for w, h in ((1280, 960), (2048, 1536))}
check("두 손 자리가 같이 보이는 비율이 해상도와 상관없음", all(abs(cov[1280][s] - cov[2048][s]) < 0.02 for s in ("left", "right")),
      f"1280 {cov[1280]['left']:.2f}/{cov[1280]['right']:.2f}, 2048 {cov[2048]['left']:.2f}/{cov[2048]['right']:.2f}")

print(f"\n결과: {'모두 통과' if ok_all else '실패 있음'} ({n}개)")
