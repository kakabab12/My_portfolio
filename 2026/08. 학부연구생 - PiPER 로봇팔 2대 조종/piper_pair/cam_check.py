"""카메라 자리 맞추기 미리보기 (2026-11-18, ABKO APC930 두 대).

연결된 카메라를 나란히 띄우고, A4 종이를 찾으면 파란 테두리와 카메라 자리(종이 + 기준 앞·왼쪽·위 cm)를 보여 준다.
화면을 보면서 카메라를 숙여 종이가 화면 가운데 아래쪽에 오게 맞추면 된다. 끝은 Q.

12/2 팔 2대: 종이를 찾으면 두 손이 움직일 자리를 상자 두 개(왼손 파랑, 오른손 초록)로 그리고, 아래 줄에 두 카메라에 같이 보이는 %를 낸다.
  손은 두 카메라에 같이 보여야 잡히므로, 상자가 두 화면 안에 다 들어오게 카메라를 돌린다 (80% 넘게).

저절로 못 찾을 때 (흰 책상·반사·케이블, 11/18 연구실): 그 카메라 화면에서 종이 모서리 네 개를 아무 순서로 클릭한다.
  순서는 paper.order_paper 가 맞춘다 (A4 가로 비율, 카메라는 사람 맞은편). R = 클릭 지우기.
  S = 두 카메라 보정을 calib.json 에 저장 → teleop.py --cam 0 --cam2 2 가 그대로 쓴다 (손 보정은 teleop 에서 손 펴서 1초).

  .venv/bin/python cam_check.py              # 연결된 카메라를 모두 (리눅스: /dev/video0, 2, ...)
  .venv/bin/python cam_check.py --cams 0 2
"""
import argparse
import glob
import os
import threading
import time

import cv2
import numpy as np

import json

from geometry import CORNERS_TABLE, HAND_SPACE, TableCalib, aim_hint, hand_space_coverage, px_scale
from paper import find_paper, order_paper
import intrinsics

HERE = os.path.dirname(os.path.abspath(__file__))
TILE_W = 640


BOX_EDGES = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]


def draw_hand_boxes(f, cal):
    """두 손이 움직일 자리(팔 2대)를 상자 두 개로 그린다 (12/2). 상자가 화면 밖으로 나가면 그 자리의 손은 이 카메라가 못 본다."""
    for sg, col in ((1.0, (255, 140, 40)), (-1.0, (60, 200, 60))):
        P = np.array([[x, sg * y, z] for x in HAND_SPACE["x"] for y in HAND_SPACE["y"] for z in HAND_SPACE["z"]])
        X = (cal.R @ P.T).T + cal.t
        u = cal.project(P)
        for a, b in BOX_EDGES:
            if X[a, 2] > 0.05 and X[b, 2] > 0.05:
                cv2.line(f, tuple(np.clip(u[a], -9999, 9999).astype(int)), tuple(np.clip(u[b], -9999, 9999).astype(int)), col, 3)


def free_cams(idxs, wait_s=8.0):
    """12/3 사용자 "그냥 바로 되게": 카메라를 다른 프로그램(조종 teleop·cam_proc 등)이 잡고 있으면 그 프로그램을 끄고 기다린다.
    카메라를 연 프로세스를 /proc 에서 찾아, 그 위의 조종 프로그램(teleop*.py)에 Ctrl+C 와 같은 신호(SIGINT)를 PID 로 보낸다
    (조종 프로그램은 팔에 '끝'을 보내고 기록을 저장한 뒤 꺼진다). 자기 자신·관계없는 프로그램은 건드리지 않는다."""
    import signal
    if os.name == "nt":
        return []
    devs = {os.path.realpath(f"/dev/video{i}") for i in idxs}
    holders = set()
    for p in glob.glob("/proc/[0-9]*"):
        pid = int(os.path.basename(p))
        if pid == os.getpid():
            continue
        try:
            for fd in os.listdir(f"{p}/fd"):
                try:
                    if os.path.realpath(f"{p}/fd/{fd}") in devs:
                        holders.add(pid)
                        break
                except OSError:
                    pass
        except OSError:
            pass

    def cmd(pid):
        try:
            return open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="ignore")
        except OSError:
            return ""

    def parent(pid):
        try:
            return int(open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            return 0
    tops = set()
    for pid in holders:
        q, top = pid, None
        for _ in range(6):                                   # cam_proc → teleop_pair 처럼 위로 올라가며 조종 프로그램을 찾음
            c = cmd(q)
            if "webcam_piper" in c or "teleop" in c or "cam_check" in c or "intrinsics" in c or "cam_proc" in c:
                if any(k in c for k in ("teleop_pair.py", "teleop.py", "cam_check.py", "intrinsics.py", "robot_server.py")):
                    top = q
            q = parent(q)
            if q <= 1:
                break
        if top and top != os.getpid():
            tops.add(top)
    for pid in tops:
        print(f"[카메라] 카메라를 쓰고 있던 프로그램을 끕니다 (PID {pid}: {cmd(pid)[:80]})")
        try:
            os.kill(pid, signal.SIGINT)
        except OSError:
            pass
    t0 = time.monotonic()
    while tops and time.monotonic() - t0 < wait_s:
        if not any(os.path.exists(f"/proc/{p}") for p in tops) and not any(os.path.exists(f"/proc/{p}") for p in holders):
            break
        time.sleep(0.2)
    left = [p for p in holders if os.path.exists(f"/proc/{p}")]
    if left:
        print(f"[카메라] 아직 카메라를 잡고 있는 프로그램이 있습니다 (PID {left}). 그 창을 닫고 다시 켜 주세요")
    return sorted(tops)


def capture_nodes():
    """영상을 내는 /dev/video 번호만 (카메라 하나에 노드가 둘씩 생기는데 둘째는 메타데이터)."""
    out = []
    for d in sorted(glob.glob("/sys/class/video4linux/video*")):
        try:
            if open(os.path.join(d, "index")).read().strip() == "0":
                out.append(int(os.path.basename(d)[5:]))
        except OSError:
            pass
    return out


class Cam:
    def __init__(self, idx, w, h):
        self.idx = idx
        self.cap = cv2.VideoCapture(idx, cv2.CAP_V4L2) if os.name != "nt" else cv2.VideoCapture(idx)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, h)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.focus = intrinsics.focus(idx, w, h)            # 12/3: 렌즈 보정 때 쓴 초점으로 (없으면 지금 초점에서 자동 초점 끔)
        self.frame, self.n, self.fps = None, 0, 0.0
        self.paper, self.lock, self.run = None, threading.Lock(), self.cap.isOpened()
        self.clicks, self.clicked, self.size = [], None, (w, h)
        K, dist = intrinsics.load(idx, w, h)                 # 12/3 렌즈 보정 (intrinsics.py) 이 있으면 쓴다
        self.intr = None if K is None else (K, dist)
        self.key = intrinsics.cam_key(idx)
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._find, daemon=True).start()

    def _read(self):
        t0, k = time.monotonic(), 0
        self.cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
        if self.focus is not None:
            self.cap.set(cv2.CAP_PROP_FOCUS, float(self.focus))
        bright = intrinsics.AutoBright(self.cap, self.idx)        # 12/3 흰 종이가 날아가지 않게 밝기 자동
        while self.run:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            bright(f)
            with self.lock:
                self.frame, self.n = f, self.n + 1
            k += 1
            if time.monotonic() - t0 > 1.0:
                self.fps, t0, k = k / (time.monotonic() - t0), time.monotonic(), 0

    def _find(self):
        while self.run:
            with self.lock:
                f = None if self.frame is None else self.frame.copy()
            self.paper = None if f is None else find_paper(f, None, self.intr)
            time.sleep(0.2)

    def close(self):
        self.run = False
        time.sleep(0.1)
        self.cap.release()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cams", type=int, nargs="*", default=None)
    ap.add_argument("--dump", default=None, help="이 폴더에 카메라 화면을 2초마다 저장 (안 될 때 원인 보기)")
    ap.add_argument("--width", type=int, default=2048)       # 12/16: teleop_pair 와 같은 해상도로 (예전 1280x960)
    ap.add_argument("--height", type=int, default=1536)
    ap.add_argument("--calib", default=os.path.join(HERE, "calib.json"))
    a = ap.parse_args()
    idxs = a.cams if a.cams else capture_nodes()
    if any(not os.path.exists(f"/dev/video{i}") for i in idxs):      # 12/3 다시 꽂아 번호가 바뀜 (0, 2 → 1, 2)
        print(f"[카메라] {idxs} 중 없는 번호가 있어 영상 나오는 카메라 {capture_nodes()} 를 씁니다")
        idxs = capture_nodes()
    if not idxs:
        raise SystemExit("카메라가 없습니다 (USB 를 확인하세요)")
    free_cams(idxs)                                                  # 조종 프로그램이 카메라를 쓰고 있으면 끄고 가져옴
    cams = [Cam(i, a.width, a.height) for i in idxs]
    print("카메라:", ", ".join(f"{c.idx}{'' if c.run else ' (못 엶)'}" for c in cams), " — 창에서 Q 로 끝")
    no_lens = [c.idx for c in cams if c.intr is None]
    if no_lens:
        print(f"[렌즈] 카메라 {no_lens} 는 렌즈 보정이 없습니다 → 종이 한 장으로 초점을 짐작합니다 (종이에서 멀면 덜 정확)."
              f" intrinsics.py --cams {' '.join(map(str, no_lens))} 로 한 번 재 두세요")
    cv2.namedWindow("cam_check")
    shown = False
    last, t_scan = {}, time.monotonic()
    note = {"msg": "", "t": 0.0}

    def on_mouse(ev, x, y, *_):
        if ev != cv2.EVENT_LBUTTONDOWN:
            return
        k = x // TILE_W
        if k >= len(cams):
            return
        c = cams[k]
        w, h = c.size
        sc = w / TILE_W
        if len(c.clicks) >= 4:
            c.clicks, c.clicked = [], None
        c.clicks.append(((x - k * TILE_W) * sc, y * sc))
        if len(c.clicks) == 4:
            q = np.array(c.clicks, np.float64)
            ctr = q.mean(axis=0)
            q = q[np.argsort(np.arctan2(q[:, 1] - ctr[1], q[:, 0] - ctr[0]))]      # 볼록 네모 순서로
            o = order_paper(q, w, h)
            if o is None:
                note["msg"], note["t"] = f"cam {c.idx}: those 4 clicks do not look like the A4 from the front - R and click again", time.monotonic()
                print(f"[cam {c.idx}] 클릭한 네 점이 A4 로 맞지 않음 (카메라가 사람 맞은편이어야 함) — R 로 지우고 다시")
            else:
                if c.intr is not None:                          # 12/3 렌즈 값이 있으면 그것으로 자세를 다시 푼다
                    from geometry import TableCalib
                    o = (o[0], TableCalib(o[0], w, h, K=c.intr[0], dist=c.intr[1]))
                c.clicked = (o[0], o[1])
                pos = np.round(o[1].cam_pos * 100).astype(int)
                print(f"[cam {c.idx}] 클릭으로 종이 잡음: 카메라 자리 앞 {pos[0]} 왼쪽 {pos[1]} 위 {pos[2]} cm, 초점 {o[1].f:.0f}px")
    cv2.setMouseCallback("cam_check", on_mouse)
    t_dump = 0.0
    if a.dump:
        os.makedirs(a.dump, exist_ok=True)
    while True:
        if a.dump and time.monotonic() - t_dump > 2.0:
            t_dump = time.monotonic()
            for c in cams:
                with c.lock:
                    if c.frame is not None:
                        cv2.imwrite(os.path.join(a.dump, f"cam{c.idx}.jpg"), c.frame)
        if not a.cams and time.monotonic() - t_scan > 2.0:          # 새로 꽂은 카메라를 2초마다 찾아 더함
            t_scan = time.monotonic()
            have = {c.idx for c in cams}
            for i in capture_nodes():
                if i not in have:
                    cams.append(Cam(i, a.width, a.height))
                    print(f"[cam {i}] 새로 연결됨")
            for c in [c for c in cams if not os.path.exists(f"/dev/video{c.idx}")]:
                print(f"[cam {c.idx}] 연결 끊김")
                c.close()
                cams.remove(c)
            if not cams:
                time.sleep(0.5)
                continue
        tiles = []
        for c in cams:
            with c.lock:
                f = None if c.frame is None else c.frame.copy()
            if f is None:
                f = np.zeros((a.height, a.width, 3), np.uint8)
            h, w = f.shape[:2]
            cv2.line(f, (w // 2, 0), (w // 2, h), (80, 80, 80), 1)
            cv2.line(f, (0, h // 2), (w, h // 2), (80, 80, 80), 1)
            p = c.clicked if c.clicked is not None else c.paper
            for q in c.clicks:
                cv2.circle(f, (int(q[0]), int(q[1])), 12, (0, 0, 255), -1)
            if p is not None:
                corners, cal = p
                cv2.polylines(f, [np.round(corners).astype(np.int32)], True, (255, 200, 0), 5)
                cv2.drawMarker(f, tuple(cal.project([[0, 0, 0]])[0].astype(int)), (0, 200, 255), cv2.MARKER_CROSS, 50, 5)
                draw_hand_boxes(f, cal)
                # 12/3 겨냥: 종이 + (손 높이 8 cm) 가 화면 한가운데 노란 원에 오게 돌리면 두 손 자리가 두 카메라에 같이 들어온다
                # (12/1 연구실 두 자리에서 이렇게 돌리면 39~42% → 84~86%, 거리 계산)
                aim = cal.project([[0.0, 0.0, 0.08]])[0]
                ctr = np.array([w / 2.0, h / 2.0])
                off = float(np.linalg.norm(aim - ctr)) / px_scale(w)          # 12/16: 1280 화면 px 로
                cv2.circle(f, (w // 2, h // 2), int(60 * px_scale(w)), (0, 230, 255), 4)
                if off > 60 and np.all(np.abs(aim) < 1e5):
                    cv2.arrowedLine(f, tuple(np.clip(aim, -2000, 4000).astype(int)), (w // 2, h // 2), (0, 230, 255), 5, tipLength=0.05)
                pos = np.round(cal.cam_pos * 100).astype(int)
                en, _, miss = aim_hint(cal)
                txt = [f"cam {c.idx}: PAPER OK" + (" (clicked)" if c.clicked is not None else ""),
                       f"camera at fwd {pos[0]} left {pos[1]} up {pos[2]} cm, f {cal.f:.0f}px"
                       + (" (lens calibrated)" if c.intr is not None else " (NO lens calib: run intrinsics.py)"),
                       f"hand boxes in view {100 - miss * 100:.0f}%" + ("" if en == "ok" else f" - {en}"),
                       f"aim: + is {off:.0f}px from center" + (" - ok" if off < 60 else " - turn camera: bring + into the yellow circle")]
                col = (0, 255, 0)
                if last.get(c.idx) is None:
                    print(f"[cam {c.idx}] 종이 찾음: 카메라 자리 앞 {pos[0]} 왼쪽 {pos[1]} 위 {pos[2]} cm, 초점 {cal.f:.0f}px")
            else:
                txt = [f"cam {c.idx}: no paper - tilt so the whole A4 is in view,",
                       "or click its 4 corners (any order)"]
                col = (0, 0, 255)
                if last.get(c.idx) is not None:
                    print(f"[cam {c.idx}] 종이를 놓침")
            last[c.idx] = p
            tile = cv2.resize(f, (TILE_W, int(TILE_W * h / w)))
            for i, s in enumerate(txt + [f"{c.fps:.0f} fps, {w}x{h}"]):
                cv2.putText(tile, s, (10, 28 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
                cv2.putText(tile, s, (10, 28 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col if i == 0 else (255, 255, 255), 1)
            tiles.append(tile)
        hh = max(t.shape[0] for t in tiles)
        tiles = [np.vstack([t, np.zeros((hh - t.shape[0], t.shape[1], 3), np.uint8)]) for t in tiles]
        board = np.hstack(tiles)
        bar = np.zeros((74, board.shape[1], 3), np.uint8)
        hint = note["msg"] if time.monotonic() - note["t"] < 6 else "S = save both for teleop   R = clear clicks   Q = quit"
        cv2.putText(bar, hint, (10, 29), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
        pc = [c.clicked if c.clicked is not None else c.paper for c in sorted(cams, key=lambda c_: c_.idx)][:2]
        if len(pc) == 2 and all(x is not None for x in pc):         # 12/2: 두 카메라에 같이 보이는 두 손 자리 (80% 넘게)
            cov = hand_space_coverage(pc[0][1], pc[1][1])
            good = min(cov.values()) >= 0.8
            cv2.putText(bar, "both cameras see the hand boxes: LEFT %.0f%%  RIGHT %.0f%%  %s" % (cov["left"] * 100, cov["right"] * 100,
                        "- good" if good else "- need 80%+: move the boxes inside BOTH pictures"), (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0) if good else (0, 160, 255), 2)
            key_cov = tuple(int(v * 20) for v in cov.values())
            if key_cov != note.get("cov") and time.monotonic() - note.get("cov_t", 0) > 1.0:
                note["cov"], note["cov_t"] = key_cov, time.monotonic()
                print("[두 손 자리] 두 카메라에 같이 보이는 곳: 왼손 %.0f%%, 오른손 %.0f%%%s" % (cov["left"] * 100, cov["right"] * 100,
                      " (좋음)" if good else " (80% 넘게 맞추기: 파랑·초록 상자가 두 화면 안에 다 들어오게)"))
                if not good:
                    for c_, (_, cal_) in zip(sorted(cams, key=lambda c_: c_.idx)[:2], pc):
                        _, ko, miss = aim_hint(cal_)
                        if miss > 0.03:
                            print(f"   카메라 {c_.idx}: 상자의 {miss * 100:.0f}% 가 화면 밖 → {ko}")
        cv2.imshow("cam_check", np.vstack([board, bar]))
        if not shown:                                               # 12/3 "창 띄워줘": 처음 한 번 다른 창들 위로
            shown = True
            try:
                cv2.setWindowProperty("cam_check", cv2.WND_PROP_TOPMOST, 1)
            except cv2.error:
                pass
        key = cv2.waitKey(30) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("r"):
            for c in cams:
                c.clicks, c.clicked = [], None
        if key == ord("s"):
            got = [(c.idx, c.clicked if c.clicked is not None else c.paper) for c in sorted(cams, key=lambda c: c.idx)]
            missing = [i for i, g in got if g is None]
            if missing or len(got) < 2:
                note["msg"], note["t"] = f"not saved: paper missing on cam {missing}" if missing else "need two cameras", time.monotonic()
                print(f"[저장 안 함] 종이를 못 잡은 카메라: {missing}" if missing else "[저장 안 함] 카메라가 두 대여야 함")
            else:
                d = {}
                if os.path.exists(a.calib):
                    try:
                        d = json.load(open(a.calib, encoding="utf-8"))
                    except (OSError, ValueError):
                        d = {}
                for k_ in ("scale", "flat_hand_m", "mirror", "mirror_votes", "palm_off_m", "palm_w_l_m", "pose"):
                    d.pop(k_, None)                                   # 손 보정은 teleop 에서 다시 (손 펴서 1초)
                (i1, g1), (i2, g2) = got[0], got[1]
                d.update({"table": g1[1].to_dict(), "table2": g2[1].to_dict(), "cam": i1, "cam2": i2,
                          "cam_key": intrinsics.cam_key(i1), "cam2_key": intrinsics.cam_key(i2),     # 12/3 번호가 바뀌어도 USB 자리로
                          "paper_source": "cam_check"})
                json.dump(d, open(a.calib, "w", encoding="utf-8"), indent=1)
                note["msg"], note["t"] = f"saved: cam {i1} + cam {i2} -> {os.path.basename(a.calib)}. Now quit (Q) and start teleop", time.monotonic()
                print(f"[저장] 카메라 {i1}, {i2} 종이 보정 → {a.calib}. Q 로 끄고 teleop.py --cam {i1} --cam2 {i2} --send 127.0.0.1")
    for c in cams:
        c.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
