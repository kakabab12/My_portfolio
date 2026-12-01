"""두 팔이 서로 부딪히지 않게 (2026-12-01, 팔 2대). numpy 만 쓴다 (실물 쪽 파이썬에는 mujoco 가 없음).

팔마다 캡슐 12개(kin/pair_capsules.json, make_pair_capsules.py 가 로봇 모델에서 뽑음)로 보고 두 팔 사이 가장 가까운 거리를 잰다.
캡슐 반지름에는 보이는 모양이 캡슐 밖으로 나온 만큼(pad)을 더해서, 잰 거리는 실제보다 작다 (안전한 쪽).

규칙
  - 다음 관절 목표로 갔을 때 거리가 stop(m) 보다 작고, 지금보다 더 가까워지면 그 박자는 움직이지 않는다 (멀어지는 움직임은 언제나 됨).
  - stop ~ slow 사이에서 가까워지는 움직임은 느리게 한다 (거리에 비례해 한 박자에 가는 양을 줄임).
  - 상대 팔은 '마지막으로 보낸 관절 목표' 로 본다 (실제 관절보다 앞서 있으므로). 두 팔이 같은 순간에 움직여도 한 박자(10 ms)만큼만 늦게 안다.
좌표: 팔마다 자기 밑동 좌표(piper_kin). 세계 좌표는 왼팔 밑동 (0, +gap/2), 오른팔 밑동 (0, −gap/2), 둘 다 앞(x)을 본다.
"""
import json
import os
import threading

import numpy as np

from piper_kin import LINKS, PiperKin, _axis_angle

HERE = os.path.dirname(os.path.abspath(__file__))
CAPS_FILE = os.path.join(HERE, "kin", "pair_capsules.json")
SIDES = ("left", "right")


class ArmCapsules:
    """팔 하나: 관절 → 캡슐 끝점들 (세계 좌표), 반지름."""

    def __init__(self, kin=None, base=(0.0, 0.0, 0.0)):
        self.kin = kin or PiperKin()
        with open(CAPS_FILE, encoding="utf-8") as f:
            caps = json.load(f)["capsules"]
        self.names = [c["name"] for c in caps]
        self.link = np.array([LINKS.index(c["link"]) for c in caps])
        self.a = np.array([c["a"] for c in caps])
        self.b = np.array([c["b"] for c in caps])
        self.r = np.array([c["r"] + c.get("pad", 0.0) for c in caps])
        self.base = np.asarray(base, np.float64)

    def frames(self, q):
        """마디마다 (회전 7×3×3, 위치 7×3) — piper_kin._forward 와 같은 계산에 회전까지."""
        p, R = np.zeros(3), np.eye(3)
        Rs, ps = np.empty((len(LINKS), 3, 3)), np.empty((len(LINKS), 3))
        for name, pos, rot, jn, axis, _ in self.kin.steps:
            p = p + R @ pos
            R = R @ rot
            if jn:
                R = R @ _axis_angle(axis, q[self.kin.jidx[jn]])
            if name in LINKS:
                i = LINKS.index(name)
                Rs[i], ps[i] = R, p
        return Rs, ps + self.base

    def segments(self, q):
        Rs, ps = self.frames(np.asarray(q, np.float64))
        Rl, pl = Rs[self.link], ps[self.link]
        return pl + np.einsum("nij,nj->ni", Rl, self.a), pl + np.einsum("nij,nj->ni", Rl, self.b)


def seg_dist(a0, b0, a1, b1):
    """선분들 (N×3) 과 선분들 (M×3) 사이 거리 N×M (모든 짝). 표준 최근접 선분 계산을 한꺼번에."""
    d1 = (b0 - a0)[:, None, :]
    d2 = (b1 - a1)[None, :, :]
    r = a0[:, None, :] - a1[None, :, :]
    a = np.sum(d1 * d1, -1)
    e = np.sum(d2 * d2, -1)
    f = np.sum(d2 * r, -1)
    c = np.sum(d1 * r, -1)
    b = np.sum(d1 * d2, -1)
    den = a * e - b * b
    eps = 1e-12
    s = np.where(den > eps, np.clip((b * f - c * e) / np.maximum(den, eps), 0, 1), 0.0)
    t = (b * s + f) / np.maximum(e, eps)
    t0 = np.clip(t, 0, 1)
    s = np.where(t != t0, np.clip((b * t0 - c) / np.maximum(a, eps), 0, 1), s)
    diff = r + s[..., None] * d1 - t0[..., None] * d2
    return np.sqrt(np.sum(diff * diff, -1))


class PairGuard:
    """두 팔의 '마지막 관절 목표' 를 들고 있다가, 다음 목표가 괜찮은지 답한다."""

    def __init__(self, gap=0.5, stop=0.02, slow=0.08, kin=None):
        kin = kin or PiperKin()
        self.gap, self.stop, self.slow = float(gap), float(stop), float(slow)
        self.base = {"left": np.array([0.0, gap / 2, 0.0]), "right": np.array([0.0, -gap / 2, 0.0])}
        self.caps = {s: ArmCapsules(kin, self.base[s]) for s in SIDES}
        self.lock = threading.Lock()
        self.q = {"left": None, "right": None}
        self.seg = {"left": None, "right": None}
        self.dist = float("inf")               # 지금 목표끼리 거리 (m)
        self.pair = ("", "")                   # 가장 가까운 두 마디 이름
        self.blocks = 0                        # 막은 박자 수
        self._rr = self.caps["left"].r[:, None] + self.caps["right"].r[None, :]

    def set(self, side, q):
        """팔이 실제로 있는(또는 방금 보낸) 관절."""
        q = np.asarray(q, np.float64).copy()
        seg = self.caps[side].segments(q)
        with self.lock:
            self.q[side], self.seg[side] = q, seg
            self._update()

    def _between(self, side, seg, other):
        L, R = (seg, other) if side == "left" else (other, seg)
        return seg_dist(L[0], L[1], R[0], R[1]) - self._rr

    def _update(self):
        if self.seg["left"] is None or self.seg["right"] is None:
            return
        D = self._between("left", self.seg["left"], self.seg["right"])
        i = int(np.argmin(D))
        n = D.shape[1]
        self.dist = float(D.flat[i])
        self.pair = (self.caps["left"].names[i // n], self.caps["right"].names[i % n])

    def distance(self, q_left, q_right):
        return float(self._between("left", self.caps["left"].segments(q_left), self.caps["right"].segments(q_right)).min())

    def limit(self, side, q_now, q_new):
        """q_now → q_new 를 얼마나 허락하나 (0~1). 0 이면 이 박자는 움직이지 않음. 허락한 만큼은 부른 쪽이 set 으로 알린다."""
        other = "right" if side == "left" else "left"
        with self.lock:
            seg_o = self.seg[other]
        if seg_o is None:
            return 1.0
        caps = self.caps[side]
        d_new = float(self._between(side, caps.segments(q_new), seg_o).min())
        if d_new >= self.slow:
            return 1.0
        d_now = float(self._between(side, caps.segments(q_now), seg_o).min())
        if d_new >= d_now - 1e-6:                          # 멀어지거나 그대로
            return 1.0
        if d_new <= self.stop:
            self.blocks += 1
            return 0.0
        return float(np.clip((d_new - self.stop) / (self.slow - self.stop), 0.1, 1.0))

    def path_min(self, side, q0, q1, n=30):
        """q0 → q1 곧은 길에서 상대 팔(지금 자리)과 가장 가까운 거리."""
        other = "right" if side == "left" else "left"
        with self.lock:
            seg_o = self.seg[other]
        if seg_o is None:
            return float("inf")
        q0, q1 = np.asarray(q0, float), np.asarray(q1, float)
        return min(float(self._between(side, self.caps[side].segments(q0 + (q1 - q0) * s), seg_o).min())
                   for s in np.linspace(0, 1, n))


class SideGuard:
    """Mapper·robot_server 가 쓰는 한쪽 팔 몫 (pair_guard.PairGuard 를 감쌈)."""

    def __init__(self, pair, side):
        self.pair, self.side = pair, side

    def limit(self, q_now, q_new):
        return self.pair.limit(self.side, q_now, q_new)

    def set(self, q):
        self.pair.set(self.side, q)

    def path_min(self, q0, q1):
        return self.pair.path_min(self.side, q0, q1)

    @property
    def stop(self):
        return self.pair.stop
