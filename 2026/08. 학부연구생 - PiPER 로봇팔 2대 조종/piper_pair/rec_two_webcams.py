"""웹캠 두 대 미리 보기 + 같이 녹화 (손 움짤용, 12/16 사용자 "카메라 2개 다 녹화해"). 원본(얼굴이 나올 수 있음)은 공개하지 않는 폴더에만.
창: 왼쪽 카메라 0 (80 cm 스탠드), 오른쪽 카메라 2 (모니터 위), 손 9점. 노란 선 위는 어둡게 = 움짤에서 잘림.
  SPACE: 15초 녹화   Q: 끝   (5분 지나면 저절로 끝)
카메라마다 사진을 계속 받아 두는 실(thread)을 두고, 본 줄은 두 카메라의 가장 새 사진으로 손을 잰다."""
import argparse
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np

from hand import HandTracker
from teleop_pair import draw_hand_points

ap = argparse.ArgumentParser()
ap.add_argument("--cams", type=int, nargs=2, default=[0, 2])
ap.add_argument("--secs", type=float, default=15)
ap.add_argument("--y0", type=int, nargs=2, default=[560, 0])     # 카메라마다 움짤에 넣을 줄 (2048x1536 화면 기준)
ap.add_argument("--out", required=True)
ap.add_argument("--max-min", type=float, default=5)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)


class Grab(threading.Thread):
    def __init__(self, idx):
        super().__init__(daemon=True)
        self.cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(3, 2048); self.cap.set(4, 1536); self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.frame, self.t, self.n, self.run_ = None, 0.0, 0, True
        self.lock = threading.Lock()

    def run(self):
        while self.run_:
            ok, f = self.cap.read()
            if ok:
                with self.lock:
                    self.frame, self.t, self.n = f, time.time(), self.n + 1

    def latest(self):
        with self.lock:
            return self.frame, self.t, self.n


grabs = [Grab(i) for i in a.cams]
for g in grabs:
    g.start()
trs = [HandTracker("right") for _ in a.cams]
WIN = "two webcams - SPACE: record 15 s, Q: quit"
cv2.namedWindow(WIN)
TW, TH = 800, 600
S = TW / 2048
t_start = time.time(); rec_t0 = None; saved = 0
rec = {"names": [], "px": [], "t": [], "n": []}
last_n = [-1, -1]
while time.time() - t_start < a.max_min * 60:
    got = [g.latest() for g in grabs]
    if any(f is None for f, _, _ in got) or [n for _, _, n in got] == last_n:
        time.sleep(0.003)
        continue
    last_n = [n for _, _, n in got]
    now = time.time()
    tiles, pxs, ns = [], [], []
    for c, ((f, ft, _), tr) in enumerate(zip(got, trs)):
        r = tr.detect(f, (ft - t_start) * 1000)
        hands = sorted(r["all"] if r else [], key=lambda h: h["img_px"][0, 0])
        px = np.full((2, 21, 2), np.nan)
        for i, h in enumerate(hands[:2]):
            px[i] = h["img_px"]
        pxs.append(px); ns.append(len(hands))
        v = cv2.resize(f, (TW, TH), interpolation=cv2.INTER_AREA)
        y = int(a.y0[c] * S)
        if y > 0:
            v[:y] = (v[:y] * 0.35).astype(np.uint8)
            cv2.line(v, (0, y), (TW, y), (0, 230, 255), 2)
            cv2.putText(v, "GIF shows only below this line", (10, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 230, 255), 2)
        for h, col in zip(hands, [(60, 200, 60), (255, 140, 40)]):
            draw_hand_points(v, h["img_px"] * S, col, "paper9", "pinch")
        cv2.putText(v, f"camera {a.cams[c]}  hands {len(hands)}", (10, TH - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        tiles.append(v)
    if rec_t0 is not None:
        base = "p%04d" % saved
        for c, (f, _, _) in enumerate(got):
            cv2.imwrite(os.path.join(a.out, f"{base}_c{c}.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 92])
        rec["names"].append(base); rec["px"].append(np.array(pxs)); rec["t"].append([t for _, t, _ in got]); rec["n"].append(ns)
        saved += 1
    view = np.hstack(tiles)
    bar = np.zeros((40, view.shape[1], 3), np.uint8)
    if rec_t0 is None:
        msg, col = f"SPACE: start recording {a.secs:.0f} s    Q: quit", (255, 255, 255)
    else:
        msg, col = f"REC {now - rec_t0:4.1f} / {a.secs:.0f} s", (0, 0, 255)
    cv2.putText(bar, msg, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, col, 2)
    cv2.imshow(WIN, np.vstack([view, bar]))
    try:
        cv2.setWindowProperty(WIN, cv2.WND_PROP_TOPMOST, 1)
    except cv2.error:
        pass
    key = cv2.waitKey(1) & 0xFF
    if key in (ord("q"), ord("Q"), 27):
        break
    if key == ord(" ") and rec_t0 is None:
        rec_t0 = time.time()
        print("녹화 시작", flush=True)
    if rec_t0 is not None and now - rec_t0 >= a.secs:
        break
for g in grabs:
    g.run_ = False
time.sleep(0.2)
for g in grabs:
    g.cap.release()
for tr in trs:
    tr.close()
cv2.destroyAllWindows()
if rec["names"]:
    n = np.array(rec["n"])
    np.savez(os.path.join(a.out, "hands.npz"), names=np.array(rec["names"]), px=np.array(rec["px"]), t=np.array(rec["t"]), n=n)
    dur = rec["t"][-1][0] - rec["t"][0][0]
    print(f"녹화 끝: {saved}쌍 ({saved / max(dur, 1e-3):.1f}쌍/초), 두 손 잡힘 카메라0 {100 * (n[:, 0] == 2).mean():.0f}%, "
          f"카메라2 {100 * (n[:, 1] == 2).mean():.0f}%", flush=True)
else:
    print("녹화 안 함 (창을 닫음)", flush=True)
