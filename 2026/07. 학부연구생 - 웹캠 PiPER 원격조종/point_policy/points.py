"""논문 식 바꾸기: 사람 손 점 → 로봇 자세 → 로봇 점, 그리고 거꾸로 (numpy 만, 2026-11-27, 12/11 논문 코드에 맞춤).

Point Policy (arXiv 2502.20391) 3장과 공식 코드 (github.com/siddhanthaldar/Point-Policy):
  - 손 점      = MediaPipe 21점 중 9점만: 손목 0, 엄지 1·2·3·4, 검지 5·6·7·8 (points_class.py 와 같은 번호)
  - 로봇 위치  = 엄지 끝과 검지 끝의 가운데
  - 로봇 방향  = 첫 장면의 로봇 방향에, 첫 장면 손 9점 → 지금 손 9점의 회전(강체 변환)을 곱한 것 (식 2)
  - 집게      = 엄지 끝 ↔ 검지 끝이 7 cm 보다 가까우면 닫힘, 아니면 열림
  - 로봇 점    = 로봇 자세에 붙은 점 N 개 (식 3). 논문 코드는 집게가 닫히면 두 손가락 끝 점을 안쪽으로 옮긴다.
                정책은 이 점들의 앞날 궤적을 배우고, 실행할 때는 움직이지 않는 점들에 강체를 맞춰(Kabsch) 6 자유도 자세를 되찾는다.

점 묶음 (POINT_SETS):
  - "v1m" (12/11, 기본): 11/27 의 5점 자리 (집게 끝 가운데·두 손가락 끝·손목 쪽·옆) 에 손가락 끝 둘이 집게와 같이 움직임
                          (열림 ±3.5 cm / 닫힘 ±1.2 cm). 가짜 시범 40개, 학습 두 번 × 50장면에서 93/100.
  - "gripper8": PiPER 집게 모양대로 8점 (손가락 끝 2·뿌리 2·몸통 위 2·손목 판 1·가운데 1). 선으로 이으면 집게 윤곽이라
                논문 그림과 가장 닮았지만, 같은 비교에서 81/100 으로 낮았다 (8점 중 집게 끝 높이 점이 3개뿐이라 학습이
                집게 끝보다 위쪽 점에 힘을 나눠 쓰는 것으로 짐작, 확인은 안 함). "gripper8_fixed" 는 손가락 끝이 안 움직이는 것 (40/50).
  - "v1" (11/27): 예전 5점, 손가락 끝도 고정. 11/27 에 학습한 정책을 그대로 돌리려고 남김.
손 회전 (HandToRobot rot=):
  - "paper9": 손 9점 전부 (논문 코드)
  - "base4" : 9점 중 쥐어도 덜 움직이는 4점 (손목·엄지 뿌리 1·2·검지 뿌리 5)
  - "palm5" : 11/27 방식, 손바닥 다섯 점 (손목·네 손가락 뿌리). 21점이 다 있어야 함
"""
import numpy as np

import common  # noqa: F401  (webcam_piper 를 import 길에 넣음)
from geometry import INDEX_TIP, PALM, THUMB_TIP, kabsch
from piper_kin import DOWN

# ---- 사람 손 ----
HAND_IDS = (0, 1, 2, 3, 4, 5, 6, 7, 8)                 # 손목, 엄지 뿌리→끝, 검지 뿌리→끝 (MediaPipe 번호)
HAND_EDGES = ((0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8))   # 뼈대 선 (MediaPipe 번호)
ROT_POINTS = {"paper9": HAND_IDS, "base4": (0, 1, 2, 5), "palm5": tuple(PALM)}

# ---- 로봇 점 ----
# 좌표는 집게 끝 사이트 기준 (m): x = 집게가 닫히는 줄, z = 손목 → 집게 끝. 시뮬 모델에서 잰 자리 (12/11):
#   손가락 안쪽 면 x ±3.5 cm (다 벌림), 집게 몸통 x ±7.3 cm·z −12 ~ −5.3 cm, 손목 판(link6) z −12 cm.
W_OPEN, W_CLOSED = 0.035, 0.012
_G8 = np.array([[0.0, 0.0, 0.0],          # 0 집게 끝 가운데 (두 손가락 사이)
                [W_OPEN, 0.0, 0.0],       # 1 손가락 끝 + (움직임)
                [-W_OPEN, 0.0, 0.0],      # 2 손가락 끝 − (움직임)
                [0.05, 0.0, -0.055],      # 3 손가락 뿌리 + (몸통 아래 모서리)
                [-0.05, 0.0, -0.055],     # 4 손가락 뿌리 −
                [0.05, 0.0, -0.10],       # 5 몸통 위 모서리 +
                [-0.05, 0.0, -0.10],      # 6 몸통 위 모서리 −
                [0.0, 0.0, -0.12]])       # 7 손목 판 가운데
POINT_SETS = {
    "gripper8": {"offsets": _G8, "moving": (1, 2), "w": (W_OPEN, W_CLOSED),
                 "edges": ((1, 3), (2, 4), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 7)),
                 "names": ["가운데", "손끝+", "손끝-", "뿌리+", "뿌리-", "몸통+", "몸통-", "손목"]},
    # 같은 8점인데 손가락 끝이 움직이지 않음 (12/11 비교용: 움직이는 점이 정책에 해가 되나 보려고)
    "gripper8_fixed": {"offsets": _G8, "moving": (), "w": None,
                       "edges": ((1, 3), (2, 4), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 7)),
                       "names": ["가운데", "손끝+", "손끝-", "뿌리+", "뿌리-", "몸통+", "몸통-", "손목"]},
    # 11/27 의 5점 자리에 논문처럼 손가락 끝 둘만 집게와 같이 움직임 (12/11). 선으로 이으면 손가락 막대 + 손목 쪽 기둥 + 옆
    "v1m": {"offsets": np.array([[0.0, 0.0, 0.0], [0.035, 0.0, 0.0], [-0.035, 0.0, 0.0],
                                 [0.0, 0.0, -0.08], [0.0, 0.04, -0.04]]),
            "moving": (1, 2), "w": (W_OPEN, W_CLOSED), "edges": ((1, 0), (0, 2), (0, 3), (3, 4), (4, 0)),
            "names": ["가운데", "손끝+", "손끝-", "손목쪽", "옆"]},
    "v1": {"offsets": np.array([[0.0, 0.0, 0.0], [0.035, 0.0, 0.0], [-0.035, 0.0, 0.0],
                                [0.0, 0.0, -0.08], [0.0, 0.04, -0.04]]),
           "moving": (), "w": None, "edges": ((1, 0), (0, 2), (0, 3), (3, 4)),
           "names": ["가운데", "손가락+", "손가락-", "손목쪽", "옆"]},
}
DEFAULT_SET = "v1m"            # 12/11 비교에서 가장 좋았음 (README "12/11")
ROBOT_OFFSETS = POINT_SETS[DEFAULT_SET]["offsets"]
N_ROBOT = len(ROBOT_OFFSETS)


def n_points(kind=DEFAULT_SET):
    return len(POINT_SETS[kind]["offsets"])


def offsets(kind=DEFAULT_SET, closed=False):
    s = POINT_SETS[kind]
    off = s["offsets"].copy()
    if s["moving"]:
        w = s["w"][1] if closed else s["w"][0]
        for i in s["moving"]:
            off[i, 0] = np.sign(off[i, 0]) * w
    return off


def fixed_index(kind=DEFAULT_SET):
    s = POINT_SETS[kind]
    return [i for i in range(len(s["offsets"])) if i not in s["moving"]]


def robot_points(pos, R, closed=False, kind=DEFAULT_SET):
    """집게 끝 위치 (3,) 와 방향 (3×3, 열 = 사이트 x·y·z 축), 집게 닫힘 → 로봇 점 (N×3)."""
    return np.asarray(pos)[None, :] + offsets(kind, closed) @ np.asarray(R).T


def pose_from_points(P, kind=DEFAULT_SET, pos_from="fit"):
    """로봇 점 (N×3, 정책이 낸 것이라 강체가 아닐 수 있음) → (위치, 방향) 와 맞춘 뒤 남은 차 (m).
    방향은 집게와 같이 움직이지 않는 점들에 강체를 맞춰(Kabsch) 얻는다.
    pos_from = "fit"   : 위치도 그 강체에서 (11/27 방식)
               "center": 위치는 정책이 낸 집게 끝 가운데 점에서 바로 (12/11). 맞춘 점들의 가운데가 집게 끝에서 멀면
                         방향이 조금만 틀려도 집게 끝 위치가 크게 틀리기 때문 (gripper8 은 7 cm 위, v1 은 2.4 cm 위).
                         gripper8 은 가운데 점과 두 손가락 끝의 가운데를 평균한다."""
    P = np.asarray(P, np.float64)
    idx = fixed_index(kind)
    off = POINT_SETS[kind]["offsets"][idx]
    Pf = P[idx]
    c_off, c_p = off.mean(axis=0), Pf.mean(axis=0)
    R = kabsch(off - c_off, Pf - c_p)
    pos = c_p - R @ c_off
    res = float(np.sqrt(np.mean(np.sum((pos[None] + off @ R.T - Pf) ** 2, axis=1))))
    if pos_from == "center":
        mv = POINT_SETS[kind]["moving"]
        pos = 0.5 * (P[0] + 0.5 * (P[mv[0]] + P[mv[1]])) if mv else P[0].copy()
    return pos, R, res


def grip_from_points(P, kind=DEFAULT_SET):
    """손가락 끝 두 점 사이로 집게 닫힘 판단 (열림·닫힘 폭의 가운데보다 좁으면 닫힘). 움직이는 점이 없는 묶음은 None."""
    s = POINT_SETS[kind]
    if not s["moving"]:
        return None
    i, j = s["moving"]
    return float(np.linalg.norm(np.asarray(P)[i] - np.asarray(P)[j])) < (s["w"][0] + s["w"][1])


def desk_to_robot(p_desk, task):
    """사람 책상 좌표 (원점 A4 가운데, x 앞, y 사람 왼쪽, z 위) → 시뮬 로봇 좌표. 축은 같고 원점만 옮긴다."""
    return np.asarray(p_desk, np.float64) + np.asarray(task["desk_origin_robot"])


def hand_full(h):
    """손 점 배열 (21×3 또는 HAND_IDS 순서의 9×3) → MediaPipe 번호로 꺼내 쓸 수 있는 21×3 (없는 점은 NaN)."""
    h = np.asarray(h, np.float64)
    if len(h) == 21:
        return h
    out = np.full((21, h.shape[1]), np.nan)
    out[list(HAND_IDS)] = h
    return out


class HandToRobot:
    """한 시범 안에서 손 점 (로봇 좌표, 시간 순) → 로봇 자세·집게. 첫 장면 손을 기준으로 잡는다."""

    def __init__(self, task, R0=DOWN, rot="paper9"):
        self.close_m = float(task.get("grip_close_m", 0.07))
        self.R0 = np.asarray(R0, np.float64)
        self.rot_ids = list(ROT_POINTS[rot])
        self.ref = None

    def __call__(self, hand):
        h = hand_full(hand)
        thumb, index = h[THUMB_TIP], h[INDEX_TIP]
        pos = 0.5 * (thumb + index)
        gap = float(np.linalg.norm(thumb - index))
        pts = h[self.rot_ids]
        if np.isnan(pts).any():
            raise ValueError(f"손 회전에 쓸 점 {self.rot_ids} 가 없음 (palm5 는 21점이 다 있어야 함)")
        if self.ref is None:
            self.ref = pts.copy()
        dR = kabsch(self.ref - self.ref.mean(axis=0), pts - pts.mean(axis=0))
        R = dR @ self.R0
        closed = gap < self.close_m
        return pos, R, closed, gap


def rot_angle_deg(Ra, Rb):
    c = (np.trace(np.asarray(Ra).T @ np.asarray(Rb)) - 1.0) / 2.0
    return float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0))))
