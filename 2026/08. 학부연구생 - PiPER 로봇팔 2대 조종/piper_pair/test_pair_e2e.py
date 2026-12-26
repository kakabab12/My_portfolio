"""팔 2대 조종 프로그램 전체 시험 (2026-12-01): 카메라 대신 그린 손 영상 + 키 입력 흉내.   webcam_piper/.venv/bin/python test_pair_e2e.py

MuJoCo 로 살색 손 두 개를 그려 두 카메라 영상으로 만들고 (MediaPipe 가 실제로 찾음), teleop_pair.main 을 그대로 돌린다.
손이 각자 다른 길로 움직일 때 왼팔은 왼손, 오른팔은 오른손만 따라가는지, 오른손이 사라지면 오른팔만 멈추는지, 기록·B·끝내기가 되는지 본다.
그린 손이라 손가락 오므리기(그리퍼)는 여기서 시험하지 않는다 (MediaPipe 가 쥔 모양의 그린 손은 못 찾음 → fake_pair.py 에서 시험).

12/27  E2E_NOWIN=1          창을 띄우지 않고
       E2E_STALL=8:0.8,17:0.8   시험 시간 8초와 17초에 창 그리기가 0.8초씩 멈춤 (팔은 계속 따라가야 함)
       E2E_STALL=8:3        2초 넘게 멈춤 (두 팔이 멈추고, 멈춘 동안 누른 SPACE 로 다시 움직이지 않아야 함)
"""
import glob
import json
import math
import os
import pickle
import shutil
import sys
import tempfile
import time

os.environ.setdefault("MUJOCO_GL", "egl")
import cv2
import mujoco
import numpy as np

import teleop_pair as tp
import test_pair as T
from geometry import CORNERS_TABLE, TableCalib
from hand_pair import SIDES, SIGN
from test_geometry import hand_model, rot_axis, rotz

LINK = [(0, 1, .016), (1, 2, .014), (2, 3, .011), (3, 4, .0095), (0, 5, .016), (5, 6, .0105), (6, 7, .0095), (7, 8, .0085), (0, 9, .017),
        (9, 10, .011), (10, 11, .0095), (11, 12, .0085), (0, 13, .017), (13, 14, .0105), (14, 15, .009), (15, 16, .0085), (0, 17, .016),
        (17, 18, .0095), (18, 19, .0085), (19, 20, .0075), (5, 9, .014), (9, 13, .014), (13, 17, .013), (1, 5, .013)]
FPS = int(os.environ.get("E2E_FPS", "20"))
# 12/16: 화면 크기 (teleop_pair 기본이 2048x1536 으로 바뀜). E2E_RES=1280x960 이면 예전 크기로
RES = tuple(int(v) for v in os.environ.get("E2E_RES", "2048x1536").split("x"))
T_SPACE, T_REC, T_GONE, T_BACK, T_KEY2, T_STOP, T_B, T_END = 3.0, 4.0, 11.0, 13.5, 15.0, 19.0, 20.0, 25.0
STALL = [tuple(float(v) for v in x.split(":")) for x in os.environ.get("E2E_STALL", "").split(",") if x]
LONG = [x for x in STALL if x[1] > tp.UI_STOP_S]                # 이만큼 멈추면 두 팔이 서야 함
LEAD = 4.0                                                     # 프로그램·팔이 켜질 때까지 영상은 첫 장


def hand(side, pos, yaw=0.0):
    p = hand_model("flat").copy()
    p -= p[[0, 9]].mean(0)
    for ch in ((5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20)):      # 손가락을 조금 굽힘
        for j, a in enumerate((.08, .1, .05)):
            R, b = rot_axis([0, 1., 0], a), p[ch[j]].copy()
            for k in ch[j + 1:]:
                p[k] = b + R @ (p[k] - b)
    if side == "left":
        p = p * np.array([1, -1, 1])
    return (rotz(yaw) @ p.T).T + np.asarray(pos, float)


def path(t, side):
    """시험 시간 t(초) 의 손 가운데 자리. 왼손은 앞뒤·좌우로 크게, 오른손은 위아래로."""
    m = max(0.0, t - T_SPACE - 0.8)
    ramp = min(1.0, m / 1.0)
    if side == "left":
        return (0.05 * ramp * math.sin(m * 1.1), 0.20 + 0.05 * ramp * math.sin(m * 0.8), 0.08)
    return (0.0, -0.20, 0.08 + 0.06 * ramp * (1 - math.cos(m * 1.0)) / 1.0)


class Painter:
    """손 장면을 두 카메라로 그린다 (장면을 매번 새로 만들지 않고 캡슐만 옮김)."""

    def __init__(self, cams):
        s = mujoco.MjSpec()
        s.visual.global_.offwidth, s.visual.global_.offheight = RES
        wb = s.worldbody
        wb.add_light(pos=[.3, .2, 1.6], dir=[-.1, -.1, -1], diffuse=[.7, .7, .7])
        wb.add_light(pos=[.8, -.5, 1.2], dir=[-.6, .4, -.7], diffuse=[.35, .35, .35], castshadow=False)
        wb.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, pos=[.2, 0, -.02], size=[.8, .9, .02], rgba=[.35, .30, .26, 1])
        wb.add_geom(type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, 0, .0005], size=[.105, .1485, .0005], rgba=[.97, .97, .97, 1])
        for side in SIDES:
            for i in range(len(LINK) + 1):
                b = wb.add_body(name=f"{side}{i}", mocap=True, pos=[0, 0, -5])
                X = hand(side, (0, 0, 0))
                if i < len(LINK):
                    a_, b_, r = LINK[i]
                    h = 0.5 * float(np.linalg.norm(X[a_] - X[b_]))
                else:
                    r, h = .026, .11
                b.add_geom(type=mujoco.mjtGeom.mjGEOM_CAPSULE, size=[r, h, 0], rgba=[.86, .66, .54, 1])
        for i, c in enumerate(cams):
            ax, q = c.R.T, np.zeros(4)
            mujoco.mju_mat2Quat(q, np.c_[ax[:, 0], -ax[:, 1], -ax[:, 2]].reshape(9))
            wb.add_camera(name=f"c{i}", pos=list(c.cam_pos), quat=list(q), fovy=float(np.degrees(2 * np.arctan(c.h / 2 / c.f))))
        self.m = s.compile()
        self.d = mujoco.MjData(self.m)
        self.r = mujoco.Renderer(self.m, RES[1], RES[0])

    def paint(self, hands):
        for side in SIDES:
            X = hands.get(side)
            for i in range(len(LINK) + 1):
                k = self.m.body(f"{side}{i}").mocapid[0]
                if X is None:
                    self.d.mocap_pos[k] = [0, 0, -5]
                    continue
                if i < len(LINK):
                    a, b = X[LINK[i][0]], X[LINK[i][1]]
                else:
                    v = (X[0] - X[9]) / np.linalg.norm(X[0] - X[9])
                    a, b = X[0], X[0] + v * .22
                z = (b - a) / np.linalg.norm(b - a)
                q = np.zeros(4)
                mujoco.mju_quatZ2Vec(q, z)
                self.d.mocap_pos[k], self.d.mocap_quat[k] = 0.5 * (a + b), q
        mujoco.mj_forward(self.m, self.d)
        out = []
        for i in (0, 1):
            self.r.update_scene(self.d, camera=f"c{i}")
            out.append(cv2.imencode(".jpg", self.r.render()[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])[1])
        return out


class FakeGrab:
    """recorder.CamGrabber 와 같은 꼴: 미리 그린 영상을 실제 시간에 맞춰 내준다."""
    video, t0 = None, None

    def __init__(self, index, *a, **k):
        self.i, self.ok = (0 if index == 0 else 1), True
        self._n, self._f = -1, None

    def latest_with_time(self):
        now = time.monotonic()
        n = int(max(0.0, now - FakeGrab.t0 - LEAD) * FPS) if FakeGrab.t0 is not None else 0
        n = min(n, len(FakeGrab.video) - 1)
        stamp = int((now - (FakeGrab.t0 or now)) * FPS)
        if n != self._n:
            self._n, self._f = n, cv2.imdecode(FakeGrab.video[n][self.i], cv2.IMREAD_COLOR)
        return self._f, now, stamp                             # 같은 그림이라도 새 장으로 (켜지는 동안 멈춘 손)

    def latest(self):
        return self.latest_with_time()[0]

    def close(self):
        pass


def main():
    k = RES[0] / T.CAMS[0].w                                   # 12/16: 같은 카메라 자리·화각을 RES 크기 화면으로
    ref = [TableCalib((c.project(CORNERS_TABLE) + 0.5) * k - 0.5, RES[0], RES[1], hfov=math.degrees(2 * math.atan(c.w / 2 / c.f)))
           for c in T.CAMS]
    cams = [TableCalib(c.project(CORNERS_TABLE), c.w, c.h, hfov=math.degrees(2 * math.atan(c.w / 2 / c.f))) for c in ref]
    print("[그리는 중] 손 영상", flush=True)
    p = Painter(ref)
    FakeGrab.video = []
    for i in range(int(T_END * FPS) + 1):
        t = i / FPS
        hands = {s: hand(s, path(t, s)) for s in SIDES if not (s == "right" and T_GONE <= t < T_BACK)}
        FakeGrab.video.append(p.paint(hands))
    out = tempfile.mkdtemp(prefix="pair_e2e_")
    keys = [(T_SPACE, " "), (T_REC, "r"), (T_KEY2, "2"), (T_STOP, " "), (T_STOP + 0.5, "r"), (T_B, "b"), (T_END - 0.5, "q")]
    if LONG:                                                   # 멈춘 동안 SPACE 를 눌렀다 (창이 풀린 뒤에 들어옴)
        keys = [(T_SPACE, " "), (T_REC, "r"), (LONG[0][0] + 1.0, " "), (T_STOP + 0.5, "r"), (T_END - 0.5, "q")]
    done, shots, log = set(), {}, []

    def wait_key(ms=1):
        now = time.monotonic() - FakeGrab.t0 - LEAD
        for i, (t, k) in enumerate(keys):
            if i not in done and now >= t:
                done.add(i)
                log.append((round(now, 2), k))
                return ord(k)
        return 255

    if os.environ.get("E2E_NOWIN") == "1":
        cv2.imshow = cv2.namedWindow = cv2.destroyAllWindows = lambda *a, **k: None
        cv2.getWindowProperty = lambda *a, **k: 1.0
    real_show, stall = cv2.imshow, list(STALL)

    def show(win, img):
        now = time.monotonic() - FakeGrab.t0 - LEAD
        if stall and now >= stall[0][0]:
            time.sleep(stall.pop(0)[1])
        for name, t in (("따라감", 8.0), ("오른손_없음", 12.8), ("처음자세", T_B + 1.0)):
            if name not in shots and now >= t:
                shots[name] = img.copy()
        real_show(win, img)
    one = os.environ.get("E2E_ONE") == "1"                    # 1 이면 손 찾기를 한 프로그램 안에서 (--one-process)
    tp.load_calibs = lambda *a: (cams[0], cams[1], "시험", True)
    if one:
        tp.CamGrabber = FakeGrab
    cv2.waitKey, cv2.imshow = wait_key, show
    vpath = os.path.join(out, "video.pkl")
    with open(vpath, "wb") as f:
        pickle.dump([[b.tobytes() for b in fr] for fr in FakeGrab.video], f)
    FakeGrab.t0 = time.monotonic()
    status = os.path.join(out, "status")
    args = ["--out", out, "--width", str(RES[0]), "--height", str(RES[1]), "--no-sim-viewer", "--arm-args", "--lift 0 --max-speed 0.5 --joint-rate 2.0 --rot-rate 90", "--status", status] + sys.argv[1:]
    args += ["--one-process"] if one else ["--fake-video", json.dumps({"path": vpath, "fps": FPS, "t0": FakeGrab.t0, "lead": LEAD})]
    try:
        tp.main(args)
    finally:
        cv2.waitKey = None
    eps = sorted(glob.glob(os.path.join(out, "*", "ep_*.npz")))
    ok_all = True

    def check(name, ok, info=""):
        nonlocal ok_all
        ok_all &= bool(ok)
        print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))
    check("기록 파일 하나가 저장됨", len(eps) == 1, str(len(eps)))
    if eps and LONG:
        z = np.load(eps[0], allow_pickle=True)
        tt = z["t"] - FakeGrab.t0 - LEAD
        t0, d = LONG[0]
        for s, pre in (("왼", "l_"), ("오른", "r_")):
            fol = z[pre + "follow"].astype(bool)
            run, off = fol[(tt > T_SPACE + 1) & (tt < t0 + tp.UI_STOP_S - 0.3)], fol[tt > t0 + tp.UI_STOP_S + 0.5]
            check(f"{s}팔: 창이 {tp.UI_STOP_S:.0f}초 멈출 때까지는 따라가다가 멈추고, 멈춘 동안 누른 SPACE 로 다시 움직이지 않음",
                  run.all() and len(off) and not off.any(), f"그 전 {run.mean():.2f}, 그 뒤 {off.mean():.2f}")
    elif eps:
        z = np.load(eps[0], allow_pickle=True)
        tt = z["t"] - FakeGrab.t0 - LEAD                       # 시험 시간
        if STALL:
            fl = z["l_follow"].astype(bool)[(tt > T_SPACE + 1) & (tt < T_STOP - 0.3)]
            check("창 그리기가 멈춰도 왼팔은 끊기지 않고 따라감", fl.all(), f"{fl.mean():.2f}, 멈춤 " + ", ".join(f"{a_:g}초에 {b_:g}초" for a_, b_ in STALL))
        check("두 팔 값이 한 파일에", {"l_q", "r_q", "l_hand", "r_hand", "l_wrist_jpg", "r_wrist_jpg", "front_jpg", "l_tri3d"} <= set(z.files), f"{len(z['t'])}줄, 초당 {len(tt) / (tt[-1] - tt[0]):.0f}번")
        true = {s: np.array([path(t, s) for t in tt]) for s in SIDES}
        for s, pre in (("left", "l_"), ("right", "r_")):
            fol = z[pre + "follow"].astype(bool)
            seg = fol & (tt > T_REC + 0.5) & ((tt < T_GONE - 0.3) if s == "right" else (tt < T_STOP - 0.3))
            tgt, hd = z[pre + "target"], true[s]
            a, b = tgt[seg] - tgt[seg].mean(0), hd[seg] - hd[seg].mean(0)
            # 늦음을 맞춘 뒤 (0~0.5초) 남은 오차
            best = None
            for lag in np.arange(0, 0.5, 0.02):
                h2 = np.array([path(t - lag, s) for t in tt[seg]])
                e = np.linalg.norm((tgt[seg] - tgt[seg].mean(0)) - (h2 - h2.mean(0)), axis=1)
                r = float(np.sqrt((e ** 2).mean()))
                if best is None or r < best[0]:
                    best = (r, lag)
            other = "left" if s == "right" else "right"
            h3 = true[other][seg]
            r_o = float(np.sqrt((np.linalg.norm(a - (h3 - h3.mean(0)), axis=1) ** 2).mean()))
            check(f"{'왼' if s == 'left' else '오른'}팔이 {'왼' if s == 'left' else '오른'}손만 따라감", best[0] < 0.015 and best[0] < 0.5 * r_o,
                  f"남은 오차 {best[0] * 1000:.0f} mm, 늦음 {best[1] * 1000:.0f} ms, 상대 손과는 {r_o * 1000:.0f} mm 다름")
        rf, lf = z["r_follow"].astype(bool), z["l_follow"].astype(bool)
        gone = (tt > T_GONE + 2.0) & (tt < T_KEY2 - 0.2)
        check("오른손이 사라지면 오른팔만 멈춤 (1초 뒤)", not rf[gone].any() and lf[gone].all(), f"오른팔 {rf[gone].mean():.2f}, 왼팔 {lf[gone].mean():.2f}")
        mv = np.abs(np.diff(z["r_q"][(tt > T_GONE + 2.2) & (tt < T_KEY2 - 0.2)], axis=0)).sum()
        check("멈춘 오른팔은 움직이지 않음", mv < 0.02, f"{mv:.4f} rad")
        again = (tt > T_KEY2 + 1.0) & (tt < T_STOP - 0.2)
        check("2 를 누르면 오른팔이 다시 따라감", rf[again].mean() > 0.95, f"{rf[again].mean():.2f}")
        jump = max(float(np.abs(np.diff(z[p_ + "q_cmd"], axis=0)).max()) for p_ in ("l_", "r_"))
        check("관절 명령이 튀지 않음", jump < 0.06, f"한 줄 최대 {math.degrees(jump):.1f}도")
        # 12/11: 손 9점(기본)이면 손목·엄지·검지 9점만 삼각측량해 기록하고 나머지 12점은 빈 값 (화면 점 21개는 l2·l2b 에 그대로 있음)
        fin9 = np.isfinite(z["l_tri3d"][:, :9]).all(axis=(1, 2)).mean()
        check("두 팔이 닿은 적 없음 · 기록 중 손 점 원본 있음 (손목·엄지·검지 9점)", fin9 > 0.5, f"{fin9:.2f}")
    check("키가 모두 먹음", len(done) == len(keys), str(log))
    for k, v in shots.items():
        cv2.imwrite(os.path.join(out, k + ".jpg"), v)
    print("\n결과:", "모두 통과" if ok_all else "실패 있음", f"({RES[0]}x{RES[1]})", "| 화면:", out)


if __name__ == "__main__":
    main()
