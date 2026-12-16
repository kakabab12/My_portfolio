"""카메라 렌즈 보정 (2026-12-03): 마커 종이를 여러 각도로 보여 주면 초점거리와 렌즈 휨을 잰다.

왜: 종이 한 장(책상 위, 한 장면)으로는 초점거리를 잘 못 잡고 렌즈 휨은 아예 모른다. 12/1 연구실에서 같은 모델(ABKO APC930)
두 대가 1087 / 1382 px 로 나왔고, 두 카메라에 손이 같이 보여도 종이에서 멀어질수록 두 광선이 어긋나 손을 버렸다.
이 프로그램은 인쇄한 렌즈 종이(lens_a4, 체스판+마커 = ChArUco, 모서리 40개)를 카메라 앞에서 기울여 가며 서로 다른 자세 20장을 모아
cv2.calibrateCamera 로 푼다. 카메라는 고정한 채 종이만 손에 들고 움직인다 (12/3 본인: "카메라 고정으로"). 두 카메라가 같이 모은다.
책상 마커 종이(aruco_a4)로 카메라를 들고 재는 옛 방식은 --desk (반사·흔들림에 약해 오차 3 px 였음).
가짜 카메라 시험(test_lens_sheet.py): 초점 1059 (참 1060), k1 -0.216 (참 -0.220), 화면 99% 에서 광선 방향 1 px 안.
한 번 재 두면 카메라를 옮겨도 그대로 쓴다 (렌즈가 바뀌지 않으니까). 해상도가 다르면 다시 재야 한다.

카메라 번호(/dev/videoN)는 다시 꽂으면 바뀌므로 (12/3: 0, 2 → 1, 2) 꽂힌 USB 자리(/dev/v4l/by-path)로 저장한다.

  .venv/bin/python intrinsics.py --cams 1 2          # 두 카메라 같이. 렌즈 종이를 들고 기울이며 이리저리, 자세마다 0.5초 멈춤, 다 되면 저장
  .venv/bin/python intrinsics.py --show              # 저장된 값 보기
키: SPACE 지금 장면 넣기, C 지금까지로 계산, R 처음부터, Q 끝
"""
import argparse
import glob
import json
import os
import time

import cv2
import numpy as np

import markers

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "intrinsics.json")
NEED = 20                       # 모을 장면 수
FLAGS = cv2.CALIB_ZERO_TANGENT_DIST | cv2.CALIB_FIX_K3 | cv2.CALIB_FIX_ASPECT_RATIO   # k1, k2 만 (장면 20장에 알맞은 만큼)


def cam_key(index):
    """카메라 번호 → 꽂힌 USB 자리 이름 (못 찾으면 'video{번호}')."""
    dev = f"/dev/video{index}"
    for p in sorted(glob.glob("/dev/v4l/by-path/*")):
        try:
            if os.path.realpath(p) == os.path.realpath(dev):
                n = os.path.basename(p)
                return n.rsplit("-video-index", 1)[0]
        except OSError:
            pass
    return f"video{index}"


def _load_all():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _same_view(d, w, h):
    """저장한 해상도와 가로세로 비가 같으면 배율 (같은 화각), 아니면 None.
    12/16 ABKO APC930: 1280x960·2048x1536·2592x1944 화면을 640x480 으로 줄여 맞춰 보니 배율 1.000, 어긋남 1 px 안 → 같은 화각."""
    if not d:
        return None
    if d.get("w") == w and d.get("h") == h:
        return 1.0
    if abs(d["w"] * h - d["h"] * w) <= max(w, h) * 0.002:
        return float(w) / d["w"]
    return None


def load(index, w, h):
    """저장된 렌즈 값 (K 3×3, dist) 또는 (None, None). 해상도가 달라도 가로세로 비가 같으면 K 를 배율만큼 늘려 쓴다 (휨 dist 는 그대로)."""
    d = _load_all().get(cam_key(index))
    s = _same_view(d, w, h)
    if s is None:
        return None, None
    K = np.array(d["K"], np.float64)
    if s != 1.0:
        K[0, 0] *= s; K[1, 1] *= s
        K[0, 2] = (K[0, 2] + 0.5) * s - 0.5
        K[1, 2] = (K[1, 2] + 0.5) * s - 0.5
    return K, np.array(d["dist"], np.float64)


def focus(index, w, h):
    """렌즈 보정 때 쓴 초점 위치 (자동 초점 끔) 또는 None. 같은 초점이어야 렌즈 값이 맞다 (초점 위치는 해상도와 상관없음)."""
    d = _load_all().get(cam_key(index))
    if _same_view(d, w, h) is None:
        return None
    return d.get("focus")


class AutoBright:
    """12/3 사용자 "너무 밝아": 흰 종이가 하얗게 날아가면(250 넘음) 마커 검은 테두리가 번져 모서리가 몇 px 틀리고 반사 있는 마커는 못 찾는다.
    이 ABKO 는 노출 시간을 바꿔도 거의 그대로였고, Brightness(밝기 더하기)를 낮추면 종이가 안 날아갔다
    (카메라 2: -7 → -30 에서 종이 하얀 화소 57% → 0%, 화면 평균 125 → 103). 켠 뒤 처음 몇 초 동안 화면에서 거의 하얀 화소가
    0.3% 넘으면 밝기를 6씩 낮춘다 (-40 까지: 손 찾기에 너무 어둡지 않게). 카메라에 남은 예전 값 대신 기본값(-7)에서 시작한다.
    읽는 쓰레드에서 사진마다 부른다 (cap.set 은 읽는 쓰레드에서)."""
    START, FLOOR, STEP, SAT = -7, -40, 6, 0.003

    def __init__(self, cap, name="", secs=4.0):
        self.cap, self.name, self.secs = cap, name, secs
        self.val, self.t_end, self.t_next, self.done = self.START, None, 0.0, False

    def __call__(self, frame):
        if self.done or frame is None:
            return
        now = time.monotonic()
        if self.t_end is None:
            self.cap.set(cv2.CAP_PROP_BRIGHTNESS, self.val)
            self.t_end, self.t_next = now + self.secs, now + 0.5
            return
        if now < self.t_next:
            return
        self.t_next = now + 0.4                                     # 바꾼 값이 사진에 나올 때까지 (초당 30장 → 12장)
        g = cv2.cvtColor(frame[::4, ::4], cv2.COLOR_BGR2GRAY)
        sat = float((g >= 250).mean())
        if sat > self.SAT and self.val > self.FLOOR:
            self.val = max(self.FLOOR, self.val - self.STEP)
            self.cap.set(cv2.CAP_PROP_BRIGHTNESS, self.val)
            self.t_end = max(self.t_end, now + 1.0)
        elif now > self.t_end:
            self.done = True
            print(f"[카메라 {self.name}] 밝기 {self.val} (하얗게 날아간 화소 {sat * 100:.1f}%, 화면 평균 {g.mean():.0f})")


def save(index, w, h, K, dist, rms, n, extra=None):
    allc = _load_all()
    allc[cam_key(index)] = {"w": w, "h": h, "K": np.asarray(K).tolist(), "dist": np.asarray(dist).ravel().tolist(),
                            "rms_px": float(rms), "views": int(n), "index_when_saved": int(index),
                            "saved": time.strftime("%Y-%m-%d %H:%M:%S"), **(extra or {})}
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(allc, f, indent=1, ensure_ascii=False)


def _solve(obj, img, w, h, f0):
    K0 = np.array([[f0, 0, w / 2], [0, f0, h / 2], [0, 0, 1]], np.float64)
    rms, K, dist, rv, tv = cv2.calibrateCamera([o.astype(np.float32) for o in obj], [i.astype(np.float32).reshape(-1, 1, 2) for i in img],
                                               (w, h), K0, None, flags=FLAGS | cv2.CALIB_USE_INTRINSIC_GUESS)
    errs = []
    for o, i, r, t in zip(obj, img, rv, tv):
        p, _ = cv2.projectPoints(o.astype(np.float64), r, t, K, dist)
        errs.append(np.linalg.norm(p.reshape(-1, 2) - i.reshape(-1, 2), axis=1))
    return float(rms), K, dist.ravel(), errs


def calibrate(views, w, h, f0=None, group=4, min_keep=2):
    """views: [(책상 점 (n,3), 화면 점 (n,2))] → (rms px, K, dist, 장면마다 rms). 종이 평면이라 z = 0.
    12/3 테이프 반사: 반사가 마커 모서리를 덮으면 그 마커만 몇 px 틀린다. 한 번 푼 뒤 마커(점 4개 묶음) 가운데
    가장 크게 어긋난 점이 2 px 와 (가운데값 × 4) 보다 크면 빼고 다시 푼다 (두 번까지)."""
    f0 = f0 or 0.9 * w
    obj = [v[0].astype(np.float64) for v in views]
    img = [v[1].astype(np.float64) for v in views]
    rms, K, dist, errs = _solve(obj, img, w, h, f0)
    for _ in range(2):
        allm = np.concatenate([e.reshape(-1, group).max(1) for e in errs])
        lim = max(2.0 * w / 1280.0, 4.0 * float(np.median(allm)))     # 12/16: 2 px 는 1280 화면 기준
        keep_obj, keep_img, dropped = [], [], 0
        for o, i, e in zip(obj, img, errs):
            m = e.reshape(-1, group).max(1) <= lim
            dropped += int((~m).sum())
            if m.sum() >= min_keep:
                keep_obj.append(o.reshape(-1, group, 3)[m].reshape(-1, 3))
                keep_img.append(i.reshape(-1, group, 2)[m].reshape(-1, 2))
        if not dropped or len(keep_obj) < 8:
            break
        obj, img = keep_obj, keep_img
        rms, K, dist, errs = _solve(obj, img, w, h, float(K[0, 0]))
        print(f"[렌즈] 반사 등으로 크게 어긋난 {'마커' if group == 4 else '모서리'} {dropped}개를 빼고 다시 품 (장면 {len(obj)})")
    per = np.array([float(np.sqrt(np.mean(e ** 2))) for e in errs])
    bad = per > max(1.0, 2.5 * float(np.median(per)))                  # 흔들리거나 번진 장면 (12/3 손에 들고 찍기)
    if bad.any() and (~bad).sum() >= 10:
        obj = [o for o, b_ in zip(obj, bad) if not b_]
        img = [i for i, b_ in zip(img, bad) if not b_]
        rms, K, dist, errs = _solve(obj, img, w, h, float(K[0, 0]))
        print(f"[렌즈] 크게 틀린 장면 {int(bad.sum())}장을 빼고 다시 품 (남은 장면 {len(obj)})")
        per = np.array([float(np.sqrt(np.mean(e ** 2))) for e in errs])
    return rms, K, dist, per.tolist()


class Collector:
    """서로 다른 자세의 장면만 모은다: 종이 기울기가 앞 장면들과 8° 넘게 다르거나 화면에서 120 px 넘게 옮겨 갔을 때.
    화면을 3×3 칸으로 나눠 마커 점이 들어온 칸도 센다 (가장자리 칸까지 있어야 렌즈 휨이 잘 잡힘)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.prev = None                    # 앞 장면의 마커 (멈췄는지 보려고)
        self.still = 0
        self.views, self.poses = [], []
        self.cells = np.zeros((3, 3), int)
        self.px = w / 1280.0                # 12/16: 멈춤 0.8 px·옮김 120 px 는 가로 1280 화면 기준 → 해상도만큼 키움
        self.K0 = np.array([[0.9 * w, 0, w / 2], [0, 0.9 * w, h / 2], [0, 0, 1]], np.float64)

    def offer(self, pts, force=False):
        """pts: (종이 점 (n,3), 화면 점 (n,2), 점 번호 (n,)) 또는 None."""
        if pts is None or len(pts[2]) < 8:
            self.prev, self.still = None, 0
            return False
        T, U, ids = pts
        # 12/3: 손에 들고 움직이는 중에 찍힌 장면은 번지고 비틀려 (오차 3 px) → 앞 장면과 모서리가 (가운데값) 0.8 px 안으로 3장 이어질 때만.
        # 가장 큰 값으로 보면 멈춰 있어도 모서리 40개 중 하나는 흔들림(0.2 px)으로 넘어가서 거의 못 받는다 (가짜 시험 60 자세 중 5장).
        cur = {int(i): u for i, u in zip(ids, U)}
        common = [i for i in cur if self.prev is not None and i in self.prev]
        same = len(common) >= 0.8 * len(cur) and float(np.median([np.linalg.norm(cur[i] - self.prev[i]) for i in common])) < 0.8 * self.px if common else False
        self.prev = {i: u.copy() for i, u in cur.items()}
        self.still = self.still + 1 if same else 0
        if self.still < 3 and not force:
            return False
        ok, rv, tv = cv2.solvePnP(T, U, self.K0, None, flags=cv2.SOLVEPNP_IPPE)
        if not ok:
            return False
        n = cv2.Rodrigues(rv)[0][:, 2]
        c = U.mean(0)
        if not force:
            for n2, c2 in self.poses:
                ang = np.degrees(np.arccos(np.clip(abs(float(n @ n2)), -1, 1)))
                if ang < 8 and np.linalg.norm(c - c2) < 120 * self.px:
                    return False
        self.views.append((T, U))
        self.poses.append((n, c))
        for u, v in U:
            self.cells[min(2, int(3 * v / self.h)), min(2, int(3 * u / self.w))] += 1
        return True

    def ready(self):
        return len(self.views) >= NEED


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cams", type=int, nargs="+", default=None, help="카메라 번호 (기본: 영상 나오는 것 모두)")
    ap.add_argument("--width", type=int, default=2048)       # 12/16: teleop_pair 와 같은 해상도로 (예전 1280x960)
    ap.add_argument("--height", type=int, default=1536)
    ap.add_argument("--show", action="store_true", help="저장된 렌즈 값만 보기")
    ap.add_argument("--desk", action="store_true", help="렌즈 종이 대신 책상 마커 종이로 (카메라를 들고 움직임)")
    ap.add_argument("--dump", default=None, help="이 폴더에 카메라 화면을 2초마다 저장 (안 될 때 원인 보기)")
    a = ap.parse_args()
    if a.show:
        for k, v in _load_all().items():
            K = np.array(v["K"])
            print(f"{k}: {v['w']}x{v['h']} 초점 {K[0, 0]:.0f} px (가로 시야 {np.degrees(2 * np.arctan(v['w'] / 2 / K[0, 0])):.0f}°), "
                  f"가운데 ({K[0, 2]:.0f}, {K[1, 2]:.0f}), 휨 k1 {v['dist'][0]:+.3f} k2 {v['dist'][1]:+.3f}, 오차 {v['rms_px']:.2f} px, 장면 {v['views']} ({v['saved']})")
        return
    from cam_check import Cam, capture_nodes, free_cams

    def find(img):
        """화면 → (종이 점, 화면 점, 점 번호) 또는 None. 기본은 렌즈 종이 (ChArUco 40점)."""
        if not a.desk:
            return markers.detect_lens(img)
        fd = markers.detect(img)
        if len(fd) < 2:
            return None
        T, U = markers.point_pairs(fd)
        return T, U, np.repeat(sorted(fd), 4) * 4 + np.tile(np.arange(4), len(fd))
    grp, keep = (4, 2) if a.desk else (1, 6)
    idx = a.cams or capture_nodes()
    if any(not os.path.exists(f"/dev/video{i}") for i in idx):      # 다시 꽂아 번호가 바뀜
        print(f"[카메라] {idx} 중 없는 번호가 있어 영상 나오는 카메라 {capture_nodes()} 를 씁니다")
        idx = capture_nodes()
    free_cams(idx)                                                   # 조종 프로그램이 카메라를 쓰고 있으면 끄고 가져옴
    cams = [Cam(i, a.width, a.height) for i in idx]
    bad = [c.idx for c in cams if not c.run]
    if bad:
        raise SystemExit(f"카메라 {bad} 를 못 엶 (USB 를 확인하세요)")
    cols = {i: Collector(a.width, a.height) for i in idx}
    done = {i: None for i in idx}
    print("카메라:", ", ".join(f"{i} ({cam_key(i)})" for i in idx))
    print(("카메라는 그대로 두고, 인쇄한 렌즈 종이(lens_a4, 체스판)를 손에 들고" if not a.desk else "책상 마커 종이를 카메라를 들고")
          + f" 40~80 cm 에서 기울여 가며 화면 여기저기(가장자리 포함)로 옮기세요. 카메라마다 {NEED}장 모이면 저장합니다.")
    print("자세를 바꿀 때마다 0.5초쯤 가만히 멈춰 주세요 (움직이는 중에 찍힌 장면은 번져서 받지 않음).")
    win = "lens calibration (Q quit)"
    last_add = {i: 0.0 for i in idx}
    last_ok = {i: time.monotonic() for i in idx}       # 마지막으로 종이를 찾은 때 (오래 못 찾으면 이유를 알려 줌)
    last_say, last_dump = 0.0, 0.0
    if a.dump:
        os.makedirs(a.dump, exist_ok=True)
    while True:
        now0 = time.monotonic()
        if a.dump and now0 - last_dump > 2.0:
            last_dump = now0
            for c in cams:
                with c.lock:
                    if c.frame is not None:
                        cv2.imwrite(os.path.join(a.dump, f"cam{c.idx}.jpg"), c.frame)
        if now0 - last_say > 5.0:
            last_say = now0
            for c in cams:
                if done[c.idx] is None and now0 - last_ok[c.idx] > 5.0:
                    with c.lock:
                        f0 = None if c.frame is None else c.frame.copy()
                    if f0 is None:
                        print(f"[카메라 {c.idx}] 화면이 안 들어옴 (USB 를 확인하세요)")
                    else:
                        g0 = cv2.cvtColor(f0, cv2.COLOR_BGR2GRAY)
                        mk = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(markers.LENS_DICT)).detectMarkers(g0)[1]
                        sharp = cv2.Laplacian(g0, cv2.CV_64F).var()
                        print(f"[카메라 {c.idx}] 5초 넘게 종이를 못 찾음: 밝기 {g0.mean():.0f}, 선명도 {sharp:.0f}, "
                              f"보이는 마커 {0 if mk is None else len(mk)}개 (종이가 화면에 있으면 마커가 10개 넘게 보여야 함)")
        tiles = []
        for c in cams:
            with c.lock:
                f = None if c.frame is None else c.frame.copy()
            if f is None:
                tiles.append(np.zeros((480, 640, 3), np.uint8))
                continue
            fd = find(f)
            if fd is not None:
                last_ok[c.idx] = time.monotonic()
            col = cols[c.idx]
            now = time.monotonic()
            if done[c.idx] is None and col.offer(fd) and now - last_add[c.idx] > 0.0:
                last_add[c.idx] = now
                print(f"[카메라 {c.idx}] {len(col.views)}/{NEED}장")
            if done[c.idx] is None and col.ready():
                rms, K, dist, per = calibrate(col.views, a.width, a.height, group=grp, min_keep=keep)
                done[c.idx] = (rms, K, dist)
                save(c.idx, a.width, a.height, K, dist, rms, len(col.views), {"focus": c.cap.get(cv2.CAP_PROP_FOCUS)})
                hf = np.degrees(2 * np.arctan(a.width / 2 / K[0, 0]))
                print(f"[카메라 {c.idx}] 저장: 초점 {K[0, 0]:.0f} px (가로 시야 {hf:.0f}°), 가운데 ({K[0, 2]:.0f}, {K[1, 2]:.0f}), "
                      f"휨 k1 {dist[0]:+.3f} k2 {dist[1]:+.3f}, 오차 {rms:.2f} px (1 px 넘으면 다시: R)")
            if fd is not None:
                for u in fd[1]:
                    cv2.circle(f, tuple(int(v) for v in u), 6, (0, 255, 0) if col.still >= 3 else (0, 200, 255), -1)
            g = col.cells
            for r in range(3):
                for k in range(3):
                    x0, y0 = int(k * f.shape[1] / 3), int(r * f.shape[0] / 3)
                    cv2.rectangle(f, (x0, y0), (int((k + 1) * f.shape[1] / 3), int((r + 1) * f.shape[0] / 3)),
                                  (0, 200, 0) if g[r, k] >= 8 else (0, 0, 200), 1)
            txt = (f"cam {c.idx}: {len(col.views)}/{NEED} views" if done[c.idx] is None else
                   f"cam {c.idx}: saved f={done[c.idx][1][0, 0]:.0f}px rms={done[c.idx][0]:.2f}")
            cv2.putText(f, txt, (12, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
            cv2.putText(f, "new angle, then HOLD STILL 0.5 s; aim at red cells", (12, f.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            tiles.append(cv2.resize(f, (640, int(640 * f.shape[0] / f.shape[1]))))
        cv2.imshow(win, np.hstack(tiles))
        k = cv2.waitKey(30) & 0xFF
        if k in (ord("q"), 27):
            break
        if k == ord("r"):
            cols = {i: Collector(a.width, a.height) for i in idx}
            done = {i: None for i in idx}
        if k == ord(" "):
            for c in cams:
                with c.lock:
                    f = None if c.frame is None else c.frame.copy()
                if f is not None and done[c.idx] is None:
                    cols[c.idx].offer(find(f), force=True)
        if k == ord("c"):
            for i in idx:
                if done[i] is None and len(cols[i].views) >= 8:
                    rms, K, dist, _ = calibrate(cols[i].views, a.width, a.height, group=grp, min_keep=keep)
                    done[i] = (rms, K, dist)
                    save(i, a.width, a.height, K, dist, rms, len(cols[i].views),
                         {"focus": next(c.cap.get(cv2.CAP_PROP_FOCUS) for c in cams if c.idx == i)})
                    print(f"[카메라 {i}] {len(cols[i].views)}장으로 저장: 초점 {K[0, 0]:.0f} px, 휨 k1 {dist[0]:+.3f}, 오차 {rms:.2f} px")
        if all(v is not None for v in done.values()):
            cv2.waitKey(1500)
            break
    for c in cams:
        c.close()
    cv2.destroyAllWindows()
    if any(v is not None for v in done.values()):
        print("다음: cam_check.py 로 책상 위 종이를 다시 잡고 S 로 저장하세요 (렌즈 값이 들어간 보정으로 바뀝니다).")


if __name__ == "__main__":
    main()
