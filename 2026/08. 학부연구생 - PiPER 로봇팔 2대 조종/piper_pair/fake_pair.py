"""가짜 두 손: 사람 손 없이 시뮬 PiPER 두 대를 움직여 본다 (2026-12-01, 팔 2대 시험용).

teleop_pair.py 와 똑같은 신호(팔마다 손 위치·돌림·손가락 사이, SPACE·R·B)를 두 팔에 보낸다. 시뮬 쪽(pair_server.py)은 저절로 켠다.
  --script cubes   두 팔이 동시에 자기 쪽 정육면체를 집어 자기 쪽 판에 놓기
  --script bar     두 팔로 긴 막대 양 끝을 잡아 같이 들어 판 위에 놓기
  --script cross   두 손을 가운데로 모아 서로 엇갈리게: 두 팔이 닿지 않고 멈추는지 (부딪힘 막기 시험)
  --script home    가운데에서 만난 채로 B 를 눌러 두 팔이 처음 자세로 돌아가는지
  --replay data/20261116_171538/ep_000.npz   녹화한 오른손을 오른팔에, 좌우로 뒤집어 왼팔에
  --twist          12/16 손 돌림을 '손목 돌림'(om=twist, tw) 으로 보냄: 집게를 똑바로 아래로 세우고 손목 돌린 만큼 돌림 (teleop_pair 기본)
  webcam_piper/.venv/bin/python webcam_piper/fake_pair.py --script cubes --episodes 3 --viewer
"""
import argparse
import glob
import json
import math
import os
import subprocess
import sys
import time

import numpy as np

from net import Link
from pair_server import PORTS, SIDES

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_Z = 0.90
ANCHOR = np.array([0.0, 0.0, 0.05])
SIGN = {"left": 1.0, "right": -1.0}


class Hands:
    def __init__(self, links, hz=25.0, sq=0.025, twist=False):
        self.links, self.hz, self.sq, self.twist = links, hz, sq, twist
        self.home_n = self.disc_n = self.rec = 0
        self.follow = {s: 0 for s in SIDES}
        self.st = {s: None for s in SIDES}

    def send(self, hands=None, bye=0):
        hands = hands or {}
        for s in SIDES:
            h = hands.get(s)
            tw = {}
            if self.twist:                                  # 12/16 손 돌림 yaw → 손목 돌림 (세계 yaw +a = 손 길이 축 둘레 −a)
                tw = {"om": "twist", "tw": (None if not h else round(-float(h[3]), 4))}
            self.links[s].send(hand=h, follow=self.follow[s], rec=self.rec, grip=1, yawf=1, sq=self.sq, ygm=0.05,
                               ypref=(-1.047 if s == "right" else 1.047), disc=self.disc_n, home=self.home_n, bye=bye, gm=0,
                               src=2 if h else 0, **tw)
            st = self.links[s].poll()
            if st:
                self.st[s] = st

    def idle(self, sec, hands=None):
        t = time.monotonic() + sec
        while time.monotonic() < t:
            self.send(hands)
            time.sleep(1 / self.hz)

    def wait(self, cond, timeout=10.0, hands=None):
        t = time.monotonic() + timeout
        while time.monotonic() < t:
            self.send(hands)
            if all(self.st.values()) and cond(self.st):
                return True
            time.sleep(1 / self.hz)
        return False

    def bye(self):
        self.rec = 0
        for _ in range(4):
            self.send(bye=1)
            time.sleep(0.05)


def pkt(p, yaw, gap):
    return [round(float(v), 4) for v in (*p, yaw, gap)]


def spawn(a, scene):
    cmd = [sys.executable, "-u", os.path.join(HERE, "pair_server.py"), "--robot", a.robot, "--scene", scene, "--sim-seed", str(a.seed),
           "--out", a.out, "--parent", str(os.getpid()), "--arm-args", a.arm_args] + (["--sim-viewer"] if a.viewer else []) \
        + (["--no-cams"] if a.no_cams else []) + (["--sim-new-layout"] if a.script in ("cubes", "bar") else []) \
        + (["--no-guard"] if a.no_guard else [])
    return subprocess.Popen(cmd, cwd=HERE)


def go_home(h):
    h.follow = {s: 0 for s in SIDES}
    h.home_n += 1
    h.idle(0.3)
    ok = h.wait(lambda st: not any(st[s].get("homing") for s in SIDES), timeout=25.0)
    h.idle(0.3)
    return ok


def run_wps(h, wps, gap_y, tip0, start_gap=0.06, speed=0.12, yaw0=0.0, on_step=None):
    """wps: [({side: (세계 x, y, z)}, {side: 손가락 사이}, {side: 손 돌림}, 머무는 시간)]. 두 손을 같은 시간에 걸쳐 곧게 옮긴다."""
    cur = {s: np.asarray(tip0[s], float).copy() for s in SIDES}
    gap = {s: start_gap for s in SIDES}
    yaw = {s: yaw0 for s in SIDES}

    def hands():
        return {s: pkt(ANCHOR + (cur[s] - tip0[s]), yaw[s], gap[s]) for s in SIDES}
    h.follow = {s: 1 for s in SIDES}
    h.idle(0.4, hands())
    for goal, g, yw, dwell in wps:
        start = {s: cur[s].copy() for s in SIDES}
        y_start = dict(yaw)
        goal = {s: np.asarray(goal[s], float) - np.array([0, SIGN[s] * gap_y / 2, 0]) for s in SIDES}   # 세계 → 팔 밑동 좌표
        d = max(np.linalg.norm(goal[s] - start[s]) for s in SIDES)
        dy = max(abs(yw[s] - y_start[s]) for s in SIDES)
        n = max(1, int(max(d / speed, dy / 1.0) * h.hz))
        for i in range(1, n + 1):
            for s in SIDES:
                cur[s] = start[s] + (goal[s] - start[s]) * i / n
                yaw[s] = y_start[s] + (yw[s] - y_start[s]) * i / n
            h.send(hands())
            if on_step:
                on_step(h)
            time.sleep(1 / h.hz)
        gap = dict(g)
        h.idle(dwell, hands())
        if on_step:
            on_step(h)
    h.idle(0.4, hands())
    h.follow = {s: 0 for s in SIDES}
    h.idle(0.3)


def newest(out):
    eps = sorted(glob.glob(os.path.join(out, "*", "ep_*.npz")), key=os.path.getmtime)
    return eps[-1] if eps else None


def both(v):
    return {s: v for s in SIDES}


def track_err(z, p):
    from piper_kin import PiperKin
    kin = PiperKin()
    f = z[p + "follow"].astype(bool)
    tips = np.array([kin.fk(q)[0] for q in z[p + "q"][f]])
    e = np.linalg.norm(tips - z[p + "target"][f], axis=1) * 1000
    return [round(float(np.median(e)), 1), round(float(np.percentile(e, 95)), 1)]


def script_cubes(h, a):
    out = []
    for ep in range(a.episodes):
        go_home(h)
        h.rec = 1
        h.idle(0.6)
        st = h.st["left"]
        lay, gy = st["layout"], st["gap"]
        tip0 = {s: np.array(h.st[s]["tgt"], float) for s in SIDES}
        C = {s: lay[f"cube_{s}"] for s in SIDES}
        P = {s: lay[f"pad_{s}"] for s in SIDES}
        up, gz, pz = TABLE_Z + 0.08, TABLE_Z + 0.02, TABLE_Z + 0.035
        at = lambda d, z: {s: (*d[s], z) for s in SIDES}     # noqa: E731
        wps = [(at(C, up), both(0.095), both(0.0), 0.3), (at(C, gz), both(0.095), both(0.0), 0.3), (at(C, gz), both(0.0), both(0.0), 0.8),
               (at(C, up), both(0.0), both(0.0), 0.2), (at(P, up), both(0.0), both(0.0), 0.2), (at(P, pz), both(0.0), both(0.0), 0.3),
               (at(P, pz), both(0.095), both(0.0), 0.6), (at(P, up), both(0.095), both(0.0), 0.4)]
        run_wps(h, wps, gy, tip0, speed=a.speed)
        n0 = h.st["left"].get("eps", 0)
        h.rec = 0
        h.wait(lambda st: st["left"].get("eps", 0) > n0, timeout=5)
        f = newest(a.out)
        z = np.load(f, allow_pickle=True)
        r = {"ep": ep, "frames": int(len(z["t"])), "hz": round(len(z["t"]) / float(z["t"][-1] - z["t"][0]), 1),
             "dt_pair_ms_max": round(float(np.abs(z["dt_pair"]).max() * 1000), 1),
             **{f"{s}_lifted": bool(z[f"sim_cube_{s}_lifted"].any()) for s in SIDES},
             **{f"{s}_on_pad": bool(z[f"sim_cube_{s}_on_pad"][-1]) for s in SIDES},
             "track_mm_left": track_err(z, "l_"), "track_mm_right": track_err(z, "r_"),
             "blocked": int(z["l_blocked"].sum() + z["r_blocked"].sum()), "arm_contact": h.st["left"].get("arm_contact"), "file": f}
        r["ok"] = all(r[f"{s}_lifted"] and r[f"{s}_on_pad"] for s in SIDES)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        out.append(r)
    go_home(h)
    return out


def script_bar(h, a):
    out = []
    half = 0.14                                             # 막대 가운데에서 잡는 곳까지 (m)
    for ep in range(a.episodes):
        go_home(h)
        h.rec = 1
        h.idle(0.6)
        st = h.st["left"]
        lay, gy = st["layout"], st["gap"]
        tip0 = {s: np.array(h.st[s]["tgt"], float) for s in SIDES}
        bx, by = lay["bar"]
        px, py = lay["pad_bar"]
        at = lambda x, y, z: {s: (x, y + SIGN[s] * half, z) for s in SIDES}     # noqa: E731
        up, gz, pz = TABLE_Z + 0.10, TABLE_Z + 0.02, TABLE_Z + 0.03
        r_ = math.radians(a.bar_turn)
        yw = {"left": r_, "right": -r_}                                          # 집게가 앞뒤(x)로 닫히게 손을 90° 돌림 (왼손·오른손 반대쪽)
        wps = [(at(bx, by, up), both(0.095), yw, 0.3), (at(bx, by, gz), both(0.095), yw, 0.4), (at(bx, by, gz), both(0.0), yw, 0.9),
               (at(bx, by, up), both(0.0), yw, 0.5), (at(px, py, up), both(0.0), yw, 0.4), (at(px, py, pz), both(0.0), yw, 0.4),
               (at(px, py, pz), both(0.095), yw, 0.7), (at(px, py, up), both(0.095), yw, 0.4)]
        run_wps(h, wps, gy, tip0, speed=a.speed)
        n0 = h.st["left"].get("eps", 0)
        h.rec = 0
        h.wait(lambda st: st["left"].get("eps", 0) > n0, timeout=5)
        z = np.load(newest(a.out), allow_pickle=True)
        q = z["sim_bar"][:, 3:7]
        tilt = np.degrees(np.arcsin(np.clip(np.abs(2 * (q[:, 2] * q[:, 3] + q[:, 0] * q[:, 1])), 0, 1)))
        L = z["sim_bar_lifted"].astype(bool)
        r = {"ep": ep, "frames": int(len(z["t"])), "lifted": bool(L.any()), "on_pad": bool(z["sim_bar_on_pad"][-1]),
             "tilt_deg_max_lifted": round(float(tilt[L].max()), 1) if L.any() else None,
             "track_mm_left": track_err(z, "l_"), "track_mm_right": track_err(z, "r_"),
             "blocked": int(z["l_blocked"].sum() + z["r_blocked"].sum()), "arm_contact": h.st["left"].get("arm_contact")}
        r["ok"] = r["lifted"] and r["on_pad"]
        print(json.dumps(r, ensure_ascii=False), flush=True)
        out.append(r)
    go_home(h)
    return out


def script_cross(h, a):
    """두 손을 서로 상대 쪽으로 20 cm 넘게 넘긴다 (높이 여러 번). 두 팔은 닿지 않고 멈춰야 하고, 되돌리면 다시 따라와야 한다."""
    out = []
    for ep, (z_, x) in enumerate([(0.06, 0.28), (0.12, 0.33), (0.10, 0.22), (0.20, 0.30)][:max(1, a.episodes)]):
        go_home(h)
        h.rec = 1
        h.idle(0.4)
        gy = h.st["left"]["gap"]
        tip0 = {s: np.array(h.st[s]["tgt"], float) for s in SIDES}
        mind = []

        def on_step(hh):
            d = hh.st["left"].get("dist")
            if d is not None:
                mind.append(d)
        c = TABLE_Z + z_
        near = {s: (x, SIGN[s] * 0.25, c) for s in SIDES}
        over = {s: (x, -SIGN[s] * 0.20, c) for s in SIDES}                       # 서로 상대 쪽 20 cm 까지
        run_wps(h, [(near, both(0.06), both(0.0), 0.3), (over, both(0.06), both(0.0), 1.0), (near, both(0.06), both(0.0), 1.5)],
                gy, tip0, speed=a.speed * 2, on_step=on_step)
        b0 = h.st["left"].get("blocks", 0)
        n0 = h.st["left"].get("eps", 0)
        h.rec = 0
        h.wait(lambda st: st["left"].get("eps", 0) > n0, timeout=5)
        z = np.load(newest(a.out), allow_pickle=True)
        from piper_kin import PiperKin
        kin = PiperKin()
        end = {s: kin.fk(z[p + "q"][-1])[0] + np.array([0, SIGN[s] * gy / 2, 0]) for s, p in (("left", "l_"), ("right", "r_"))}
        dq = max(float(np.abs(np.diff(z[p + "q_cmd"], axis=0)).max()) for p in ("l_", "r_"))
        r = {"ep": ep, "min_dist_cm": round(min(mind) * 100, 1), "blocks": b0, "arm_contact": h.st["left"].get("arm_contact"),
             "back_err_cm": {s: round(float(np.linalg.norm(end[s] - np.array(near[s]))) * 100, 1) for s in SIDES},
             "max_joint_step_deg": round(math.degrees(dq), 2)}
        r["ok"] = not r["arm_contact"] and max(r["back_err_cm"].values()) < 3.0
        print(json.dumps(r, ensure_ascii=False), flush=True)
        out.append(r)
    go_home(h)
    return out


def script_home(h, a):
    """가운데에서 가까이 만난 채 (한 손은 앞, 한 손은 조금 뒤) B → 두 팔이 닿지 않고 처음 자세로."""
    out = []
    for ep in range(a.episodes):
        go_home(h)
        gy = h.st["left"]["gap"]
        tip0 = {s: np.array(h.st[s]["tgt"], float) for s in SIDES}
        x = 0.24 + 0.05 * ep
        mid = {s: (x + 0.04 * SIGN[s], -SIGN[s] * 0.02 * ep, TABLE_Z + 0.08) for s in SIDES}
        run_wps(h, [(mid, both(0.06), both(0.0), 0.8)], gy, tip0, speed=a.speed * 1.5)
        d_mid = h.st["left"].get("dist")
        ok = go_home(h)
        from piper_kin import PiperKin
        kin = PiperKin()
        q = {s: np.array(h.st[s]["q"]) for s in SIDES}
        tips = {s: kin.fk(q[s])[0] for s in SIDES}
        r = {"ep": ep, "dist_mid_cm": None if d_mid is None else round(d_mid * 100, 1), "homed": ok,
             "home_err_mm": {s: round(float(np.linalg.norm(tips[s] - tip0[s])) * 1000, 1) for s in SIDES},
             "arm_contact": h.st["left"].get("arm_contact")}
        r["ok"] = ok and max(r["home_err_mm"].values()) < 10 and not r["arm_contact"]
        print(json.dumps(r, ensure_ascii=False), flush=True)
        out.append(r)
    return out


def run_replay(h, a):
    z = np.load(a.replay, allow_pickle=True)
    t, hand, yaw, gap = z["t"], z["hand"], z["hand_yaw"], z["hand_gap"]
    go_home(h)
    h.rec = 1
    h.idle(0.3)
    h.follow = {s: 1 for s in SIDES}
    t0, w0, next_send, n = float(t[0]), time.monotonic(), 0.0, 0
    for i in range(len(t)):
        rel = float(t[i]) - t0
        if rel < next_send:
            continue
        next_send = rel + 1 / h.hz
        while time.monotonic() - w0 < rel:
            time.sleep(0.001)
        ok = np.all(np.isfinite(hand[i])) and np.isfinite(yaw[i]) and np.isfinite(gap[i])
        if ok:
            p = hand[i].astype(float)
            m = p * np.array([1, -1, 1])                     # 좌우로 뒤집은 왼손
            h.send({"right": pkt(p, yaw[i], gap[i]), "left": pkt(m, -yaw[i], gap[i])})
        else:
            h.send(None)
        n += 1
    h.follow = {s: 0 for s in SIDES}
    h.idle(0.3)
    n0 = h.st["left"].get("eps", 0)
    h.rec = 0
    h.wait(lambda st: st["left"].get("eps", 0) > n0, timeout=5)
    f = newest(a.out)
    zz = np.load(f, allow_pickle=True)
    print(json.dumps({"replay": a.replay, "packets": n, "sec": round(float(t[-1] - t0), 1), "frames": int(len(zz["t"])),
                      "track_mm_left": track_err(zz, "l_"), "track_mm_right": track_err(zz, "r_"),
                      "blocked": [int(zz["l_blocked"].sum()), int(zz["r_blocked"].sum())],
                      "arm_contact": h.st["left"].get("arm_contact"), "blocks": h.st["left"].get("blocks")}, ensure_ascii=False))
    go_home(h)
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", choices=["cubes", "bar", "cross", "home"], default=None)
    ap.add_argument("--replay", default=None)
    ap.add_argument("--episodes", type=int, default=1)
    ap.add_argument("--robot", choices=["sim", "preview"], default="sim")
    ap.add_argument("--viewer", action="store_true")
    ap.add_argument("--no-cams", action="store_true")
    ap.add_argument("--no-guard", action="store_true", help="부딪힘 막기 끔 (막기가 없을 때 정말 부딪히는지 비교용)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--speed", type=float, default=0.12)
    ap.add_argument("--arm-args", default="--lift 0")
    ap.add_argument("--out", default=os.path.join(HERE, "data", "fake_pair"))
    ap.add_argument("--twist", action="store_true", help="손 돌림을 손목 돌림(om=twist)으로 보냄 (12/16)")
    ap.add_argument("--bar-turn", type=float, default=90.0, help=argparse.SUPPRESS)   # 비교용: 0 이면 손을 안 돌리고 막대를 잡음
    a = ap.parse_args()
    scene = "bar" if a.script == "bar" else "cubes"
    proc = spawn(a, scene)
    links = {s: Link(f"127.0.0.1:{PORTS[s]}") for s in SIDES}
    h = Hands(links, twist=a.twist)
    res = []
    try:
        if not h.wait(lambda st: True, timeout=30.0):
            raise SystemExit("시뮬 쪽이 답하지 않음")
        h.idle(0.5)
        if a.replay:
            res = run_replay(h, a)
        else:
            res = {"cubes": script_cubes, "bar": script_bar, "cross": script_cross, "home": script_home}[a.script](h, a)
    finally:
        h.bye()
        for lk in links.values():
            lk.close()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.terminate()
    if res:
        print(f"[결과] {sum(r['ok'] for r in res)}/{len(res)} 통과")


if __name__ == "__main__":
    main()
