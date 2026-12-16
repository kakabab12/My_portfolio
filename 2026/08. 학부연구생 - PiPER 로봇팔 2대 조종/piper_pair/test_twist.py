"""손목 돌림 → 집게 돌림 시험 (2026-12-16). 카메라·팔 없이 돈다.   webcam_piper/.venv/bin/python test_twist.py

사용자: "손목 돌리면 그리퍼도 손목에 따라서 움직이게 해줘. 가로로 된 물체가 안 잡혀"
1) geometry.twist_about: 회전에서 손 길이 축 둘레 몫만 뽑는지 (들기·꺾기 몫은 빠지는지)
2) hand_pair: 가상 손을 두 카메라에 비춰, 손 길이 축으로 돌린 만큼 twist 가 나오는지 / 손가락을 오므려도 그대로인지
3) mapping orient="twist": 집게가 향하는 쪽은 그대로, 제 축 둘레로 손목 돌림만큼 도는지 / 손가락을 붙여도 도는지 /
   6번 관절 끝에서 멈추고 반대쪽으로 휙 넘어가지 않는지 / 집게 끝 자리가 그대로인지
"""
import math

import numpy as np

import geometry as G
from hand_pair import SIDES, SIGN, HandPair
from mapping import Mapper
from piper_kin import PiperKin
from test_geometry import rot_axis
from test_pair import CAMS, RNG, hand3d, shoot

CHECKS = []


def check(name, ok, info=""):
    CHECKS.append((name, bool(ok)))
    print(("  통과  " if ok else "  실패  ") + name + (f"  ({info})" if info else ""))


def twist_around_hand(X, ang, extra=None):
    """손 21점 X 를 손 길이 축(손목 → 검지 뿌리) 둘레로 ang 돌림 (손목을 축 위에 둠). extra = 그 뒤에 더할 회전 (들기·꺾기)."""
    u = X[G.INDEX_MCP] - X[G.WRIST]
    R = rot_axis(u / np.linalg.norm(u), ang)
    if extra is not None:
        R = extra @ R
    c = X[G.WRIST]
    return (R @ (X - c).T).T + c


def close_fingers(X, k):
    """엄지·검지 끝 쪽 마디(엄지 3·4, 검지 6·7·8)를 두 끝 가운데로 k (0~1) 만큼 모음."""
    X = X.copy()
    mid = 0.5 * (X[4] + X[8])
    for i in (3, 4, 6, 7, 8):
        X[i] = X[i] + k * (mid - X[i]) * (1.0 if i in (4, 8) else 0.5)
    return X


def check_math():
    print("[회전에서 손목 돌림만 뽑기]")
    errs = []
    for _ in range(300):
        u = RNG.normal(size=3)
        u /= np.linalg.norm(u)
        a = RNG.uniform(-2.8, 2.8)
        k = np.cross(u, RNG.normal(size=3))
        sw = rot_axis(k / np.linalg.norm(k), RNG.uniform(-1.2, 1.2))
        errs.append(abs(math.remainder(G.twist_about(sw @ rot_axis(u, a), u) - a, 2 * math.pi)))
        errs.append(abs(G.twist_about(sw, u)))
    check("돌림 + 들기·꺾기 섞은 300개: 돌림만 남음", max(errs) < 1e-9, f"가장 큰 틀림 {math.degrees(max(errs)):.1e}°")


def check_hand():
    print("[가상 손 → 손목 돌림 (손 9점, 회전 네 점)]")
    for s in SIDES:
        errs, n_ok = [], 0
        for k in range(20):
            hp = HandPair(*CAMS, points="paper9")
            p0 = (0.0, SIGN[s] * -0.2, 0.1)
            X0 = hand3d(s, p0, yaw=RNG.uniform(-0.5, 0.5))
            for i in range(14):
                g = hp(*shoot({s: X0}, 3.0), i / 20)
            if s not in g or "twist" not in g[s]:
                continue
            t0 = g[s]["twist"]
            ang = RNG.uniform(-1.4, 1.4)
            lift = rot_axis([0, 1.0, 0], RNG.uniform(-0.3, 0.3))        # 손을 조금 들거나 숙인 채로 돌림
            X1 = twist_around_hand(X0, ang, lift)
            got = []
            for i in range(14, 22):
                g = hp(*shoot({s: X1}, 3.0), i / 20)
                if s in g:
                    got.append(math.remainder(g[s]["twist"] - t0, 2 * math.pi))
            if got:
                n_ok += 1
                errs.append(abs(math.degrees(np.median(got) - ang)))
        check(f"{s}: 손 길이 축으로 −80~80° 돌림 (들기·숙이기 섞음, 잡음 3 px, 20번)", n_ok >= 18 and np.percentile(errs, 90) < 8,
              f"{n_ok}번, 틀린 각 가운데 {np.median(errs):.1f}° · 90% {np.percentile(errs, 90):.1f}°")
    dev = {"close": [], "still": []}
    for k in range(40):
        kind = "close" if k % 2 else "still"
        hp = HandPair(*CAMS, points="paper9")
        X0 = hand3d("right", (0.0, -0.2, 0.1))
        for i in range(14):
            g = hp(*shoot({"right": X0}, 2.0), i / 20)
        if "right" not in g:
            continue
        t0 = g["right"]["twist"]
        for i in range(14, 22):
            X = close_fingers(X0, (i - 13) / 8) if kind == "close" else X0
            g = hp(*shoot({"right": X}, 2.0), i / 20)
            if "right" in g:
                dev[kind].append(abs(math.degrees(math.remainder(g["right"]["twist"] - t0, 2 * math.pi))))
    c90, s90 = np.percentile(dev["close"], 90), np.percentile(dev["still"], 90)
    check("손가락만 오므림 (엄지·검지 끝 마디): 손목 돌림 바뀜이 손을 가만히 둔 잡음과 같은 정도", c90 < s90 + 1.0 and c90 < 6,
          f"오므림 가운데 {np.median(dev['close']):.1f}° · 90% {c90:.1f}°, 가만히 가운데 {np.median(dev['still']):.1f}° · 90% {s90:.1f}° (잡음 2 px)")


def make_mapper(kin, q0):
    m = Mapper(kin, 0.30, 0.0, 1.0, max_speed=0.3, max_joint_rate=1.5)
    m.max_yaw_rate = math.radians(90)
    m.orient, m.hold_start = "twist", True
    m.sync_to(q0)
    return m


def spin_of(R, R0):
    """R0 → R 가 아래 축(세계 −z) 둘레로 돈 각 (오른손 법칙) = 집게 yaw 가 줄어든 각."""
    y = lambda M: math.atan2(M[1, 0], M[0, 0])               # noqa: E731
    return -math.remainder(y(R) - y(R0), 2 * math.pi)


def down_angle(R):
    return math.degrees(math.acos(float(np.clip(-R[2, 2], -1, 1))))


def run(m, kin, tws, gap=0.06, steps=60, dt=0.01):
    meas_pinch = np.array([0.0, 0.0, 0.05])
    for tw in tws:
        meas = {"pinch": meas_pinch, "yaw": 0.0, "gap": gap, "normal": np.array([0.0, 0.0, -1.0]),
                "axis": np.array([0.0, 1.0, 0.0]), "twist": tw}
        for _ in range(steps):
            q, _ = m.step(meas, dt, True, ik_iters=20)
    return q


def check_mapping():
    print("[손목 돌림 → 집게 (팔 쪽 mapping)]")
    from home import load_home
    kin = PiperKin()
    q0 = load_home()
    if q0 is None:                      # home_pose.json 은 PC 마다 저장하는 파일이라 저장소 사본에는 없음 → 11/23 실물에서 저장한 B
        q0 = np.radians([-2.82, 92.996, -26.67, 4.49, 43.984, -7.491])
    q0 = np.asarray(q0, float)
    p0, R0 = kin.fk(q0)
    res = []
    for d in (math.radians(30), math.radians(60), math.radians(90), math.radians(-45), math.radians(-90)):
        m = make_mapper(kin, q0)
        q = run(m, kin, [0.2, 0.2 + d], steps=150)
        p, R = kin.fk(q)
        spin = math.degrees(spin_of(R, R0))
        tilt = down_angle(R)
        res.append((math.degrees(d), spin, tilt, float(np.linalg.norm(p - p0)) * 1000))
    ok = all(abs(a - b) < 3 and t < 3 and e < 5 for a, b, t, e in res)
    check(f"처음 자세 B (아래에서 {down_angle(R0):.0f}° 기울어짐, 책상 바로 위) 에서 손목 30·60·90·−45·−90° → 집게가 똑바로 아래로 서며 "
          "같은 각만큼 돎, 끝 자리는 그대로", ok,
          ", ".join(f"{a:+.0f}→{b:+.1f}° (아래와 {t:.1f}°, 끝 {e:.1f} mm)" for a, b, t, e in res))
    m = make_mapper(kin, q0)
    q = run(m, kin, [0.0, math.radians(70)], gap=0.015, steps=150)
    check("손가락을 1.5 cm 로 붙인 채 돌려도 집게가 돎 (손바닥 방식은 5 cm 아래에서 안 돌았음)",
          abs(math.degrees(spin_of(kin.fk(q)[1], R0)) - 70) < 3, f"{math.degrees(spin_of(kin.fk(q)[1], R0)):+.1f}°")
    m = make_mapper(kin, q0)
    q = run(m, kin, [0.0, math.radians(60)], steps=150)
    q = run(m, kin, [math.radians(60)], steps=150)
    still = math.degrees(spin_of(kin.fk(q)[1], R0))
    check("돌린 채 가만히 있으면 그대로", abs(still - 60) < 3, f"{still:+.1f}°")
    # 끝을 넘겨 계속 돌림: 0 → 250° 를 조금씩. 6번 관절 끝에서 멈추고, 반대쪽 끝으로 넘어가지 않아야 한다
    m = make_mapper(kin, q0)
    tws = list(np.radians(np.arange(0, 251, 5)))
    q6, jumps = [], 0
    for tw in tws:
        q = run(m, kin, [tw], steps=8)
        q6.append(math.degrees(q[5]))
    d6 = np.diff(q6)
    jumps = int(np.sum(np.abs(d6) > 20))
    mono = bool(np.all(np.sign(d6[np.abs(d6) > 0.05]) == np.sign(d6[np.abs(d6) > 0.05][0]))) if np.any(np.abs(d6) > 0.05) else False
    check("손목을 250° 까지 계속 돌림: 6번 관절이 한쪽으로만 가다 끝에서 멈춤 (반대쪽으로 휙 넘어가지 않음)",
          jumps == 0 and mono and 100 <= max(abs(v) for v in q6) <= 121,
          f"6번 관절 {q6[0]:+.0f} → {q6[-1]:+.0f}°, 한 번에 20° 넘게 바뀜 {jumps}번")
    m = make_mapper(kin, q0)
    m.orient = "palm"
    q = run(m, kin, [0.0, math.radians(60)], steps=150)
    check("orient=palm (11/23 손바닥 방식) 은 손목 돌림 값을 안 씀", abs(math.degrees(spin_of(kin.fk(q)[1], R0))) < 3,
          f"{math.degrees(spin_of(kin.fk(q)[1], R0)):+.1f}°")


def main():
    check_math()
    check_hand()
    check_mapping()
    bad = [n for n, ok in CHECKS if not ok]
    print()
    print("결과: " + ("모두 통과" if not bad else f"실패 {len(bad)}개: " + ", ".join(bad)) + f" ({len(CHECKS)}개)")


if __name__ == "__main__":
    main()
