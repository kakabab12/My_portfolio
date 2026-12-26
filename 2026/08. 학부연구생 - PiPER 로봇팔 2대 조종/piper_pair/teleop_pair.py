"""두 손으로 PiPER 두 대 조종 + 시범 기록 (2026-12-01).

12/1 사용자: "로봇팔 2대 사용해서 움직여야 하는데 2대 기준으로 해줘".
왼손 → 왼팔, 오른손 → 오른팔. 카메라 두 대로 두 손을 같이 재고(삼각측량, hand_pair.py), 팔마다 '손이 움직인 만큼 집게 끝도 움직인다'.
프로그램 하나만 켜면 된다. 팔 쪽(pair_server.py)은 저절로 켜지고 같이 꺼진다.

  python teleop_pair.py                        시뮬 팔 두 대 (기본)
  python teleop_pair.py --scene bar            두 팔로 긴 막대 들기
  python teleop_pair.py --robot agxbus --can-left can_left --can-right can_right --arm-gap 0.50    실물 두 대 (아직 시험하지 못함)

키 (카메라 창)
  SPACE 두 팔 따라가기 켜기 / 하나라도 켜져 있으면 모두 멈춤      1 왼팔만   2 오른팔만
  R 기록 시작/끝 (두 팔을 한 파일로)   X 방금 기록 지우기   B 두 팔 처음 자세   N 물체 새 자리 (시뮬)
  TAB 손 모양 (손 전체 ↔ 엄지·검지)   G 그리퍼   Y 손 돌림   O 집게 방향 (손목 돌림 ↔ 손바닥)   [ ] 집게 약하게·세게   C 종이 다시 찾기   Q 끝
안전
  - 손을 1초 넘게 놓친 팔은 멈춘다 (다른 팔은 계속). 카메라 프로그램이 0.5초 넘게 말이 없으면 두 팔 다 멈춘다.
  - 카메라 창이 2초 넘게 멈추면 두 팔 다 멈춘다 (키가 안 먹는 상태). 창이 멈춘 동안 누른 SPACE 로 다시 움직이기 시작하지는 않는다.
  - 두 팔이 2 cm 안으로 가까워지면 더 다가가지 않고, 8 cm 안에서는 느려진다 (pair_guard.py).
  - 따라가는 중에는 왼손·오른손을 바꾸지 않는다. 두 손이 잠깐 겹쳐 하나만 보이면 안 보이는 쪽 팔은 그 자리.
보정: 종이(A4)만 두 카메라에 보이면 된다. 손을 펴서 재는 보정은 필요 없다 (두 카메라 삼각측량이라 손 크기를 몰라도 됨).

12/11 손 점 9개 (기본 --points paper9, 교수님 논문 Point Policy 처럼): 손목·엄지 4점·검지 4점만 삼각측량하고, 집게 끝 = 엄지 끝·검지 끝
가운데, 그리퍼 = 두 끝 사이, 방향 = 기준 손 9점 → 지금 9점 회전. 화면에는 9점을 선으로 잇고(엄지 끝 주황, 검지 끝 노랑) 그 손이
가리키는 집게 점 5개(하늘색)를 같이 그린다. TAB 으로 9점 → 손 전체(21점) → 엄지·검지(21점) 차례로 바꾼다. 예전 기본은 --points all21.

12/27 손 재기·보내기는 따로 도는 쓰레드(control)가 하고, 메인은 창 그리기와 키만 한다. 전에는 한 줄로 돌아서 창 그리기가 0.5초 넘게
멈추면 팔로 가는 신호도 끊겨 두 팔이 멈췄다. 창이 멈추면 SPACE 도 안 먹으므로, 창이 UI_STOP_S 넘게 멈추면 여기서 두 팔 따라가기를 끈다.
"""
import argparse
import json
import math
import os
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

from cam_proc import CamProc, core_groups
from geometry import A4_D, A4_W, CORNERS_TABLE, GRIPS, HAND9_LINKS, TableCalib, aim_hint, hand_space_coverage, hand_space_points, in_view, px_scale
import intrinsics
from hand import HandTracker, draw_hand
from hand_pair import SIDES, HandPair
from mapping import approach_from_palm, orient_from
from net import Link
from pair_server import PORTS
from panel import DISP_H, pair_panel
from paper import PaperFinder
from piper_kin import PiperKin
from recorder import CamGrabber
from teleop import GRIP_KEYS, GRIP_NAME, GRIP_SQUEEZE, GRIP_YGM, Smoother

HERE = os.path.dirname(os.path.abspath(__file__))
ARM_PY = "/home/user/smolVLA/chanhyuk_piper-teleop/.venv/bin/python"       # 실물일 때 팔 쪽 파이썬 (agx-bus 가 깔린 것)
COL = {"left": (255, 140, 40), "right": (60, 200, 60)}                      # 왼손 파랑, 오른손 초록 (BGR)
CALIB, CALIB_PAIR = os.path.join(HERE, "calib.json"), os.path.join(HERE, "calib_pair.json")
LOST_S = 1.0
SKEW_S = 0.018                              # 두 카메라 사진이 이 안에 찍혔으면 짝 (초당 30장의 반 박자)
WAIT_S = 0.05                               # 짝이 안 맞아도 이만큼 지나면 있는 것으로 잰다
DRAW_S = 0.02                               # 화면 그리기 간격 (손 재기·보내기가 먼저)
UI_STOP_S = 2.0                             # 12/27 창·키가 이만큼 멈추면 두 팔 따라가기를 끔 (키로 멈출 수 없는 상태라서)
UI_HOLD_S = 0.7                             # 창이 0.5초 넘게 멈췄다 풀린 뒤 이동안은 SPACE·1·2 가 끄기만 함 (멈춘 동안 누른 키가 뒤늦게 들어옴)
UI_SLOW_S = 0.3                             # 창 그리기가 이보다 오래 걸리면 어디서 걸렸는지 터미널에 적음
HAND_MODES = (("paper9", "pinch"), ("all21", "whole"), ("all21", "pinch"))     # TAB 차례 (12/11)
ORIENT_NAME = {"twist": "wrist", "palm": "palm"}            # 12/16 화면 표시
MODE_NAME = {("paper9", "pinch"): "9 POINTS (PAPER)", ("all21", "whole"): "WHOLE HAND", ("all21", "pinch"): "THUMB+INDEX"}
TIP_COL = {4: (0, 140, 255), 8: (0, 215, 255)}                               # 엄지 끝 주황, 검지 끝 노랑 (BGR, point_policy 그림과 같음)
GRIP_COL = (255, 230, 0)                                                     # 손이 가리키는 집게 점 (하늘색)
# 손 위의 집게 점 (point_policy points.py 의 v1m 과 같은 꼴): 가운데, 손가락 끝 둘(손가락 사이만큼), 뒤 8 cm, 옆
GRIP_PTS_EDGES = ((1, 0), (0, 2), (0, 3), (3, 4), (4, 0))


def draw_hand_points(img, px, color, points, grip_mode, thin=False):
    """손 점 그리기. paper9 면 9점만 선으로 잇고 엄지 끝·검지 끝을 색으로, 두 끝 사이 흰 선."""
    if points != "paper9":
        draw_hand(img, px, color, tips=(4,) + GRIPS[grip_mode], thin=thin)
        return
    q = np.round(np.asarray(px, np.float64)).astype(int)
    for a_, b_ in HAND9_LINKS:
        cv2.line(img, tuple(q[a_]), tuple(q[b_]), color, 1 if thin else 2, cv2.LINE_AA)
    cv2.line(img, tuple(q[4]), tuple(q[8]), (255, 255, 255), 1, cv2.LINE_AA)
    for i in range(9):
        if i in TIP_COL:
            cv2.circle(img, tuple(q[i]), 3 if thin else 7, TIP_COL[i], -1, cv2.LINE_AA)
        else:
            cv2.circle(img, tuple(q[i]), 2 if thin else 4, color, -1, cv2.LINE_AA)


def grip_points(m, down_only=False, orient="palm"):
    """손 측정 → 그 손이 가리키는 집게 점 5개 (책상 좌표). 팔 쪽과 같은 식으로 방향을 만든다 (mapping.orient_from).
    12/16 orient twist: 집게는 아래, 닫히는 줄은 좌우(처음 자세 B 와 같음)에서 손목 돌림만큼 돌린 것 (팔 쪽은 SPACE 때 자세가 기준)."""
    if orient == "twist" and m.get("twist") is not None:
        tw = float(m["twist"])
        R = np.column_stack([[math.sin(tw), math.cos(tw), 0.0], [math.cos(tw), -math.sin(tw), 0.0], [0.0, 0.0, -1.0]])
        w = 0.5 * min(float(m["gap"]), 0.10)
        off = np.array([[0, 0, 0], [w, 0, 0], [-w, 0, 0], [0, 0, -0.08], [0, 0.04, -0.04]], float)
        return np.asarray(m["pinch"], float) + off @ R.T
    a = np.array([0.0, 0.0, -1.0]) if down_only or m.get("normal") is None else approach_from_palm(m["normal"])
    try:
        R = orient_from(a, m.get("axis"))
    except ValueError:
        return None
    w = 0.5 * min(float(m["gap"]), 0.10)
    off = np.array([[0, 0, 0], [w, 0, 0], [-w, 0, 0], [0, 0, -0.08], [0, 0.04, -0.04]], float)
    return np.asarray(m["pinch"], float) + off @ R.T


def parse(argv=None):
    ap = argparse.ArgumentParser(description="두 손으로 PiPER 두 대 조종")
    ap.add_argument("--cam", type=int, default=0)
    ap.add_argument("--cam2", type=int, default=2)
    # 12/16 사용자 "화질 높이자": ABKO APC930 은 리눅스에서 MJPG 2592x1944·2048x1536·1280x960 … (딱 QHD 2560x1440 은 없음), 화각은 셋 다 같음.
    # 카메라 두 대 조종 20초: 손 잰 횟수 1280 36.6(손 없음)·2048 30.0·2592 28.1 번/초 → 30 번을 지키는 2048 을 기본으로. 예전은 --width 1280 --height 960
    ap.add_argument("--width", type=int, default=2048)
    ap.add_argument("--height", type=int, default=1536)
    ap.add_argument("--af", action="store_true", help="자동 초점을 켜 둠 (기본: 켠 뒤 3초에 끔)")
    ap.add_argument("--hfov", type=float, default=None)
    ap.add_argument("--robot", choices=["sim", "preview", "agxbus", "sdk"], default="sim")
    ap.add_argument("--can-left", default="can_left")
    ap.add_argument("--can-right", default="can_right")
    ap.add_argument("--arm-gap", type=float, default=0.50, help="두 팔 밑동 사이 (m)")
    ap.add_argument("--scene", choices=["cubes", "bar"], default="cubes")
    ap.add_argument("--swap", action="store_true", help="왼손 → 오른팔, 오른손 → 왼팔")
    ap.add_argument("--grip", choices=["whole", "pinch"], default="whole", help="--points all21 일 때 손 모양")
    ap.add_argument("--points", choices=["paper9", "all21"], default="paper9",
                    help="손 점: paper9 = 논문처럼 손목·엄지·검지 9점 (12/11 기본), all21 = 예전 21점")
    ap.add_argument("--rot", choices=["base4", "paper9"], default="base4",
                    help="손 9점일 때 손 회전을 구할 점: base4 = 손목·엄지 뿌리 둘·검지 뿌리 (기본, 손가락을 오므려도 덜 돎), paper9 = 9점 모두 (논문)")
    ap.add_argument("--squeeze", type=float, default=None)
    ap.add_argument("--down-only", action="store_true", help="집게는 늘 아래를 보고 돌림만 따라감")
    ap.add_argument("--orient", choices=["twist", "palm"], default="twist",
                    help="집게 방향: twist = 손목을 돌린 만큼 집게가 제 축 둘레로 돎, 향하는 쪽은 처음 그대로 (12/16 기본, 손 9점일 때), "
                         "palm = 손바닥이 향한 쪽으로 집게를 눕힘 (11/23). O 키로 바꿈")
    ap.add_argument("--still-mm", type=float, default=3.0)
    ap.add_argument("--no-steady", action="store_true")
    ap.add_argument("--max-err", type=float, default=25.0, help="두 화면이 이보다(px, 가로 1280 화면 기준) 어긋나면 그 손은 안 씀")
    ap.add_argument("--arm-args", default="--lift 0 --max-speed 0.3 --joint-rate 1.5 --rot-rate 90",
                    help="팔 쪽 속도 제한 (한 대 아이콘과 같은 값)")
    ap.add_argument("--server-args", default="", help="pair_server.py 에 더 줄 것 (예 \"--sim-new-layout\")")
    ap.add_argument("--one-process", action="store_true", help="손 찾기를 따로 떼지 않고 이 프로그램 안에서 (느림)")
    ap.add_argument("--no-pin", action="store_true", help="손 찾기에 코어를 따로 주지 않음")
    ap.add_argument("--fake-video", default=None, help=argparse.SUPPRESS)       # 시험: 미리 그린 두 카메라 영상 (JSON)
    ap.add_argument("--server-python", default=None, help="팔 쪽 파이썬 (기본: 시뮬이면 이 파이썬, 실물이면 agx-bus 가 깔린 것)")
    ap.add_argument("--no-sim-viewer", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "data"))
    ap.add_argument("--status", default=None, metavar="폴더", help="상태(status.json)와 화면(view.jpg)을 남김 — 확인용")
    ap.add_argument("--run-seconds", type=float, default=None, help=argparse.SUPPRESS)
    return ap.parse_args(argv)


# ───────── 보정 ─────────
def lens(cam, w, h):
    """12/3: 렌즈 보정 (intrinsics.py) → (K, dist) 또는 None."""
    K, dist = intrinsics.load(cam, w, h)
    return None if K is None else (K, dist)


def with_lens(c, intr):
    """렌즈 값 없이 푼 보정을 렌즈 값으로 다시 푼다 (화면 모서리는 그대로, 초점·휨만 바꿈)."""
    if c is None or intr is None or c.focal_source == "intrinsics":
        return c
    try:
        return TableCalib(c.img_pts, c.w, c.h, K=intr[0], dist=intr[1])
    except RuntimeError:
        return c


def same_cams(d, cam, cam2):
    """저장된 보정이 이 두 카메라 것인지: USB 자리가 적혀 있으면 그것으로 (12/3: 다시 꽂으면 번호가 0, 2 → 1, 2 로 바뀜), 없으면 번호로."""
    if d.get("cam_key") and d.get("cam2_key"):
        return d["cam_key"] == intrinsics.cam_key(cam) and d["cam2_key"] == intrinsics.cam_key(cam2)
    return d.get("cam", cam) == cam and d.get("cam2", cam2) == cam2


def load_calibs(w, h, cam, cam2):
    """두 카메라 종이 보정: calib_pair.json 과 calib.json(한 대 조종·cam_check) 중 나중에 저장한 것. 돌려줌 (c1, c2, 어디서, 믿을 만한지)."""
    files = [f for f in (CALIB_PAIR, CALIB) if os.path.exists(f)]
    for f in sorted(files, key=os.path.getmtime, reverse=True):
        try:
            with open(f, encoding="utf-8") as fh:
                d = json.load(fh)
            t1, t2 = d.get("table"), d.get("table2")
            if t1 and t2 and t1["w"] == w and t1["h"] == h and t2["w"] == w and t2["h"] == h and same_cams(d, cam, cam2):
                c1 = with_lens(TableCalib.from_dict(t1), lens(cam, w, h))
                c2 = with_lens(TableCalib.from_dict(t2), lens(cam2, w, h))
                return c1, c2, os.path.basename(f), d.get("paper_source") == "cam_check"
        except (OSError, ValueError, KeyError) as e:
            print(f"[보정] {os.path.basename(f)} 을 못 읽음 ({e})")
    return None, None, None, False


def resolve_cams(cam, cam2):
    """12/3: 부탁한 번호의 카메라가 없으면 (다시 꽂아 번호가 바뀜) 보정 파일에 적힌 USB 자리로 찾고, 그래도 없으면 영상 나오는 두 대."""
    if os.name == "nt" or (os.path.exists(f"/dev/video{cam}") and os.path.exists(f"/dev/video{cam2}")):
        return cam, cam2
    from cam_check import capture_nodes
    nodes = capture_nodes()
    by_key = {intrinsics.cam_key(i): i for i in nodes}
    for f in (CALIB_PAIR, CALIB):
        try:
            d = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if d.get("cam_key") in by_key and d.get("cam2_key") in by_key:
            return by_key[d["cam_key"]], by_key[d["cam2_key"]]
    if len(nodes) >= 2:
        return nodes[0], nodes[1]
    return cam, cam2


def save_calibs(c1, c2, a, source="auto"):
    with open(CALIB_PAIR, "w", encoding="utf-8") as f:
        json.dump({"table": c1.to_dict() if c1 else None, "table2": c2.to_dict() if c2 else None, "cam": a.cam, "cam2": a.cam2,
                   "cam_key": intrinsics.cam_key(a.cam), "cam2_key": intrinsics.cam_key(a.cam2),
                   "paper_source": source, "saved": time.strftime("%Y-%m-%d %H:%M:%S")}, f, indent=1)


coverage = hand_space_coverage


def say_coverage(c1, c2):
    cov = coverage(c1, c2)
    low = [s for s in SIDES if cov[s] < 0.8]
    print("[카메라 자리] 두 손이 움직일 자리 가운데 두 카메라에 같이 보이는 곳: 왼손 쪽 %.0f%%, 오른손 쪽 %.0f%%" % (cov["left"] * 100, cov["right"] * 100))
    if low:
        print("             80% 가 안 됩니다. 두 카메라에 같이 보이는 곳에서만 손을 잡습니다 (한 카메라만 보면 놓침 → 팔이 섰다 갔다 함).")
        for k, c in enumerate((c1, c2)):
            _, ko, miss = aim_hint(c)
            print(f"             카메라 {k + 1}: 손 자리의 {miss * 100:.0f}% 가 화면 밖 → {ko}")
        print("             cam_check.py 로 화면을 보며 맞추면 % 가 바로 나옵니다 (종이 + 가 화면 가운데 오게)")
    return cov


# ───────── 손 두 개 → 팔 두 대에 보낼 것 ─────────
class HandSide:
    """한 손: 거르기, 따라가기 켜짐, 놓친 시간."""

    def __init__(self, a, side):
        self.side = side
        self.smooth = Smoother(steady=not a.no_steady, still_m=a.still_mm / 1000.0)
        self.follow = False
        self.meas = self.raw = None
        self.mismatch = None

    def feed(self, t, raw):
        self.raw = raw
        self.meas = self.smooth(t, raw)
        return self.meas

    def lost_for(self, t):
        return 0.0 if self.smooth.lost_since is None else t - self.smooth.lost_since


def hand_packet(meas, down_only):
    if meas is None:
        return None
    out = [round(float(v), 5) for v in meas["pinch"]] + [round(meas["yaw"], 4), round(meas["gap"], 4)]
    if meas.get("normal") is not None and not down_only:
        out += [round(float(v), 4) for v in meas["normal"]] + [round(float(v), 4) for v in meas["axis"]]
    return out


def raw_packet(r):
    """기록 중일 때 함께 보낼 손 21점 원본 (나중에 다른 방식으로 다시 풀 수 있게)."""
    if r is None:
        return {}
    d = {"l2": [round(float(v), 1) for v in np.ravel(r["h1"]["img_px"])], "l3": [round(float(v), 4) for v in np.ravel(r["h1"]["world"])],
         "l2b": [round(float(v), 1) for v in np.ravel(r["h2"]["img_px"])], "t3": [round(float(v), 4) for v in np.ravel(r["tab21"])],
         "lb": r["h1"]["label"], "hr": [round(float(v), 5) for v in r["pinch"]] + [round(r["yaw"], 4), round(r["gap"], 4)]}
    return d


class HandWorker:
    """카메라 하나의 손 찾기 일꾼 (12/1 렉 줄이기): 새 사진이 올 때마다 바로 손을 찾아 둔다.
    전에는 두 카메라 찾기 → 손 맞추기 → 그리기를 한 줄로 해서 사진을 절반쯤 버렸다 (초당 19~23번, 사진 나이 60 ms)."""

    def __init__(self, grab, tracker, cond):
        self.grab, self.tracker, self.cond = grab, tracker, cond
        self.out = (None, None, -1, None)                      # 사진, 찍힌 때, 몇 번째, 손
        self.error = None
        self.running = True
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def _run(self):
        seen = -1
        while self.running:
            f, tf, n = self.grab.latest_with_time()
            if f is None or n == seen:
                time.sleep(0.002)
                continue
            seen = n
            try:
                d = self.tracker.detect(f, tf * 1000)
            except Exception as e:                             # noqa: BLE001 — 멈추면 사진이 낡아져 손이 없는 것으로 된다 (팔 멈춤)
                self.error = e
                print(f"[손 찾기] 멈춤: {e}")
                return
            with self.cond:
                self.out = (f, tf, n, d)
                self.cond.notify()

    def close(self):
        self.running = False
        self.th.join(timeout=1.0)
        if not self.th.is_alive():
            self.tracker.close()


def pair_ready(new, stamps, since):
    """두 카메라의 새 결과를 지금 같이 잴까. 찍힌 때가 반 박자 안이면 바로, 아니면 조금 기다렸다가."""
    if not any(new):
        return False
    if all(x is not None for x in stamps) and abs(stamps[0] - stamps[1]) <= SKEW_S:
        return True
    return since > WAIT_S


class PaperWatch:
    """종이 찾기를 뒤에서 (한 장에 20 ms 넘게 걸려 화면이 끊겼음, 12/1). feed 는 바로 돌아오고, 다 찾았으면 모서리를 준다."""

    def __init__(self, hfov, intr=None):
        self.intr = intr
        self.finder, self.pool = PaperFinder(hfov, need=6, every=1, intr=intr), ThreadPoolExecutor(max_workers=1)
        self.fut, self.gen, self.fut_gen = None, 0, 0

    @property
    def last(self):
        return self.finder.last

    def reset(self):
        self.gen += 1                                          # 찾던 중인 옛 결과는 버린다
        self.finder = PaperFinder(self.finder.hfov, need=6, every=1, intr=self.intr)

    def feed(self, frame):
        out = None
        if self.fut is not None and self.fut.done():
            fut, self.fut = self.fut, None
            if self.fut_gen == self.gen:
                out = fut.result()
        if self.fut is None and out is None:
            self.fut, self.fut_gen = self.pool.submit(self.finder.feed, frame.copy()), self.gen
        return out

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)


def start_arms(a):
    """팔 쪽 프로그램을 켠다 (따로 켤 것 없음)."""
    real = a.robot in ("agxbus", "sdk")
    py = a.server_python or (ARM_PY if real and os.path.exists(ARM_PY) else sys.executable)
    cmd = [py, "-u", os.path.join(HERE, "pair_server.py"), "--robot", a.robot, "--arm-gap", str(a.arm_gap), "--scene", a.scene,
           "--can-left", a.can_left, "--can-right", a.can_right, "--out", a.out, "--parent", str(os.getpid()), "--arm-args", a.arm_args]
    if a.robot == "sim" and not a.no_sim_viewer:
        cmd.append("--sim-viewer")
    cmd += shlex.split(a.server_args or "")
    return subprocess.Popen(cmd, cwd=HERE)


def wait_arms_ready(proc, links, limit=600.0):
    """12/18: 실물이면 팔 쪽 안전 안내에서 Enter 를 받을 때까지 카메라 창을 띄우지 않는다.
    창이 먼저 뜨면 키보드가 카메라 창으로 가서, Enter 를 눌러도 팔 쪽은 계속 기다렸다 (12/18 실물 한 대)."""
    for lk in links.values():                     # 전에 와 있던 답장은 버림
        lk.poll()
    t0, said = time.monotonic(), False
    while time.monotonic() - t0 < limit:
        if proc.poll() is not None:
            raise SystemExit("[팔] 팔 쪽 프로그램이 끝났습니다 (위에 나온 오류를 보세요)")
        for lk in links.values():
            lk.send(hand=None, follow=0, rec=0)
        time.sleep(0.2)
        for lk in links.values():
            lk.poll()
        if all(lk.last_rx is not None and lk.last_rx > t0 for lk in links.values()):     # 기다리기 시작한 뒤 온 답장만
            print("[팔] 팔 쪽이 준비됨 → 카메라 창을 띄웁니다")
            return
        if not said and time.monotonic() - t0 > 1.0:
            print("\n[팔] 이 터미널을 클릭하고 Enter 를 누르면 카메라 창이 뜹니다 (팔 쪽 안전 안내를 기다리는 중)")
            said = True
    raise SystemExit("[팔] %.0f초 동안 팔 쪽이 준비되지 않아 그만둡니다" % limit)


def main(argv=None):
    a = parse(argv)
    if not a.fake_video:
        c_, c2_ = resolve_cams(a.cam, a.cam2)
        if (c_, c2_) != (a.cam, a.cam2):
            print(f"[카메라] {a.cam}, {a.cam2} 번이 없어서 {c_}, {c2_} 번을 씁니다 (다시 꽂으면 번호가 바뀝니다)")
            a.cam, a.cam2 = c_, c2_
    kin = PiperKin()
    real = a.robot in ("agxbus", "sdk")
    proc = start_arms(a)
    arm_of = {"left": "right", "right": "left"} if a.swap else {"left": "left", "right": "right"}     # 손 → 팔
    links = {s: Link(f"127.0.0.1:{PORTS[s]}") for s in SIDES}                                          # 팔마다
    try:
        if real:
            wait_arms_ready(proc, links)
        run(a, kin, real, proc, arm_of, links)
    finally:
        for _ in range(5):                                   # 팔 쪽에 "끝" (팔 멈춤·기록 저장)
            for s in SIDES:
                links[s].send(hand=None, follow=0, rec=0, bye=1)
            time.sleep(0.02)
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.terminate()
        for lk in links.values():
            lk.close()
        cv2.destroyAllWindows()


def run(a, kin, real, proc, arm_of, links):
    cv2.setNumThreads(1)                                       # 여러 쓰레드로 나누면 기다리느라 CPU 만 더 씀 (375 → 258%, 12/1)
    cond = threading.Condition()
    if a.one_process:
        grab = [CamGrabber(i, a.width, a.height, mjpg=True, fps=30, lock_focus_after=None if a.af else 3.0,
                           focus=None if a.af else intrinsics.focus(i, a.width, a.height), auto_bright=True) for i in (a.cam, a.cam2)]
        t_wait = time.monotonic()
        while any(g.ok and g.latest() is None for g in grab) and time.monotonic() - t_wait < 5.0:
            time.sleep(0.05)
        for g, i in zip(grab, (a.cam, a.cam2)):
            if not g.ok or g.latest() is None:
                raise SystemExit(f"카메라 {i} 을 못 엶 (두 손은 카메라 두 대가 꼭 있어야 함. 번호: 리눅스는 보통 0 과 2)")
        shapes = [g.latest().shape[:2] for g in grab]
        workers = [HandWorker(g, HandTracker("right"), cond) for g in grab]
    else:
        grab = []
        fv = json.loads(a.fake_video) if a.fake_video else None
        cores = core_groups()
        pin = len(cores) >= 4 and not a.no_pin                 # 코어가 넷이면: 카메라 둘에 하나씩, 나머지는 화면·팔·시뮬
        one_cpu = os.environ.get("PIN_MODE") == "one"
        workers = [CamProc(i, a.width, a.height, cond, a.af, None if fv is None else dict(fv, cam=k),
                           (cores[-1 - k][:1] if one_cpu else cores[-1 - k]) if pin else None)
                   for k, i in enumerate((a.cam, a.cam2))]
        if pin and os.environ.get("PIN_MODE", "both") == "both":
            rest = [c for g in cores[:-2] for c in g]
            for pid in (os.getpid(), proc.pid):
                try:
                    for tid in os.listdir(f"/proc/{pid}/task"):
                        os.sched_setaffinity(int(tid), rest)
                except OSError:
                    pass
        t_end = time.monotonic() + 20.0
        shapes = [w.wait_open(t_end) for w in workers]
        bad = [w for w, sh in zip(workers, shapes) if sh is None]
        if bad:
            why = ", ".join(w.error or f"카메라 {w.index} 이 20초 안에 안 켜짐" for w in bad)
            for w in workers:
                w.close()
            raise SystemExit(f"{why} (두 손은 카메라 두 대가 꼭 있어야 함. 번호: 리눅스는 보통 0 과 2. 다른 프로그램이 카메라를 쓰고 있지 않은지)")
    H, W = shapes[0]
    if tuple(shapes[1]) != (H, W):
        raise SystemExit("두 카메라 크기가 다름")
    print(f"[카메라] {a.cam} 과 {a.cam2}, {W}x{H}" + (" (손 찾기 한 프로그램)" if a.one_process else " (손 찾기는 카메라마다 따로)"))
    c1, c2, src, trusted = load_calibs(W, H, a.cam, a.cam2)
    calib = [c1, c2]
    intr = [lens(a.cam, W, H), lens(a.cam2, W, H)]
    print("[렌즈] " + ", ".join(f"카메라 {c}: " + (f"보정됨 (초점 {v[0][0, 0]:.0f} px, 휨 k1 {v[1][0]:+.3f})" if v else "보정 없음 (intrinsics.py)")
                               for c, v in zip((a.cam, a.cam2), intr)))
    finders = [PaperWatch(a.hfov, intr[0]), PaperWatch(a.hfov, intr[1])]
    if c1 is not None:
        print(f"[보정] {src} 불러옴" + (" (cam_check 로 확인한 것이라 다시 찾지 않음)" if trusted else " (켠 뒤 4초 동안 종이 자리를 다시 확인)"))
        say_coverage(c1, c2)
    recheck_until = time.monotonic() + 4.0 if c1 is not None and not trusted else None
    warn_until = time.monotonic() + 8.0 if trusted else None  # 사람이 확인한 보정은 바꾸지 않고, 종이가 많이 다른 데 보이면 알리기만
    moved_px = [0.0, 0.0]
    points = a.points
    grip_mode = "pinch" if points == "paper9" else a.grip
    squeeze_by = dict(GRIP_SQUEEZE)
    if a.squeeze is not None:
        squeeze_by[grip_mode] = a.squeeze
    squeeze = squeeze_by[grip_mode]
    follow_grip = follow_yaw = True
    orient = a.orient                                   # 12/16 O 키: twist ↔ palm
    pair = None
    hs = {s: HandSide(a, s) for s in SIDES}                   # 손마다
    seen = None                                               # 12/11 마지막으로 잰 손 (시각, 결과): 그리기는 이것으로 (새 사진 짝이 없는 박자에도 손이 보이게)
    tally = {s: [0, 0, 0, 0] for s in SIDES}                   # 12/2: 손마다 잡힘 / 1번 카메라에만 / 2번에만 / 안 보임 (장면 수)
    rec_req, disc_n, home_n, nl_n, halt_n = False, 0, 0, 0, 0
    seen_msg = {s: None for s in SIDES}
    rec_mis = None
    msg, msg_t = "", 0.0
    win = "PiPER two arms"
    cv2.namedWindow(win)
    scale = DISP_H / H
    t_prev, fps, t_start = time.monotonic(), 0.0, time.monotonic()
    n_seen = [-1, -1]
    frames, dets = [None, None], [None, None]
    status_t = t_draw = t_fuse = t_paper = 0.0
    if a.status:
        os.makedirs(a.status, exist_ok=True)

    def stop_all(text=None):
        nonlocal msg, msg_t
        for h in hs.values():
            h.follow = False
        if text:
            msg, msg_t = text, time.monotonic()

    # 12/27 보내기와 창 그리기를 나눔: control 쓰레드 = 손 재기·팔 소식·보내기, 메인 = 창·키 (창 함수는 메인에서만 불러야 함)
    lock = threading.Lock()                                    # 아래 값들을 두 쪽이 같이 씀
    stepped, done = threading.Event(), threading.Event()
    ctl_err, ui_slow = [], []
    ui_t = time.monotonic()                                    # 창·키가 마지막으로 돈 때
    ready, st, conn = False, {s: None for s in SIDES}, {s: False for s in SIDES}

    def wait_hands():
        nonlocal t_fuse
        t = time.monotonic()
        # 두 카메라의 손 찾기 결과가 짝이 맞을 때까지 (40 ms 넘게 안 오면 그대로 돈다: 연결 유지)
        t_lim = t + 0.04
        with cond:
            while True:
                outs = [w.out for w in workers]
                new = [outs[i][0] is not None and outs[i][2] != n_seen[i] for i in (0, 1)]
                t = time.monotonic()
                fuse = pair_ready(new, [o[1] for o in outs], t - t_fuse)
                if fuse or t >= t_lim:
                    break
                cond.wait(min(t_lim - t, max(0.002, WAIT_S - (t - t_fuse)) if any(new) else 0.04))
        if not fuse:
            new = [False, False]
        else:
            t_fuse = t
        return outs, new, fuse

    def step(outs, new, fuse):
        """한 박자: 종이 보정 → 두 손 재기 → 팔 소식 → 보내기 (lock 을 잡고 부름)."""
        nonlocal t_prev, fps, pair, msg, msg_t, recheck_until, warn_until, t_paper, seen, rec_req, rec_mis, ready, st, conn
        t = time.monotonic()
        for i in (0, 1):
            if new[i]:
                frames[i], _, n_seen[i], dets[i] = outs[i]
        fresh_ok = [o[1] is not None and t - o[1] < 0.3 for o in outs]
        for i in (0, 1):
            if not fresh_ok[i]:
                dets[i] = None                                 # 사진이 0.3초 넘게 안 옴 (선이 빠짐): 옛 손을 쓰지 않음
        t = time.monotonic()
        if fuse:                                               # 손을 잰 횟수 (초당)
            dt, t_prev = t - t_prev, t
            fps = 0.9 * fps + 0.1 / max(dt, 1e-3)
        any_follow = any(h.follow for h in hs.values())
        # ── 종이 보정 ──
        for i in (0, 1):
            if new[i] and (calib[i] is None or (recheck_until is not None and not any_follow)):
                found = finders[i].feed(frames[i])
                if found is not None:
                    moved = None if calib[i] is None else float(np.max(np.linalg.norm(found - calib[i].img_pts, axis=1)))
                    if moved is None or moved > 8.0 * px_scale(W):           # 12/16: 1280 화면 기준 px
                        try:
                            calib[i] = TableCalib(found, W, H, a.hfov) if intr[i] is None else TableCalib(found, W, H, K=intr[i][0], dist=intr[i][1])
                        except RuntimeError:
                            finders[i].reset()
                            continue
                        pair = None
                        print(f"[보정] 카메라 {i + 1} 종이 찾음" + (f" (움직였음 {moved:.0f} px)" if moved else "")
                              + f": 초점 {calib[i].f:.0f}px, 카메라 자리 {np.round(calib[i].cam_pos * 100).astype(int).tolist()} cm")
                        msg, msg_t = f"camera {i + 1}: paper found", t
                        if all(c is not None for c in calib):
                            save_calibs(calib[0], calib[1], a)
                            cov = say_coverage(*calib)
                            if min(cov.values()) < 0.8:
                                msg, msg_t = "cameras see only L %.0f%% R %.0f%% of hand space: move them back/up" % (cov["left"] * 100, cov["right"] * 100), t
        if recheck_until is not None and t > recheck_until:
            recheck_until = None
        if warn_until is not None:
            look = t - t_paper > 0.4                           # 알리기만 하는 것이라 천천히 (CPU 아끼기)
            if look and fuse:
                t_paper = t
            for i in (0, 1):
                if look and new[i] and calib[i] is not None and moved_px[i] == 0.0:
                    found = finders[i].feed(frames[i])
                    if found is not None:
                        moved_px[i] = max(0.1, float(np.max(np.linalg.norm(found - calib[i].img_pts, axis=1))))
            if t > warn_until or any_follow:
                warn_until = None
                far = [i + 1 for i in (0, 1) if moved_px[i] > 25 * px_scale(W)]
                for f in finders:
                    f.reset()
                if far:
                    print(f"[보정] 카메라 {far} 에서 종이가 저장된 자리와 다른 데 보입니다 ({', '.join(f'{v:.0f} px' for v in moved_px)})."
                          " 카메라나 종이를 옮겼으면 C 로 다시 찾거나 cam_check.py 로 다시 맞추세요")
                    msg, msg_t = "paper looks moved in camera " + ",".join(map(str, far)) + ": press C to find it again", t
        ready = all(c is not None for c in calib)
        if ready and pair is None:
            pair = HandPair(calib[0], calib[1], grip_mode, a.max_err, points=points, rot=a.rot)
            for h in hs.values():
                h.smooth.reset()
        # ── 두 손 재기 ──
        got = {}
        if ready and fuse:
            l1 = dets[0].get("all", []) if dets[0] else []
            l2 = dets[1].get("all", []) if dets[1] else []
            got = pair(l1, l2, t, locked=any_follow)
            seen = (t, got)
            for s in SIDES:
                hs[s].feed(t, got.get(s))
                if t - t_start > 3.0:
                    tally[s][0 if s in got else pair.only.get(s, 3)] += 1
        elif not all(fresh_ok):                                # 카메라가 멈췄으면 손도 없는 것으로 (옛 손 값을 계속 보내지 않게)
            for s in SIDES:
                hs[s].feed(t, None)
        # ── 팔에서 온 소식 ──
        st = {s: links[s].poll() for s in SIDES}
        conn = {s: links[s].connected for s in SIDES}
        for s in SIDES:                                        # s = 팔
            if st[s] and st[s].get("msg_n") != seen_msg[s]:
                if seen_msg[s] is not None and st[s].get("msg"):
                    msg, msg_t = f"{s} arm: {st[s]['msg']}", t
                seen_msg[s] = st[s].get("msg_n")
        for hand in SIDES:
            s, h = arm_of[hand], hs[hand]
            if h.follow and h.lost_for(t) > LOST_S:
                h.follow = False
                msg, msg_t = f"{hand} hand lost > 1 s: {s} arm stopped (SPACE twice, or {'1' if hand == 'left' else '2'})", t
            if conn[s] and st[s]:                              # 팔 쪽이 스스로 껐으면 여기도 끔
                if bool(st[s].get("follow")) != h.follow:
                    h.mismatch = h.mismatch or t
                    if t - h.mismatch > 0.7:
                        h.follow, h.mismatch = False, None
                else:
                    h.mismatch = None
        if conn["left"] and st["left"]:
            if bool(st["left"].get("rec")) != rec_req:
                rec_mis = rec_mis or t
                if t - rec_mis > 1.5:
                    rec_req, rec_mis = False, None
            else:
                rec_mis = None
        if t - ui_t > UI_STOP_S and any(h.follow for h in hs.values()):
            stop_all("window was stuck: both arms stopped (SPACE again)")
            print(f"[화면] 창이 {UI_STOP_S:.0f}초 넘게 멈춰 있어 키로 멈출 수 없으므로 두 팔 따라가기를 껐습니다")
        # ── 보내기 ──
        for hand in SIDES:
            s, h = arm_of[hand], hs[hand]
            extra = raw_packet(h.raw) if (rec_req and h.raw is not None) else {}
            if links[s].seq % 30 == 0 and ready:
                extra["cal"] = {"table": calib[0].to_dict(), "table2": calib[1].to_dict(), "grip": grip_mode, "points": points, "rot": a.rot, "hand": hand, "solver": "stereo_pair"}
            links[s].send(hand=hand_packet(h.meas, a.down_only), follow=int(h.follow and ready), rec=int(rec_req), grip=int(follow_grip),
                          yawf=int(follow_yaw), sq=round(squeeze, 4), ygm=GRIP_YGM[grip_mode],
                          ypref=round(math.radians(-60 if hand == "right" else 60), 4), disc=disc_n, home=home_n, nl=nl_n, halt=halt_n, bye=0,
                          gm=int(grip_mode == "pinch"), src=(2 if h.raw is not None else 0),
                          om=orient, tw=(None if h.meas is None or h.meas.get("twist") is None else round(float(h.meas["twist"]), 4)), **extra)

    def compose(t):
        """화면 한 장 만들기 (lock 을 잡고 부름)."""
        dw = int(W * scale)

        def shrink(f, w, h):                                   # 먼저 줄이고 뒤집는다 (큰 사진을 복사하지 않음)
            return cv2.flip(cv2.resize(f, (w, h)), 1)

        def to_disp(pts, k):                                   # 원래 사진 점 → 거울로 뒤집어 줄인 화면 점
            pts = np.asarray(pts, np.float64).reshape(-1, 2)
            return np.stack([(W - 1 - pts[:, 0]) * k, pts[:, 1] * k], axis=1)
        disp = shrink(frames[0], dw, DISP_H) if frames[0] is not None else np.zeros((DISP_H, dw, 3), np.uint8)
        # 12/11: 손은 이 박자에 새로 잰 것이 없어도 0.15초 안에 잰 것을 그린다 (예전에는 사진 짝이 맞은 박자에만 그려서 손 그림이 깜빡였다)
        got = seen[1] if seen is not None and t - seen[0] < 0.15 else {}
        for hand in SIDES:
            if hand in got:
                draw_hand_points(disp, to_disp(got[hand]["h1"]["img_px"], scale), COL[hand], points, grip_mode)
                m = hs[hand].meas
                G = grip_points(m, a.down_only, orient) if m is not None and calib[0] is not None else None
                if G is not None:                              # 12/11 손이 가리키는 집게 점 (선으로 이음)
                    g = np.round(to_disp(calib[0].project(G), scale)).astype(int)
                    for a_, b_ in GRIP_PTS_EDGES:
                        cv2.line(disp, tuple(g[a_]), tuple(g[b_]), GRIP_COL, 2, cv2.LINE_AA)
                    for q_ in g:
                        cv2.circle(disp, tuple(q_), 4, GRIP_COL, -1, cv2.LINE_AA)
        if calib[0] is not None:
            cv2.polylines(disp, [to_disp(calib[0].project(CORNERS_TABLE), scale).astype(np.int32)], True, (255, 200, 0), 2)
            cv2.drawMarker(disp, tuple(to_disp(calib[0].project([[0, 0, 0]]), scale)[0].astype(int)), (0, 200, 255), cv2.MARKER_CROSS, 16, 2)
        elif finders[0].last is not None:
            cv2.polylines(disp, [np.round(to_disp(finders[0].last, scale)).astype(np.int32)], True, (0, 0, 255), 2)
        for hand in SIDES:                                     # 손 이름표
            if hand in got:
                x, y = to_disp(got[hand]["h1"]["img_px"], scale)[0].astype(int)
                cv2.putText(disp, hand.upper() + ("*" if hs[hand].follow else ""), (max(0, x - 25), min(DISP_H - 6, y + 22)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, COL[hand], 2)
        if frames[1] is not None:
            iw = dw // 3
            ih = int(iw * H / W)
            k2 = iw / W
            v2 = shrink(frames[1], iw, ih)
            for hand in SIDES:
                if hand in got:
                    draw_hand_points(v2, to_disp(got[hand]["h2"]["img_px"], k2), COL[hand], points, grip_mode, thin=True)
            if calib[1] is not None:
                cv2.polylines(v2, [to_disp(calib[1].project(CORNERS_TABLE), k2).astype(np.int32)], True, (255, 200, 0), 1)
            elif finders[1].last is not None:
                cv2.polylines(v2, [np.round(to_disp(finders[1].last, k2)).astype(np.int32)], True, (0, 0, 255), 1)
            y0, x0 = DISP_H - ih - 6, dw - iw - 6
            disp[y0:y0 + ih, x0:x0 + iw] = v2
            cv2.rectangle(disp, (x0 - 1, y0 - 1), (x0 + iw, y0 + ih), (255, 255, 255), 1)
        lines = []
        if not ready:
            miss = [str(i + 1) for i in (0, 1) if calib[i] is None]
            lines = ["looking for the paper in camera " + " and ".join(miss) + " ... keep hands and things off it",
                     "(not found? run cam_check.py and click the corners)"]
        else:
            for hand in SIDES:
                m = hs[hand].meas
                if m is None:
                    k = pair.only.get(hand)
                    lines.append(f"{hand.upper():5s} hand: only camera {k} sees it - bring it to the middle (or aim cameras: cam_check)" if k else
                                 f"{hand.upper():5s} hand not found" + (f" ({pair.why})" if pair.why and hand not in got else ""))
                else:
                    p = m["pinch"] * 100
                    lines.append(f"{hand.upper():5s} x {p[0]:+5.1f} y {p[1]:+5.1f} z {p[2]:4.1f} cm  grip {m['gap'] * 1000:3.0f} mm  err {pair.err[hand] or 0:.0f} px")
            if all(hs[s].meas is not None for s in SIDES):
                d_h = float(np.linalg.norm(hs["left"].meas["pinch"] - hs["right"].meas["pinch"]))
                txt = f"hands apart {d_h * 100:.0f} cm"
                if all(conn[s] and st[s] for s in SIDES):
                    tips = {s: kin.fk(np.array(st[s]["q"], float))[0] + np.array([0, (1 if s == "left" else -1) * st[s].get("gap", a.arm_gap) / 2, 0]) for s in SIDES}
                    txt += f", grippers apart {np.linalg.norm(tips['left'] - tips['right']) * 100:.0f} cm (same is easiest)"
                lines.append(txt)
            lines.append(f"{fps:4.1f} fps  SPACE both  1 left  2 right  R rec  B start pose  TAB {MODE_NAME[(points, grip_mode)]}")
            lines.append(f"G grip:{'on' if follow_grip else 'off'} Y yaw:{'on' if follow_yaw else 'off'} O turn:{ORIENT_NAME[orient]} [ ] squeeze {squeeze * 1000:.0f}mm  X delete  N new layout  C paper  Q quit")
        for i, w in enumerate(workers):
            if w.error is not None:
                lines.append(f"camera {i + 1}: hand finder stopped - press Q and start again")
        if msg and t - msg_t < 6:
            lines.append(msg)
        for i, s_ in enumerate(lines):
            cv2.putText(disp, s_, (10, 24 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (0, 0, 0), 3)
            cv2.putText(disp, s_, (10, 24 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
        hand_of = {v: k for k, v in arm_of.items()}
        states = {}
        for s in SIDES:
            if conn[s] and st[s]:
                states[s] = {"q": st[s]["q"], "tgt": st[s]["tgt"], "w": st[s].get("w"), "follow": bool(st[s].get("follow")),
                             "hand": hs[hand_of[s]].meas is not None}
        alive = proc.poll() is None
        dist = st["left"].get("dist") if conn["left"] and st["left"] else None
        ex = []
        if not alive:
            ex = ["!arm program stopped - see the terminal", "!press Q and start again"]
        elif not all(conn.values()):
            ex = ["starting the arms..." + (" (press Enter in the terminal)" if real else "")]
        else:
            ex = [("!REAL ARMS" if real else "sim arms (MuJoCo, not real)" if a.robot == "sim" else "preview arms"),
                  ("recording both arms" if st["left"].get("rec") else f"saved {st['left'].get('eps', 0)}")]
            if st["left"].get("arm_contact"):
                ex.append(f"!arms touched {st['left']['arm_contact']} times")
        panel = pair_panel(kin, states, a.arm_gap, dist, bool(st["left"] and st["left"].get("rec")), ex)
        board = np.hstack([disp, panel])
        return board, alive, dist

    def on_key(key, t, can_start):
        nonlocal msg, msg_t, halt_n, rec_req, disc_n, home_n, nl_n, follow_grip, follow_yaw, orient, squeeze, points, grip_mode, pair, calib, ready, recheck_until
        any_follow = any(h.follow for h in hs.values())
        if key == ord(" "):
            if any_follow:
                stop_all("both arms stopped")
            elif any(conn[s] and st[s].get("homing") for s in SIDES):
                halt_n += 1                                    # 처음 자세로 가는 중이면 그 자리에 멈춤 (손이 안 보여도 됨)
                stop_all("start pose move stopped (SPACE again to follow)")
            elif not can_start:
                msg, msg_t = "window was stuck: press SPACE again to follow", t
            elif ready:
                on = [s for s in SIDES if hs[s].meas is not None and conn[arm_of[s]]]
                for s in on:
                    hs[s].follow = True
                    hs[s].smooth.reset()
                if len(on) == 2:
                    msg, msg_t = "both arms follow", t
                else:
                    msg, msg_t = ("only the " + on[0] + " hand is seen: only that arm follows" if on else "no hand seen: show both hands"), t
        elif key in (ord("1"), ord("2")):
            hand = "left" if key == ord("1") else "right"
            h = hs[hand]
            if h.follow:
                h.follow = False
            elif not can_start:
                msg, msg_t = f"window was stuck: press {chr(key)} again to follow", t
            elif ready and h.meas is not None:
                h.follow = True
                h.smooth.reset()
            else:
                msg, msg_t = f"{hand} hand not seen", t
        elif key == ord("r"):
            rec_req = not rec_req
        elif key == ord("x"):
            disc_n += 1
        elif key == ord("b"):
            stop_all("both arms going to start pose (SPACE stops)")
            home_n += 1
        elif key == ord("n"):
            nl_n += 1
        elif key == ord("g"):
            follow_grip = not follow_grip
        elif key == ord("y"):
            follow_yaw = not follow_yaw
        elif key == ord("o"):
            orient = "palm" if orient == "twist" else "twist"
            stop_all(f"turn: {ORIENT_NAME[orient]}" + ("  (stopped - SPACE to resume)" if any_follow else ""))
        elif key == ord("["):
            squeeze = max(0.0, squeeze - 0.005)
        elif key == ord("]"):
            squeeze = min(0.05, squeeze + 0.005)
        elif key in GRIP_KEYS:
            squeeze_by[grip_mode] = squeeze
            k_ = HAND_MODES.index((points, grip_mode)) if (points, grip_mode) in HAND_MODES else -1
            points, grip_mode = HAND_MODES[(k_ + 1) % len(HAND_MODES)]
            squeeze = squeeze_by[grip_mode]
            if pair is not None:
                pair.set_mode(grip_mode, points)
            for h in hs.values():
                h.smooth.reset()
            stop_all(f"hand: {MODE_NAME[(points, grip_mode)]}" + ("  (stopped - SPACE to resume)" if any_follow else ""))
        elif key == ord("c"):
            stop_all("looking for the paper again")
            calib = [None, None]
            for f in finders:
                f.reset()
            pair, ready = None, False
            recheck_until = None

    def control():
        try:
            while not done.is_set():
                got_new = wait_hands()
                with lock:
                    step(*got_new)
                stepped.set()
        except BaseException as e:                             # noqa: BLE001 — 메인이 받아서 끝낸다. 보내기가 끊기므로 팔은 0.5초 뒤 멈춤
            ctl_err.append(e)
            stepped.set()

    hold_until = 0.0
    ctl = threading.Thread(target=control, daemon=True)
    ctl.start()
    try:
        while True:
            stepped.wait(0.04)
            stepped.clear()
            if ctl_err:
                raise ctl_err[0]
            t = time.monotonic()
            with cond:
                behind = any(w.out[2] != n_seen[i] for i, w in enumerate(workers))
            if t - t_draw < (0.1 if behind else DRAW_S):       # 손 재기가 밀리면 덜 그림
                continue
            t_draw = t
            info = None
            with lock:
                board, alive, dist = compose(t)
                if a.status and t - status_t > 0.25:
                    status_t = t
                    info = {"fps": round(fps, 1), "ready": ready, "conn": conn, "got": {s: (np.round(hs[s].meas["pinch"] * 100, 1).tolist() if hs[s].meas else None) for s in SIDES},
                            "follow": {s: hs[s].follow for s in SIDES}, "dist": dist, "rate": {s: (st[s] or {}).get("rate") for s in SIDES},
                            "msg": msg if t - msg_t < 6 else "", "why": pair.why if pair else ""}
            took = [(time.monotonic(), "그림 만들기")]
            cv2.imshow(win, board)
            took.append((time.monotonic(), "imshow"))
            if info is not None:
                with open(os.path.join(a.status, "status.tmp"), "w") as f:
                    json.dump(info, f)
                os.replace(os.path.join(a.status, "status.tmp"), os.path.join(a.status, "status.json"))
                cv2.imwrite(os.path.join(a.status, "view.tmp.jpg"), board)
                os.replace(os.path.join(a.status, "view.tmp.jpg"), os.path.join(a.status, "view.jpg"))
                took.append((time.monotonic(), "상태 파일 쓰기"))
            key = cv2.waitKey(1) & 0xFF
            try:
                shown = t - t_start <= 2 or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) >= 1
            except cv2.error:
                shown = False                                  # 창을 마우스로 닫음
            now = time.monotonic()
            if now - ui_t > 0.5:
                hold_until = now + UI_HOLD_S
            ui_t = now
            took.append((now, "waitKey"))
            worst = max((b_ - a_, name) for a_, (b_, name) in zip([t] + [x[0] for x in took], took))
            if worst[0] > UI_SLOW_S:
                ui_slow.append(worst)
                if len(ui_slow) <= 10:
                    print(f"[화면] {worst[1]} 에서 {worst[0]:.1f}초 걸림 (팔로 보내기는 따로 계속됨)")
            if key in (ord("q"), 27) or (not alive and t - t_start > 60) or not shown:
                break
            if a.run_seconds is not None and t - t_start > a.run_seconds:
                break
            with lock:
                on_key(key, now, now >= hold_until)
    finally:
        done.set()
        ctl.join(timeout=2.0)
    if ui_slow:
        print(f"[화면] {UI_SLOW_S}초 넘게 걸린 적 {len(ui_slow)}번, 가장 긴 것 {max(ui_slow)[0]:.1f}초 ({max(ui_slow)[1]})")
    for w in workers:
        w.close()
    for f in finders:
        f.close()
    for s in SIDES:
        n = sum(tally[s])
        if n:
            v = [100.0 * x / n for x in tally[s]]
            print("[손] %s: 잡힘 %.0f%%, 1번 카메라에만 보임 %.0f%%, 2번에만 %.0f%%, 둘 다 못 봄 %.0f%%" % ("왼손" if s == "left" else "오른손", *v))
    if any(sum(tally[s][1:3]) > 0.15 * max(1, sum(tally[s])) for s in SIDES):
        print("     한 카메라에만 보인 때가 많습니다: cam_check.py 로 두 카메라가 두 손 상자를 같이 보게 돌리세요 (80% 넘게)")
    for g in grab:
        g.close()


if __name__ == "__main__":
    main()
