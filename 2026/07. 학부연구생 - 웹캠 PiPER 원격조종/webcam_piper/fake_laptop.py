"""가짜 노트북: 사람 손 없이 robot_server.py 에 손 측정 패킷을 보낸다 (2026-11-30, 시뮬 확인용).

11/30 실물 PiPER 를 석사형이 가져가서, 웹캠 조종 → 연구실 PC → 팔 길을 시뮬 팔(--robot sim)로 확인한다.
노트북 teleop.py --send 와 같은 패킷(hand, follow, rec, grip, yawf, sq, home, disc …)을 net.Link 로 보낸다.

두 가지:
  --replay data/20261116_171538/ep_000.npz   실제로 녹화한 사람 손 (집기점·돌림·손가락 사이)을 녹화된 박자 그대로 다시 보냄
  --script cube --episodes 3                 각본 손: 정육면체 위 → 내려가 쥐기 → 들기 → 판 위 → 놓기 → 들기 → B (처음 자세)
                                              정육면체·판 자리는 서버 답장(sim)에서 읽는다 (--robot sim 일 때만)

사람 손 좌표는 SPACE 순간 손 자리를 기준으로 움직인 만큼만 쓰이므로 (서버 --start keep), 각본 손은
  손 = 기준 손 + (로봇 목표 − SPACE 때 집게 끝)  으로 만든다 (gain 1). 손 돌림 0 = 정육면체 면과 나란히 쥠.

  ~/smolVLA/.venv/bin/python webcam_piper/robot_server.py --robot sim --headless --sim-new-layout --out /tmp/x &
  ~/smolVLA/.venv/bin/python webcam_piper/fake_laptop.py --script cube --episodes 3
"""
import argparse
import glob
import json
import os
import time

import numpy as np

from net import Link

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE_Z = 0.90


class Laptop:
    def __init__(self, target, hz=30.0, sq=0.025):
        self.link = Link(target)
        self.hz = hz
        self.sq = sq
        self.home_n = 0
        self.disc_n = 0
        self.follow = 0
        self.rec = 0
        self.st = None

    def send(self, hand=None):
        self.link.send(hand=hand, follow=self.follow, rec=self.rec, grip=1, yawf=1, sq=self.sq, ygm=0.05,
                       ypref=-1.047, disc=self.disc_n, home=self.home_n, bye=0, gm=0, src=2 if hand else 0)
        st = self.link.poll()
        if st:
            self.st = st
        return st

    def idle(self, seconds, hand=None):
        t_end = time.monotonic() + seconds
        while time.monotonic() < t_end:
            self.send(hand)
            time.sleep(1.0 / self.hz)

    def wait_for(self, cond, timeout=10.0, hand=None):
        t_end = time.monotonic() + timeout
        while time.monotonic() < t_end:
            self.send(hand)
            if self.st and cond(self.st):
                return True
            time.sleep(1.0 / self.hz)
        return False

    def bye(self):
        for _ in range(3):
            self.link.send(hand=None, follow=0, rec=0, bye=1, home=self.home_n, disc=self.disc_n)
            time.sleep(0.05)
        self.link.close()


def track_error(z):
    """따라가는 동안 집게 끝 목표(mapper.cur)와 팔이 실제로 간 집게 끝 (관절 → 순기구학) 사이 (mm)."""
    from piper_kin import PiperKin
    kin = PiperKin()
    f = z["follow"].astype(bool)
    if not f.any():
        return {}
    tips = np.array([kin.fk(q)[0] for q in z["q"][f]])
    e = np.linalg.norm(tips - z["target"][f], axis=1) * 1000
    return {"track_err_mm_median": round(float(np.median(e)), 1), "track_err_mm_p95": round(float(np.percentile(e, 95)), 1)}


def hand_pkt(p, yaw, gap):
    return [round(float(v), 4) for v in (*p, yaw, gap)]


def go_home(lt):
    """B 를 한 번 누르고 처음 자세에 닿을 때까지."""
    lt.follow = 0
    lt.home_n += 1
    lt.idle(0.3)
    ok = lt.wait_for(lambda s: not s.get("homing"), timeout=20.0)
    lt.idle(0.3)
    return ok


def run_script(lt, a):
    ok = lt.wait_for(lambda s: "sim" in s, timeout=10.0)
    if not ok:
        raise SystemExit("서버 답장에 sim 자리가 없음 — robot_server.py --robot sim 으로 켰나요?")
    results = []
    for ep in range(a.episodes):
        go_home(lt)
        lt.rec = 1                                        # 기록 시작 (서버 --sim-new-layout 이면 여기서 새 자리)
        lt.idle(0.5)
        cx, cy, px, py = lt.st["sim"]
        tip0 = np.array(lt.st["tgt"], float)
        anchor = np.array([0.0, 0.0, 0.05])
        up = TABLE_Z + a.up
        wps = [  # (로봇 목표 xyz, 손가락 사이 gap, 머무는 시간)
            ((cx, cy, up), 0.095, 0.3),
            ((cx, cy, TABLE_Z + a.grasp_z), 0.095, 0.3),
            ((cx, cy, TABLE_Z + a.grasp_z), 0.0, 0.8),
            ((cx, cy, up), 0.0, 0.2),
            ((px, py, up), 0.0, 0.2),
            ((px, py, TABLE_Z + a.place_z), 0.0, 0.3),
            ((px, py, TABLE_Z + a.place_z), 0.095, 0.6),
            ((px, py, up), 0.095, 0.3),
        ]
        gap = 0.06
        cur = tip0.copy()
        lt.follow = 1
        lt.idle(0.3, hand_pkt(anchor, 0.0, gap))         # SPACE: 이 손 = 지금 집게 끝
        for goal, g, dwell in wps:
            goal = np.asarray(goal, float)
            d = np.linalg.norm(goal - cur)
            n = max(1, int(d / a.speed * lt.hz))
            for i in range(1, n + 1):
                p = cur + (goal - cur) * i / n
                lt.send(hand_pkt(anchor + (p - tip0), 0.0, gap))
                time.sleep(1.0 / lt.hz)
            cur = goal
            gap = g
            lt.idle(dwell, hand_pkt(anchor + (cur - tip0), 0.0, gap))
        lt.idle(0.5, hand_pkt(anchor + (cur - tip0), 0.0, gap))
        lt.follow = 0
        lt.idle(0.3)
        n_before = lt.st.get("eps", 0)
        lt.rec = 0
        lt.wait_for(lambda s: s.get("eps", 0) > n_before, timeout=5.0)
        r = {"ep": ep, "cube": [cx, cy], "pad": [px, py]}
        if a.out:
            eps = sorted(glob.glob(os.path.join(a.out, "*", "ep_*.npz")), key=os.path.getmtime)
            if eps:
                z = np.load(eps[-1], allow_pickle=True)
                r.update(file=eps[-1], frames=int(len(z["t"])), lifted=bool(np.any(z["sim_lifted"])),
                         on_pad_end=bool(z["sim_on_pad"][-1]), blocked=int(np.sum(z["blocked"])),
                         cube_end=np.round(z["sim_cube"][-1][:3], 3).tolist(), **track_error(z))
        print(json.dumps(r, ensure_ascii=False), flush=True)
        results.append(r)
    go_home(lt)
    return results


def run_replay(lt, a):
    z = np.load(a.replay, allow_pickle=True)
    t, hand, yaw, gap = z["t"], z["hand"], z["hand_yaw"], z["hand_gap"]
    fol = z["follow"].astype(bool) if "follow" in z and not a.follow_all else np.ones(len(t), bool)
    lt.wait_for(lambda s: True, timeout=5.0)
    go_home(lt)
    lt.rec = 1
    lt.idle(0.3)
    t0, w0 = float(t[0]), time.monotonic()
    sent = 0
    for i in range(len(t)):
        while time.monotonic() - w0 < (float(t[i]) - t0) / a.rate:
            time.sleep(0.001)
        ok = np.all(np.isfinite(hand[i])) and np.isfinite(yaw[i]) and np.isfinite(gap[i])
        lt.follow = int(fol[i])
        if i % max(1, int(round(len(t) / max(1.0, float(t[-1] - t0)) / lt.hz))) == 0:   # 녹화 박자가 빨라도 30 Hz 로
            lt.send(hand_pkt(hand[i], yaw[i], gap[i]) if ok else None)
            sent += 1
    lt.follow = 0
    lt.idle(0.3)
    n_before = lt.st.get("eps", 0) if lt.st else 0
    lt.rec = 0
    lt.wait_for(lambda s: s.get("eps", 0) > n_before, timeout=5.0)
    print(json.dumps({"replay": a.replay, "packets": sent, "seconds": round(float(t[-1] - t0) / a.rate, 1),
                      "follow_frac": round(float(fol.mean()), 2)}, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="127.0.0.1:5005")
    ap.add_argument("--replay", default=None, help="녹화된 ep_XXX.npz (hand, hand_yaw, hand_gap, t, follow)")
    ap.add_argument("--follow-all", action="store_true", help="녹화 때 따라가기가 꺼져 있던 구간도 따라가게")
    ap.add_argument("--rate", type=float, default=1.0, help="재생 빠르기 배수")
    ap.add_argument("--script", choices=["cube"], default=None)
    ap.add_argument("--episodes", type=int, default=1)
    ap.add_argument("--speed", type=float, default=0.12, help="각본 손 빠르기 (m/s)")
    ap.add_argument("--up", type=float, default=0.08, help="옮길 때 높이 (책상 위 m)")
    ap.add_argument("--grasp-z", type=float, default=0.02, help="쥘 때 집게 끝 높이 (책상 위 m)")
    ap.add_argument("--place-z", type=float, default=0.035, help="놓을 때 집게 끝 높이 (책상 위 m)")
    ap.add_argument("--out", default=None, help="서버 --out 폴더 (주면 에피소드마다 결과를 읽어 보여 줌)")
    a = ap.parse_args()
    lt = Laptop(a.target)
    try:
        if a.replay:
            run_replay(lt, a)
        elif a.script:
            run_script(lt, a)
        else:
            raise SystemExit("--replay 나 --script 중 하나")
    finally:
        lt.bye()


if __name__ == "__main__":
    main()
