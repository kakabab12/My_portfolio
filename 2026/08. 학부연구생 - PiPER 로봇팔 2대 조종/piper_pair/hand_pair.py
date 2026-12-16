"""카메라 두 대 화면의 손 두 개까지 → 왼손·오른손의 책상 좌표 (2026-12-01, 팔 2대).

화면마다 손이 0~2개 보인다. 어느 화면의 어느 손이 같은 손인지, 그 손이 왼손인지 오른손인지를 정한다.
MediaPipe 의 '왼손·오른손' 표시는 옆에서 보는 카메라에서 자주 틀려서(11/18) 쓰지 않는다. 대신
  1) 짝짓기: 두 화면 손의 모든 짝을 삼각측량한다. 잘못 짝지으면 화면 어긋남은 작아도 손이 말이 안 되게 커지거나 먼 데 생기므로
     손 크기(손목 → 가운데 손가락 뿌리 6.8~14 cm, 쓰다 보면 이 사람 손 크기를 익혀 더 좁게)와 자리(책상 둘레)로 거른다.
     12/1 확인: 11/18 실제 기록(한 손 조종)에서 잘못 짝지은 장면은 이 길이가 1.1 m 안팎이었고, 맞은 장면은 8~12 cm 였다.
  2) 이어 보기: 0.5초 안에 보던 손이면 가장 가까운 자리의 손을 같은 손으로 본다 (한 장면에 15 cm 넘게 옮긴 것은 다른 손).
  3) 새로 보일 때: 손가락이 굽는 쪽과 엄지 자리로 3D 손이 왼손인지 오른손인지 본다 (chirality). 12/1 확인: 11/18 실제 오른손 240장
     가운데 98.3% 가 맞았고, 이어서 투표하면 100%. 두 손이 다 새로 보이면 왼쪽(책상 +y)에 있는 손이 왼손이라는 것도 같이 본다.
따라가는 중에는 왼손·오른손을 절대 바꾸지 않는다 (팔이 갑자기 상대 자리로 가지 않게). 손이 엇갈려도 이어 보기로 구분한다.

12/11 points="paper9" (논문 Point Policy 처럼 손 9점: 손목·엄지 1~4·검지 5~8). 삼각측량·두 화면 어긋남·손 길이·왼오른 판단·방향을
모두 이 9점으로만 한다. 손 길이는 손목 → 검지 뿌리를 가운데 손가락 뿌리 길이로 바꿔 같은 기준(PALM_*)을 쓰고,
방향은 손마다 처음 잘 보인 10장면의 9점을 기준 손으로 삼아 기준 → 지금 손 회전(Kabsch)으로 기준 손의 손바닥 쪽·닫히는 줄을 돌린다.
회전을 구하는 점 rot: base4 (기본) = 9점 중 손가락을 오므려도 거의 안 움직이는 손목·엄지 뿌리 둘·검지 뿌리,
paper9 = 논문처럼 9점 모두. 12/9 진짜 두 손 녹화(366장면)에서 base4 는 장면 사이 방향 바뀜 가운데 6.7°·90% 23.5°,
손은 그대로 두고 손가락만 1 cm 넘게 움직인 장면에서 90% 10.2° 였고, paper9 는 8.4°·30.4°, 14.4° 였다 (bench_points.py).
"""
import itertools

import numpy as np

from geometry import (GRIPS, INDEX_MCP, INDEX_TIP, MIDDLE_MCP, PAPER9, PINKY_MCP, THUMB_CMC, THUMB_TIP, WRIST, StereoHand,
                      backproject_height, hand_summary, hand_summary9, kabsch, palm_normal9, twist_about)

SIDES = ("left", "right")
SIGN = {"left": -1.0, "right": 1.0}            # geometry.palm_normal 의 부호 (오른손 +1)
PALM_LEN = (0.068, 0.14)                       # 손목 → 가운데 손가락 뿌리 (m): 이 안이면 처음 보는 손도 받음 ('보통')
PALM_SOFT = (0.04, 0.20)                       # 이 안이면 '애매': 방금 따라가던 손 근처이거나 두 손을 한꺼번에 짝지을 때만 받음
PALM_ODD = (0.015, 0.30)                       # 이 안이면 '이상': 두 화면에 손이 둘씩 보여 두 손을 한꺼번에 짝지을 때만 받음
ODD_COST = 1.0
# 12/1 에는 (6.8~14 cm) 로 좁게 걸렀다 (그때 가짜 손 5~6.6 cm, 진짜 7.8~10.8 cm). 12/9 카메라 간격 25 cm 로 녹화(두 손 25초, 366장면)를 보니
# 진짜 짝도 거리 계산이 흔들려 4.6~13.6 cm (5~95%) 로 퍼져서 4분의 1 이상을 버리고 있었다 (조종 때 잡힘 42%·31% 의 주된 까닭).
# 짝이 맞는지는 두 화면 어긋남이 훨씬 잘 가른다 (진짜 가운데 2.7 px, 엇갈린 짝 12.9 px 또는 계산 불가 39%):
# 두 화면에 손이 둘씩 보인 352장면에서 '어긋남 합이 작은 짝 맞추기'를 고르면 352장면 모두 맞았다. 그래서 손바닥 길이는 넓게만 거르고
# 고르는 것은 아래 _cost 의 어긋남·길이 점수로 한다. 4~20 cm 면 진짜 짝 95% 를 받고 엇갈린 짝은 7.5% 만 통과한다.
# 다만 권하는 카메라 자리(간격 60 cm, test_pair)에서는 카메라마다 다른 손을 본 가짜 손이 5~6.6 cm 로 나와서 4 cm 까지 늘 받으면
# 200번에 50번 받는다 → 6.8~14 cm 만 처음 보는 손으로 받고, 4~6.8·14~20 cm 는 이어 보던 손이거나 두 손을 한꺼번에 짝지을 때만.
# 손을 카메라 쪽으로 향하면 진짜 짝도 2~3 cm 나 15~21 cm 로 나온다 (깊이 방향 길이가 부정확). 어긋남이 작은 엇갈린 짝도 2 cm 안팎이라
# 길이로는 둘을 못 가른다 → 그런 짝(PALM_ODD)은 두 손 짝 맞추기 전체를 비교할 때만 받는다 (그때는 어긋남 합으로 352/352 맞음).
PALM_LEARN = 40                                # 이만큼 본 뒤에는 이 사람 손 크기(가운데 값)를 점수의 기준으로 씀 (거르지는 않음)
VOLUME = ((-0.9, 0.9), (-1.0, 1.0), (-0.12, 0.9))   # 책상 좌표 x, y, z (m)
MAX_JUMP = 0.15                                # 이어 보던 손이 한 장면에 이보다 멀리 가면 다른 손
JUMP_SIG = 0.06                                # 이어 볼 때 옮긴 거리 점수의 잣대 (m) ...
JUMP_GROW = 0.25                               # ... 못 본 시간 1초마다 이만큼 넓힘 (12/9: 0.4초 놓친 사이 16 cm 옮긴 손을 다시 못 잡았음)
MIN_APART = 0.06                               # 두 손 집기점이 이보다 가까우면 같은 손을 두 번 본 것
KEEP_S = 0.5                                   # 이 시간 안에 보던 손만 이어 봄
MISS_COST = 3.0                                # 손 하나를 못 찾은 것으로 볼 때 값
TIPS4 = (8, 12, 16, 20)
MCPS = (5, 9, 13, 17)
PALM9_SCALE = 1.0 / 1.025                      # 12/11 손목 → 검지 뿌리 × 이것 ≈ 손목 → 가운데 손가락 뿌리 (12/9 두 손 녹화 406 짝: 비 가운데 1.025, 5~95% 0.92~1.13)
ROT_SETS = {"base4": (0, 1, 2, 5), "paper9": PAPER9}
REF_N = 10                                     # 방향 기준 손: 두 화면 어긋남이 REF_ERR px 안이고 길이가 보통인 장면을 이만큼 모아 평균
REF_ERR = 12.0


def chirality(X):
    """3D 손 21점 → 오른손이면 +1, 왼손이면 −1 쪽 (−1~1). 손가락이 굽는 쪽과 엄지가 있는 쪽이 손바닥 쪽이라는 것을 쓴다."""
    w = X[WRIST]
    n = np.cross(X[INDEX_MCP] - w, X[PINKY_MCP] - w)
    k = float(np.linalg.norm(n))
    if k < 1e-9:
        return 0.0
    n = n / k
    v = X[list(TIPS4)].mean(0) - X[list(MCPS)].mean(0)
    curl = float(v @ n) / max(float(np.linalg.norm(v)), 1e-6)
    thumb = float((X[THUMB_TIP] - X[[0, 5, 9, 13, 17]].mean(0)) @ n) / 0.06
    return float(np.clip(2 * curl + thumb, -1.0, 1.0))


def chirality9(X):
    """손 9점 → chirality 와 같은 뜻 (오른손 +1 쪽). 새끼 쪽 점이 없어서 손목·엄지 뿌리·검지 뿌리 면, 검지가 굽는 쪽, 엄지 끝이 있는 쪽."""
    w = X[WRIST]
    n = np.cross(X[THUMB_CMC] - w, X[INDEX_MCP] - w)
    k = float(np.linalg.norm(n))
    if k < 1e-9:
        return 0.0
    n = n / k
    v = X[INDEX_TIP] - X[INDEX_MCP]
    curl = float(v @ n) / max(float(np.linalg.norm(v)), 1e-6)
    thumb = float((X[THUMB_TIP] - X[[WRIST, THUMB_CMC, INDEX_MCP]].mean(0)) @ n) / 0.06
    return float(np.clip(2 * curl + thumb, -1.0, 1.0))


def palm_length(X, points):
    """짝이 그럴듯한지 볼 손 길이 (손목 → 가운데 손가락 뿌리, m). 9점이면 손목 → 검지 뿌리를 바꿔 씀."""
    if points == "paper9":
        return float(np.linalg.norm(X[INDEX_MCP] - X[WRIST])) * PALM9_SCALE
    return float(np.linalg.norm(X[MIDDLE_MCP] - X[WRIST]))


def dedupe(hands):
    """한 화면에서 같은 손을 두 번 찾은 것 빼기 (손 크기의 1/4 안에 겹침 → 점수 낮은 쪽)."""
    out = []
    for h in sorted(hands, key=lambda h_: -float(h_.get("score", 0.0))):
        p = np.asarray(h["img_px"])
        size = max(float(np.linalg.norm(p.max(0) - p.min(0))), 1.0)
        if all(float(np.mean(np.linalg.norm(p - np.asarray(o["img_px"]), axis=1))) > 0.25 * size for o in out):
            out.append(h)
    return out[:2]


class HandPair:
    def __init__(self, calib1, calib2, grip="whole", max_err_px=25.0, points="all21", rot="base4"):
        self.calibs = (calib1, calib2)
        self.points = points
        self.rot = rot
        self.stereo = StereoHand(calib1, calib2, "pinch" if points == "paper9" else grip, max_err_px, points)
        self.ref = {s: None for s in SIDES}            # 12/11 paper9: 손마다 방향 기준 손 (9점 가운데 뺀 것, 손바닥 쪽, 닫히는 줄)
        self.ref_buf = {s: [] for s in SIDES}
        self.last = {s: None for s in SIDES}           # {pinch, t}
        self.vote = {s: 0.0 for s in SIDES}            # 이 손이 자기 쪽 손이라는 표 (+ 맞음, − 반대쪽 손 같음)
        self.err = {s: None for s in SIDES}
        self.why = ""
        self.only = {}                                 # 12/2: 못 찾은 손이 한 카메라에만 보이면 {손: 카메라 번호 1·2}
        self.palms = []                                # 이 사람 손 길이 (두 손이 같이 잘 보인 장면에서 모음)
        self.palm_ref = None

    @property
    def tips(self):
        return self.stereo.tips

    @tips.setter
    def tips(self, v):
        self.stereo.tips = list(v)

    def reset(self):
        self.last = {s: None for s in SIDES}
        self.vote = {s: 0.0 for s in SIDES}
        self.ref = {s: None for s in SIDES}
        self.ref_buf = {s: [] for s in SIDES}

    def set_mode(self, grip, points):
        """TAB: 손 모양 바꾸기 (12/11 paper9 ↔ 손 전체 ↔ 엄지·검지)."""
        if points != self.points:
            self.__init__(self.calibs[0], self.calibs[1], grip, self.stereo.max_err, points, self.rot)
        else:
            self.tips = GRIPS["pinch" if points == "paper9" else grip]

    def _frame(self, side, c):
        """paper9: 기준 손 → 지금 손 회전 (rot 의 점으로 Kabsch). 기준 손은 잘 보인 REF_N 장면의 9점을 첫 장면에 맞춰 돌린 평균
        (논문의 '첫 장면 손'). 기준 손의 손바닥 쪽(palm_normal9)과 엄지 끝 → 검지 끝 줄을 이 회전으로 돌린 것이 지금 방향."""
        ids = list(ROT_SETS[self.rot])
        X = c["X"][list(PAPER9)]
        if self.ref[side] is None:
            if c["err"] < REF_ERR and not c["soft"]:
                self.ref_buf[side].append(X)
            if len(self.ref_buf[side]) < REF_N:
                return None
            b0 = self.ref_buf[side][0]
            c0 = b0[ids] - b0[ids].mean(0)
            al = []
            for b in self.ref_buf[side]:
                Rb = kabsch(b[ids] - b[ids].mean(0), c0)
                al.append((Rb @ (b - b[ids].mean(0)).T).T)
            ref9 = np.mean(al, axis=0)
            full = np.full((21, 3), np.nan)
            full[list(PAPER9)] = ref9
            v = ref9[INDEX_TIP] - ref9[THUMB_TIP]
            u = ref9[INDEX_MCP] - ref9[WRIST]                     # 12/16 손목 돌림의 축: 기준 손의 손목 → 검지 뿌리
            self.ref[side] = (ref9[ids] - ref9[ids].mean(0), palm_normal9(full, SIGN[side]), v / max(float(np.linalg.norm(v)), 1e-9),
                              u / max(float(np.linalg.norm(u)), 1e-9))
            self.ref_buf[side] = []
        ref, n0, a0 = self.ref[side][:3]
        return kabsch(ref, X[ids] - X[ids].mean(0)), n0, a0

    def _candidates(self, hands1, hands2):
        out, reasons = [], []
        for i, h1 in enumerate(hands1):
            for j, h2 in enumerate(hands2):
                r = self.stereo(h1["img_px"], h2["img_px"])
                if r is None:
                    reasons.append("err %.0f px" % self.stereo.last_err if np.isfinite(self.stereo.last_err) else "err inf")
                    continue
                X = r["tab21"]
                ln = palm_length(X, self.points)
                # 12/9: 익힌 손 크기로 좁히지 않음 (진짜 손도 0.6~1.7 배로 흔들림)
                if not (PALM_ODD[0] < ln < PALM_ODD[1]):
                    reasons.append("palm %.0f cm" % (ln * 100))
                    continue
                if not all(lo < v < hi for v, (lo, hi) in zip(r["pinch"], VOLUME)):
                    reasons.append("out of desk")
                    continue
                out.append({"i": i, "j": j, "X": X, "err": float(r["err_px"]), "pinch": r["pinch"], "palm_len": ln,
                            "odd": not (PALM_SOFT[0] < ln < PALM_SOFT[1]), "soft": not (PALM_LEN[0] < ln < PALM_LEN[1]),
                            "chi": chirality9(X) if self.points == "paper9" else chirality(X), "h1": h1, "h2": h2})
        self.why = ", ".join(reasons[:3])
        return out

    def _cost(self, c, side, t, fresh):
        # 12/9: 길이 점수는 0.9 까지만 (거리 계산이 흔들려 진짜 손도 길이가 크게 벗어남)
        cost = c["err"] / 12.0 + min(((c["palm_len"] - (self.palm_ref or 0.095)) / 0.03) ** 2, 3.0) * 0.3
        if c["odd"]:
            cost += ODD_COST
        last = self.last[side]
        if fresh[side]:
            d = float(np.linalg.norm(c["pinch"] - last["pinch"]))
            lim = MAX_JUMP + 1.0 * min(t - last["t"], 0.3)       # 조금 못 본 사이 움직였을 수 있음
            if d > lim:
                return None
            cost += (d / (JUMP_SIG + JUMP_GROW * min(t - last["t"], KEEP_S))) ** 2
        else:
            cost += 1.5 * (1.0 - SIGN[side] * c["chi"])          # 0 (확실히 이쪽 손) ~ 3 (확실히 반대 손)
        return cost

    def _only(self, out, best, hands1, hands2):
        """못 찾은 손이 한 카메라에만 보이는지 (12/2, 화면 알림용. 그 손으로 팔을 움직이지는 않음).
        한 카메라만으로 잰 자리는 0.2초만 지나도 3 cm, 0.6초면 6~7 cm 틀려서 (11/18 실제 기록) 팔에 쓰지 않는다.
        짝을 못 지은 손의 집기점 광선이 책상 위 10 cm 높이와 만나는 곳이 왼쪽(+y)이면 왼손으로 본다."""
        self.only = {}
        for k, (hl, used) in enumerate(((hands1, {c["i"] for c in best.values()}), (hands2, {c["j"] for c in best.values()}))):
            for i, h in enumerate(hl):
                if i in used:
                    continue
                p = np.asarray(h["img_px"], np.float64)
                q = backproject_height(self.calibs[k], [0.5 * (p[THUMB_TIP] + p[list(self.stereo.tips)].mean(0))], [0.10])[0]
                if np.all(np.isfinite(q)):
                    s = "left" if q[1] > 0 else "right"
                    if s not in out:
                        self.only[s] = k + 1

    def __call__(self, hands1, hands2, t, locked=False):
        """hands1, hands2: 화면마다 HandTracker 의 'all'. locked: 따라가는 중 (왼손·오른손을 바꾸지 않음).
        돌려줌 {side: 측정 dict(pinch, yaw, gap, normal, axis, tab21, err_px, chi, h1, h2)} — 못 찾은 손은 없음."""
        hands1, hands2 = dedupe(hands1 or []), dedupe(hands2 or [])
        cands = self._candidates(hands1, hands2)
        fresh = {s: self.last[s] is not None and t - self.last[s]["t"] < KEEP_S for s in SIDES}
        best, best_cost = {}, None
        options = [{}]
        # 손 하나만 받는 경우: '이상' 짝은 안 받고, '애매' 짝은 그 손을 방금까지 따라가던 때만 (가짜 손으로 새로 시작하지 않게)
        options += [{s: c} for c in cands for s in SIDES if not c["odd"] and (not c["soft"] or fresh[s])]
        for a, b in itertools.permutations(cands, 2):
            if a["i"] != b["i"] and a["j"] != b["j"] and float(np.linalg.norm(a["pinch"] - b["pinch"])) > MIN_APART:
                options.append({"left": a, "right": b})
        for op in options:
            cost, ok = MISS_COST * (2 - len(op)), True
            for s, c in op.items():
                k = self._cost(c, s, t, fresh)
                if k is None:
                    ok = False
                    break
                cost += k
            if not ok:
                continue
            if len(op) == 2 and not (fresh["left"] and fresh["right"]):
                if op["left"]["pinch"][1] < op["right"]["pinch"][1]:      # 새로 보일 때: 왼쪽에 있는 손이 왼손
                    cost += 2.0
            if len(op) == 1:
                s, c = next(iter(op.items()))
                o = "right" if s == "left" else "left"
                # 한 손만 보이는데 그 손이 상대 쪽에서 방금 보던 손 자리라면, 상대 손이 맞다
                if fresh[o] and not fresh[s] and float(np.linalg.norm(c["pinch"] - self.last[o]["pinch"])) < MAX_JUMP:
                    cost += 4.0
                if not fresh[s] and SIGN[s] * c["chi"] < -0.3 and not (fresh["left"] or fresh["right"]):
                    cost += 2.0
            if best_cost is None or cost < best_cost:
                best, best_cost = op, cost
        out = {}
        for s, c in best.items():
            if self.points == "paper9":
                fr = self._frame(s, c)
                r = hand_summary9(c["X"], SIGN[s], fr)
                if fr is not None:                                  # 12/16 손 길이 축 둘레로 기준 손에서 돈 각 (손목 돌림)
                    r["twist"] = twist_about(fr[0], self.ref[s][3])
            else:
                r = hand_summary(c["X"], self.stereo.tips, SIGN[s])
            r.update(tab21=c["X"], err_px=c["err"], chi=c["chi"], h1=c["h1"], h2=c["h2"], palm_len=c["palm_len"])
            out[s] = r
            self.vote[s] = 0.95 * self.vote[s] + 0.05 * SIGN[s] * c["chi"]
            self.last[s] = {"pinch": r["pinch"].copy(), "t": t}
            self.err[s] = c["err"]
        self._only(out, best, hands1, hands2)
        # 두 손이 같이 보였고 길이가 비슷하면 이 사람 손 크기로 익힌다 (짝을 잘못 지은 장면은 두 손 길이가 크게 다름)
        if len(out) == 2 and self.palm_ref is None:
            a, b = out["left"]["palm_len"], out["right"]["palm_len"]
            if abs(a - b) < 0.15 * max(a, b) and max(out[s]["err_px"] for s in SIDES) < 15 and all(PALM_LEN[0] < v < PALM_LEN[1] for v in (a, b)):
                self.palms += [a, b]
                if len(self.palms) >= PALM_LEARN:
                    self.palm_ref = float(np.median(self.palms))
        # 왼손·오른손이 뒤바뀐 채 잡혔으면 (두 손 다 오래 반대로 보임) 바꾼다 — 따라가는 중에는 절대 안 함
        if not locked and len(out) == 2 and self.vote["left"] < -0.35 and self.vote["right"] < -0.35:
            self.reset()
            return {}
        return out
