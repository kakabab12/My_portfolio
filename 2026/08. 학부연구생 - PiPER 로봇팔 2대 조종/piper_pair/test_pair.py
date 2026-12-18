"""팔 2대 부품 시험 (2026-12-01). 카메라·팔 없이 돈다.   webcam_piper/.venv/bin/python test_pair.py

1) 두 손 알아보기 (hand_pair): 가상 왼손·오른손을 두 카메라에 비춰 순서를 섞고, 잡음·놓침·겹침·엇갈림·같은 손 두 번 찾음을 흉내
2) 두 팔 거리 (pair_guard): 로봇 모델(mujoco)의 충돌 모양으로 잰 거리보다 늘 작거나 같은지 (안전한 쪽)
3) 막기: 손이 빠르게 파고들어도 관절이 튀지 않고 정한 거리 안으로 안 들어가는지
4) 기록 합치기 (pair_server.PairRecorder): 시각 맞춤, 한쪽만 멈춤, 지우기
5) 손 9점 (12/11, 논문 Point Policy 처럼): 1) 과 같은 시험을 points="paper9" 로, 그리고 손을 돌린 만큼 방향이 도는지
"""
import math
import os
import tempfile
import time

import numpy as np

import geometry as G
from geometry import TableCalib, intrinsics
from hand_pair import SIDES, SIGN, HandPair, chirality, chirality9
from test_geometry import grasp_like_flat, hand_model, look_at, rot_axis, rotz

CHECKS = []
RNG = np.random.default_rng(7)
W, H, F = 1280, 960, 1045.0


def check(name, ok, info=""):
    CHECKS.append((name, bool(ok)))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def make_calib(pos, tgt=(0, 0, 0.10)):
    R, t = look_at(np.array(pos, float), np.array(tgt, float))
    c = TableCalib.__new__(TableCalib)
    c.R, c.t, c.f, c.w, c.h, c.K = R, t, F, W, H, intrinsics(F, W, H)
    c.cam_pos = np.array(pos, float)
    c.img_pts, c.focal_source, c.reproj_px = None, "given", 0.0
    return c


# 권하는 카메라 자리 (종이 앞 60 cm, 좌우 30 cm, 높이 80 cm)
CAMS = (make_calib((0.60, -0.30, 0.80)), make_calib((0.60, 0.30, 0.80)))


def hand3d(side, pos, yaw=0.0, tilt=0.0, kind="grasp"):
    """책상 좌표의 손 21점. 왼손은 오른손 모양을 좌우로 뒤집은 것."""
    p = grasp_like_flat() if kind == "grasp" else hand_model("flat") - hand_model("flat")[[0, 9]].mean(0)
    if side == "left":
        p = p * np.array([1, -1, 1])
    return (rotz(yaw) @ rot_axis([0, 1.0, 0], tilt) @ p.T).T + np.asarray(pos, float)


def see(calib, X, noise):
    Xc = (calib.R @ X.T).T + calib.t
    u = (calib.K @ Xc.T).T
    img = u[:, :2] / u[:, 2:]
    img = img + RNG.normal(0, noise * 0.5, img.shape) + RNG.normal(0, noise * 0.8, (1, 2))    # 점마다 + 손 통째로
    if np.any(img < -60) or np.any(img[:, 0] > W + 60) or np.any(img[:, 1] > H + 60):
        return None
    return {"img_px": img, "world": X - X.mean(0), "label": RNG.choice(["Left", "Right"]), "score": float(RNG.uniform(0.6, 1))}


def shoot(hands, noise=5.0, miss=0.0, dup=0.0):
    """두 카메라 화면의 손 목록 (순서 섞음, 가끔 놓침, 가끔 같은 손 두 번)."""
    out = []
    for c in CAMS:
        l_ = []
        for X in hands.values():
            if RNG.random() < miss:
                continue
            h = see(c, X, noise)
            if h is not None:
                l_.append(h)
                if RNG.random() < dup and len(hands) == 1:
                    h2 = dict(h)
                    h2["img_px"] = h["img_px"] + RNG.normal(0, 4, (21, 2))
                    h2["score"] = h["score"] * 0.8
                    l_.append(h2)
        RNG.shuffle(l_)
        out.append(l_[:2])
    return out


def true_pinch(X, points="all21"):
    return 0.5 * (X[4] + X[8]) if points == "paper9" else 0.5 * (X[4] + X[[8, 12, 16, 20]].mean(0))


def run_track(traj, n=300, fps=20, noise=5.0, miss=0.05, dup=0.0, locked=True, points="all21"):
    """traj(i, side) → 손 자세 dict(pos, yaw, tilt) 또는 None(안 보임). 돌려줌: 맞음·틀림·못 찾음 수, 위치 오차(mm)."""
    hp = HandPair(*CAMS, points=points)
    ok = wrong = none = total = 0
    errs = []
    for i in range(n):
        t = i / fps
        hands = {}
        for s in SIDES:
            p = traj(i, s)
            if p is not None:
                hands[s] = hand3d(s, **p)
        l1, l2 = shoot(hands, noise, miss, dup)
        got = hp(l1, l2, t, locked=locked and i > 20)
        for s in SIDES:
            if s not in hands:
                wrong += s in got
                continue
            total += 1
            true = true_pinch(hands[s], points)
            if s not in got:
                none += 1
                continue
            e = float(np.linalg.norm(got[s]["pinch"] - true))
            o = "right" if s == "left" else "left"
            if o in hands:
                eo = float(np.linalg.norm(got[s]["pinch"] - true_pinch(hands[o], points)))
                if eo < e:
                    wrong += 1
                    continue
            ok += 1
            errs.append(e * 1000)
    return ok, wrong, none, total, errs


def check_hands():
    print("[두 손 알아보기]")
    # 왼손·오른손 모양
    bad = 0
    for _ in range(400):
        for s in SIDES:
            X = hand3d(s, (RNG.uniform(-.15, .2), RNG.uniform(-.3, .3), RNG.uniform(.02, .25)), RNG.uniform(-1.2, 1.2), RNG.uniform(-.8, .8))
            bad += SIGN[s] * chirality(X) <= 0
    check("3D 손 모양으로 왼손·오른손 구분 (여러 방향 800번)", bad == 0, f"틀림 {bad}")
    # 손바닥 방향: 왼손도 아래를 보면 아래
    ok = True
    for s in SIDES:
        X = hand3d(s, (0, 0, 0.1))
        r = G.hand_summary(X, (8, 12, 16, 20), SIGN[s])
        ok &= r["normal"][2] < -0.7
    check("왼손·오른손 모두 손바닥이 아래면 normal 이 아래", ok)
    # 집게 방향: 왼손을 안쪽으로 돌린 것과 오른손을 안쪽으로 돌린 것이 좌우 대칭
    a = G.hand_summary(hand3d("left", (0, 0.2, 0.1), yaw=0.4), (8, 12, 16, 20), -1)["yaw"]
    b = G.hand_summary(hand3d("right", (0, -0.2, 0.1), yaw=-0.4), (8, 12, 16, 20), 1)["yaw"]
    check("왼손·오른손 돌림이 좌우 대칭", abs(math.remainder(a + b, math.pi)) < 1e-6, f"{math.degrees(a):.0f} / {math.degrees(b):.0f}도")

    def still(i, s):
        return {"pos": (0.0, SIGN[s] * -0.22, 0.10)}
    ok_, wr, no, tot, er = run_track(still)
    check("가만히 둔 두 손 (놓침 5%)", wr == 0 and ok_ > 0.85 * tot, f"맞음 {ok_}/{tot}, 바뀜 {wr}, 오차 {np.median(er):.1f} mm")

    def work(i, s):
        a_ = i / 20 * 2.2 + (0 if s == "left" else 1.3)
        return {"pos": (0.06 * math.cos(a_), SIGN[s] * -0.20 + 0.08 * math.sin(a_ * 0.7), 0.10 + 0.07 * math.sin(a_ * 1.3)),
                "yaw": 0.5 * math.sin(a_), "tilt": 0.4 * math.sin(a_ * 0.9)}
    ok_, wr, no, tot, er = run_track(work, n=600, noise=6.0)
    check("두 손을 같이 움직임 (30초, 잡음 6 px)", wr == 0 and ok_ > 0.85 * tot,
          f"맞음 {ok_}/{tot}, 바뀜 {wr}, 오차 가운데 {np.median(er):.1f} · 95% {np.percentile(er, 95):.1f} mm")

    def cross(i, s):                                              # 두 손이 높이를 달리해 엇갈렸다 돌아옴 (초당 0.3 m)
        y0 = SIGN[s] * -0.20
        ph = min(1.0, max(0.0, (i - 40) / 60)) if i < 160 else max(0.0, 1 - (i - 160) / 60)
        return {"pos": (0.02 if s == "left" else -0.05, y0 * (1 - 2 * ph), 0.06 if s == "left" else 0.22)}
    ok_, wr, no, tot, er = run_track(cross, n=260, noise=5.0)
    check("두 손이 엇갈려도 왼손·오른손이 안 바뀜", wr == 0, f"맞음 {ok_}/{tot}, 바뀜 {wr}")

    def occl(i, s):                                               # 오른손이 0.35초 가렸다가 다시 보임 (그 사이 5 cm 움직임)
        if s == "right" and 60 <= i < 67:
            return None
        return {"pos": (0.0 + (0.05 if i >= 67 and s == "right" else 0.0), SIGN[s] * -0.18, 0.12)}
    ok_, wr, no, tot, er = run_track(occl, n=160, miss=0.0)
    check("한 손이 잠깐 가려도 다른 손이 그 자리를 차지하지 않음", wr == 0, f"맞음 {ok_}/{tot}, 바뀜 {wr}")

    for s in SIDES:                                               # 처음부터 한 손만 보임, 가운데나 반대쪽에 있어도
        good = 0
        for k in range(40):
            hp = HandPair(*CAMS)
            X = hand3d(s, (RNG.uniform(-.1, .1), RNG.uniform(-.15, .15), RNG.uniform(.05, .2)), RNG.uniform(-.8, .8), RNG.uniform(-.4, .4))
            g = {}
            for i in range(5):
                g = hp(*shoot({s: X}, 5.0, 0.0, 0.3), i / 20)
            good += list(g) == [s]
        check(f"{'왼손' if s == 'left' else '오른손'} 하나만 보일 때 (어디에 있든)", good >= 38, f"{good}/40")
    good = 0                                                      # 두 손을 처음부터 엇갈려 놓고 시작 (왼손이 오른쪽)
    for k in range(40):
        hp = HandPair(*CAMS)
        hands = {"left": hand3d("left", (0, -0.15, 0.1)), "right": hand3d("right", (0, 0.15, 0.1))}
        for i in range(6):
            g = hp(*shoot(hands, 5.0), i / 20)
        good += all(s in g and np.sign(g[s]["pinch"][1]) == np.sign(hands[s][:, 1].mean()) for s in SIDES)
    check("두 손을 엇갈려 놓고 시작해도 손 모양으로 맞게", good >= 36, f"{good}/40")
    # 잘못된 짝이 손으로 받아들여지지 않나: 카메라 1 은 왼손만, 카메라 2 는 오른손만
    acc = 0
    for k in range(200):
        hp = HandPair(*CAMS)
        y = RNG.uniform(0.1, 0.3)
        z = RNG.uniform(0.02, 0.2)
        h1 = see(CAMS[0], hand3d("left", (RNG.uniform(-.1, .15), y, z)), 3.0)
        h2 = see(CAMS[1], hand3d("right", (RNG.uniform(-.1, .15), -y, z)), 3.0)
        if h1 and h2:
            acc += bool(hp([h1], [h2], 0.0))
    check("카메라마다 다른 손을 본 것은 손으로 받지 않음", acc <= 2, f"잘못 받음 {acc}/200")
    t0 = time.perf_counter()
    hp = HandPair(*CAMS)
    hands = {s: hand3d(s, (0, SIGN[s] * -0.2, 0.1)) for s in SIDES}
    ls = [shoot(hands, 5.0) for _ in range(60)]
    t0 = time.perf_counter()
    for i, (l1, l2) in enumerate(ls):
        hp(l1, l2, i / 20)
    ms = (time.perf_counter() - t0) / 60 * 1000
    check("두 손 계산 시간 한 장면 15 ms 안", ms < 15, f"{ms:.1f} ms")


def check_hands9():
    print("[손 9점 (논문 Point Policy 처럼)]")
    bad = 0
    for _ in range(400):
        for s in SIDES:
            X = hand3d(s, (RNG.uniform(-.15, .2), RNG.uniform(-.3, .3), RNG.uniform(.02, .25)), RNG.uniform(-1.2, 1.2), RNG.uniform(-.8, .8))
            bad += SIGN[s] * chirality9(X) <= 0
    check("9점으로 왼손·오른손 구분 (여러 방향 800번)", bad == 0, f"틀림 {bad}")
    ok, info = True, []
    for s in SIDES:
        n9 = G.palm_normal9(hand3d(s, (0, 0, 0.1)), SIGN[s])
        n21 = G.palm_normal(hand3d(s, (0, 0, 0.1)), SIGN[s])
        ok &= n9[2] < -0.7
        info.append(f"{math.degrees(math.acos(float(np.clip(n9 @ n21, -1, 1)))):.0f}°")
    check("9점 손바닥 방향: 왼손·오른손 모두 아래면 아래", ok, "21점 식과 " + " / ".join(info))
    a = G.hand_summary9(hand3d("left", (0, 0.2, 0.1), yaw=0.4), -1)["yaw"]
    b = G.hand_summary9(hand3d("right", (0, -0.2, 0.1), yaw=-0.4), 1)["yaw"]
    check("9점: 왼손·오른손 돌림이 좌우 대칭", abs(math.remainder(a + b, math.pi)) < 1e-6, f"{math.degrees(a):.0f} / {math.degrees(b):.0f}도")

    def still(i, s):
        return {"pos": (0.0, SIGN[s] * -0.22, 0.10)}
    ok_, wr, no, tot, er = run_track(still, points="paper9")
    check("9점: 가만히 둔 두 손 (놓침 5%)", wr == 0 and ok_ > 0.85 * tot, f"맞음 {ok_}/{tot}, 바뀜 {wr}, 오차 {np.median(er):.1f} mm")

    def work(i, s):
        a_ = i / 20 * 2.2 + (0 if s == "left" else 1.3)
        return {"pos": (0.06 * math.cos(a_), SIGN[s] * -0.20 + 0.08 * math.sin(a_ * 0.7), 0.10 + 0.07 * math.sin(a_ * 1.3)),
                "yaw": 0.5 * math.sin(a_), "tilt": 0.4 * math.sin(a_ * 0.9)}
    ok_, wr, no, tot, er = run_track(work, n=600, noise=6.0, points="paper9")
    check("9점: 두 손을 같이 움직임 (30초, 잡음 6 px)", wr == 0 and ok_ > 0.85 * tot,
          f"맞음 {ok_}/{tot}, 바뀜 {wr}, 오차 가운데 {np.median(er):.1f} · 95% {np.percentile(er, 95):.1f} mm")

    def cross(i, s):
        y0 = SIGN[s] * -0.20
        ph = min(1.0, max(0.0, (i - 40) / 60)) if i < 160 else max(0.0, 1 - (i - 160) / 60)
        return {"pos": (0.02 if s == "left" else -0.05, y0 * (1 - 2 * ph), 0.06 if s == "left" else 0.22)}
    ok_, wr, no, tot, er = run_track(cross, n=260, noise=5.0, points="paper9")
    check("9점: 두 손이 엇갈려도 왼손·오른손이 안 바뀜", wr == 0, f"맞음 {ok_}/{tot}, 바뀜 {wr}")
    acc = 0
    for k in range(200):
        hp = HandPair(*CAMS, points="paper9")
        y = RNG.uniform(0.1, 0.3)
        z = RNG.uniform(0.02, 0.2)
        h1 = see(CAMS[0], hand3d("left", (RNG.uniform(-.1, .15), y, z)), 3.0)
        h2 = see(CAMS[1], hand3d("right", (RNG.uniform(-.1, .15), -y, z)), 3.0)
        if h1 and h2:
            acc += bool(hp([h1], [h2], 0.0))
    check("9점: 카메라마다 다른 손을 본 것은 손으로 받지 않음", acc <= 2, f"잘못 받음 {acc}/200")
    # 손을 돌린 만큼 방향이 도는지: 기준 손을 잡은 뒤 손을 z 축으로 0.6 rad, y 축으로 0.4 rad 돌림 (기준 → 지금 회전, 논문 식)
    for rot in ("base4", "paper9"):
        errs = []
        for k in range(20):
            hp = HandPair(*CAMS, points="paper9", rot=rot)
            p0 = (0.0, -0.2, 0.1)
            for i in range(14):
                g = hp(*shoot({"right": hand3d("right", p0)}, 3.0), i / 20)
            n0, a0 = g["right"]["normal"].copy(), g["right"]["axis"].copy()
            yaw, tilt = RNG.uniform(-0.6, 0.6), RNG.uniform(-0.4, 0.4)
            Rt = rotz(yaw) @ rot_axis([0, 1.0, 0], tilt)
            for i in range(14, 20):
                g = hp(*shoot({"right": hand3d("right", p0, yaw=yaw, tilt=tilt)}, 3.0), i / 20)
            if "right" in g:
                errs.append(max(math.degrees(math.acos(float(np.clip(g["right"]["normal"] @ (Rt @ n0), -1, 1)))),
                                math.degrees(math.acos(float(np.clip(g["right"]["axis"] @ (Rt @ a0), -1, 1))))))
        check(f"9점 회전 ({rot}): 손을 돌린 만큼 손바닥 쪽·닫히는 줄이 돎 (20번)", len(errs) >= 18 and np.percentile(errs, 90) < 8,
              f"{len(errs)}번, 틀린 각 가운데 {np.median(errs):.1f}° · 90% {np.percentile(errs, 90):.1f}°")
    hp = HandPair(*CAMS, points="paper9")
    hands = {s: hand3d(s, (0, SIGN[s] * -0.2, 0.1)) for s in SIDES}
    ls = [shoot(hands, 5.0) for _ in range(60)]
    t0 = time.perf_counter()
    for i, (l1, l2) in enumerate(ls):
        hp(l1, l2, i / 20)
    ms = (time.perf_counter() - t0) / 60 * 1000
    check("9점: 두 손 계산 시간 한 장면 15 ms 안", ms < 15, f"{ms:.1f} ms")


def surface(m, d, a, b, n=3000):
    """두 모양(네모·캡슐) 표면 점 사이 가장 가까운 거리."""
    def pts(g):
        s, R = m.geom_size[g], d.geom_xmat[g].reshape(3, 3)
        if m.geom_type[g] == 6:
            q = RNG.uniform(-1, 1, (n, 3)) * s
            ax = RNG.integers(0, 3, n)
            q[np.arange(n), ax] = np.sign(q[np.arange(n), ax]) * s[ax]
        else:
            u = RNG.normal(size=(n, 3))
            q = u / np.linalg.norm(u, axis=1, keepdims=True) * s[0]
            q[:, 2] += RNG.uniform(-1, 1, n) * s[1]
        return d.geom_xpos[g] + q @ R.T
    A, B = pts(a), pts(b)
    return float(np.sqrt(min(((A[i:i + 500, None] - B[None]) ** 2).sum(-1).min() for i in range(0, n, 500))))


def check_guard():
    print("[두 팔 거리]")
    import mujoco

    from pair_guard import PairGuard, SideGuard
    from piper_kin import HOME_Q, PiperKin
    from sim_pair import ROBOT_XML
    if not os.path.exists(str(ROBOT_XML)):            # 12/18: 공개 저장소에는 로봇 메시 모델이 없음 → 이 묶음만 건너뜀
        print("  건너뜀: 로봇 모델 파일이 없음 (%s). 두 팔 거리 시험은 연구실 PC 에서만" % ROBOT_XML)
        return
    gap = 0.5
    spec = mujoco.MjSpec()
    spec.compiler.degree = False
    for p, y in (("L_", gap / 2), ("R_", -gap / 2)):
        ch = mujoco.MjSpec.from_file(str(ROBOT_XML))
        ch.compiler.degree = False
        spec.attach(ch, prefix=p, frame=spec.worldbody.add_frame(pos=[0, y, 0]))
    m = spec.compile()
    d = mujoco.MjData(m)
    k = PiperKin()
    g = PairGuard(gap, kin=k)
    jq = {s: [m.joint(p + f"robot0_joint{i}").qposadr[0] for i in range(1, 7)] for s, p in (("left", "L_"), ("right", "R_"))}
    col = {p: [i for i in range(m.ngeom) if m.geom_contype[i] and m.geom(i).name.startswith(p)] for p in ("L_", "R_")}
    ft = np.zeros(6)
    worst, n = -9.0, 0
    for _ in range(600):
        ql, qr = RNG.uniform(k.lo, k.hi), RNG.uniform(k.lo, k.hi)
        ql[0], qr[0] = RNG.uniform(-1.6, 0.3), RNG.uniform(-0.3, 1.6)
        d.qpos[jq["left"]], d.qpos[jq["right"]] = ql, qr
        for p in ("L_", "R_"):                                    # 손가락은 아무 폭
            w = RNG.uniform(0, 0.035)
            d.qpos[[m.joint(p + f"gripper0_finger_joint{i}").qposadr[0] for i in (1, 2)]] = [w, -w]
        mujoco.mj_kinematics(m, d)
        mujoco.mj_comPos(m, d)
        gd = g.distance(ql, qr)
        if gd > 0.2:
            continue
        md = 9.0
        for a in col["L_"]:
            for b in col["R_"]:
                x = mujoco.mj_geomDistance(m, d, a, b, 1.0, ft)
                # MuJoCo 3.8 은 네모-네모 거리를 가끔 0 으로 잘못 준다 (12/1, 표면 점으로 재면 20~30 cm) → 그때만 표면 점으로
                if x < gd:
                    x = max(x, surface(m, d, a, b) - 0.015)
                md = min(md, x)
        n += 1
        worst = max(worst, gd - md)
    check("잰 거리가 로봇 모델 충돌 모양 거리보다 늘 작음 (안전한 쪽)", worst < 0, f"{n}자세, 가장 덜 안전한 때도 {-worst * 100:.1f} cm 여유")
    # 막기: 오른팔은 가운데에 멈춰 있고, 왼팔 손이 1 m/s 로 오른팔 속으로 파고든다 (Mapper 전체 길)
    from mapping import Mapper
    for hz, speed, jr in ((100, 1.0, 3.0), (100, 0.3, 1.5)):
        g = PairGuard(gap, kin=k)
        mpL, mpR = Mapper(k, max_speed=speed, max_joint_rate=jr, box_x=(0.12, 0.5), box_y=0.4, max_z=0.3), None
        mpL.hold_start = True
        mpL.sync_to(HOME_Q)
        qr = k.ik(np.array([0.30, 0.22, 1.0]), k.fk(HOME_Q)[1], HOME_Q, iters=100)      # 오른팔 끝 = 세계 y −0.03
        g.set("right", qr)
        g.set("left", HOME_Q)
        mpL.guard = SideGuard(g, "left")
        tip0 = mpL.cur.copy()
        mind, dqm, q_prev = 9.0, 0.0, HOME_Q.copy()
        goal = np.array([0.30, -0.25, 1.0])                                            # 왼팔 밑동 기준 → 세계 y 0
        for i in range(400):
            a = min(1.0, i / 60)
            b = 1.0 if i < 250 else max(0.0, 1 - (i - 250) / 60)                        # 되돌아옴
            hand = {"pinch": (goal + np.array([0, -0.15, 0]) - tip0) * a * b, "yaw": 0.0, "gap": 0.06}
            q, _ = mpL.step(hand, 1 / hz, True, 10)
            g.set("left", q)
            mind = min(mind, g.dist)
            dqm = max(dqm, float(np.abs(q - q_prev).max()))
            q_prev = q
        back = float(np.linalg.norm(k.fk(q)[0] - tip0))
        check(f"빠른 손이 파고들어도 {g.stop * 100:.0f} cm 안으로 안 들어감 (속도 {speed} m/s)", mind > g.stop * 0.9 and g.blocks > 0, f"가장 가까운 거리 {mind * 100:.1f} cm, 막음 {g.blocks}")
        check("막혔다 풀려도 관절이 튀지 않음", dqm <= jr / hz + 1e-6, f"한 박자 최대 {math.degrees(dqm):.2f}도")
        check("손을 되돌리면 팔도 제자리로", back < 0.02, f"{back * 1000:.0f} mm")


def check_recorder():
    print("[기록 합치기]")
    from pair_server import PairRecorder
    with tempfile.TemporaryDirectory() as td:
        pr = PairRecorder(td, {"x": 1})
        L, R = pr.sides["left"], pr.sides["right"]
        L.start()
        R.start()
        for i in range(200):
            L.add(t=i * 0.01, q=np.full(6, i, float), follow=True, front_jpg=b"a", sim_cube=np.zeros(7), wrist_jpg=b"w")
            if i % 2 == 0:
                R.add(t=i * 0.01 + 0.003, q=np.full(6, -i, float), follow=False, wrist_jpg=b"z")
        r1 = L.stop()
        check("한쪽만 끝났을 때는 아직 저장 안 함", not os.path.exists(r1[0]) and pr.active)
        r2 = R.stop()
        z = np.load(r2[0], allow_pickle=True)
        keys = set(z.files)
        check("한 파일에 두 팔 값 (l_, r_), 같이 쓰는 값은 한 번", {"l_q", "r_q", "front_jpg", "sim_cube", "t", "l_wrist_jpg", "r_wrist_jpg"} <= keys and "l_front_jpg" not in keys,
              f"{len(z['t'])}줄")
        same = np.abs(z["l_q"][:, 0] + z["r_q"][:, 0]).max()
        check("같은 시각끼리 맞음", same <= 1.0 + 1e-9 and np.abs(z["dt_pair"]).max() <= 0.0101, f"시각 차 최대 {np.abs(z['dt_pair']).max() * 1000:.0f} ms")
        a, b = L.discard_last(), R.discard_last()
        check("지우기는 한 번만 (두 팔이 같은 답)", a == b == r2[0] and not os.path.exists(a) and L.discard_last() is None and R.discard_last() is None)
        L.start()
        R.start()
        for i in range(50):
            L.add(t=i * 0.01, q=np.zeros(6))
            R.add(t=i * 0.01, q=np.zeros(6))
        L.stop()
        time.sleep(1.1)
        pr.poll()
        check("한 팔 쪽이 멈춰 버려도 1초 뒤 저장됨", len(pr.base.saved) == 1 and not pr.active and not R.on)
        L.start()
        R.start()
        n = len(pr.base.saved)
        L.stop()
        R.stop()
        check("빈 기록은 파일을 안 만듦", len(pr.base.saved) == n)


def check_misc():
    print("[그 밖]")
    from teleop_pair import coverage, load_calibs
    cov = coverage(*CAMS)
    near = coverage(make_calib((0.51, -0.13, 0.48), (0.05, 0, 0.05)), make_calib((0.48, 0.26, 0.49), (0.05, 0, 0.05)))
    check("권하는 카메라 자리면 두 손 자리가 다 보임", min(cov.values()) > 0.99, f"왼 {cov['left'] * 100:.0f}% 오른 {cov['right'] * 100:.0f}% (가까운 자리면 {min(near.values()) * 100:.0f}%)")
    from piper_kin import HOME_Q, PiperKin
    from panel import pair_panel
    img = pair_panel(PiperKin(), {"left": {"q": HOME_Q, "tgt": None, "w": 0.03, "follow": True, "hand": True}, "right": {"q": HOME_Q, "tgt": [0.3, 0, 1], "w": None, "follow": False, "hand": False}},
                     0.5, 0.03, True, ["a", "!b"])
    check("화면 그림", img.shape[2] == 3)


if __name__ == "__main__":
    check_hands()
    check_hands9()
    check_guard()
    check_recorder()
    check_misc()
    bad = [n for n, ok in CHECKS if not ok]
    print("\n결과:", "모두 통과" if not bad else f"실패 {len(bad)}개: {bad}", f"({len(CHECKS)}개)")
