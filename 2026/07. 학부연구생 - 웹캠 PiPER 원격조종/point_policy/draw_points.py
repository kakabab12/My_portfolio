"""점을 선으로 이어 그리기: 논문 그림 2 처럼 (2026-12-11).

  figure : 가짜 시범 한 개에서 두 순간(손가락 벌림 / 쥠)을 세 칸으로 그린 그림
           ① 손 점 9개 (손목·엄지 4·검지 4) 를 뼈대 선으로  ② 그 손 자세에서 나온 로봇 점을 손 위에 선으로
           ③ 같은 자세의 시뮬 PiPER 와 로봇 점 (--points v1m 5점 (기본) 또는 gripper8 집게 윤곽 8점)
  demo   : 같은 세 칸을 시범 전체로 움직이는 GIF
  eval   : 학습한 정책을 시뮬에서 돌리며 지금 로봇 점(하늘색 실선)과 정책이 낸 앞으로 3초의 점 궤적(점선), 물체 점을 그린 GIF
           (논문 그림 2 (c) 와 같은 꼴)

손은 시뮬 안에 살색 캡슐로 그린 가짜 손이다 (사람을 찍은 영상은 쓰지 않음). 카메라는 webcam_piper/calib.json 의 진짜 카메라 0 자리.

  .venv/bin/python point_policy/draw_points.py figure point_policy/data/cube_to_pad/synth_curl/ep_000 --out point_policy/img/점_잇기.png
  .venv/bin/python point_policy/draw_points.py demo   point_policy/data/cube_to_pad/synth_curl/ep_000 --out point_policy/img/손_로봇_점.gif
  .venv/bin/python point_policy/draw_points.py eval   point_policy/runs/c1211_C_g8_paper9/policy.pt --ep 0 --out 그림.gif --res 3840x2160
"""
import argparse
import math
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import TABLE_Z, load_task
from episode_io import calibs, load_meta
from piper_kin import DOWN, HOME_Q
from points import HAND_EDGES, HAND_IDS, POINT_SETS, HandToRobot, robot_points
from sim_scene import GRIP_OPEN, PiperSim, cv_camera, sample_layout
from synth_demos import hand21

# 색 (RGB). 손끝 둘과 집게 손가락 끝 둘은 같은 색 (엄지 = 주황, 검지 = 노랑): 사람 → 로봇 짝이 보이게.
C_THUMB, C_INDEX = (255, 140, 0), (255, 215, 0)
HAND_COL = {0: (170, 60, 200), 1: (200, 40, 40), 2: (220, 70, 40), 3: (240, 105, 30), 4: C_THUMB,
            5: (150, 20, 40), 6: (190, 120, 20), 7: (230, 170, 20), 8: C_INDEX}
G8_COL = [(255, 255, 255), C_THUMB, C_INDEX, (230, 40, 40), (230, 40, 40), (160, 20, 30), (160, 20, 30), (170, 60, 200)]
LINE_HAND, LINE_GRIP = (255, 255, 255), (0, 230, 255)
OBJ_COL = [(40, 200, 90), (40, 200, 90)]


def font(size):
    for p in ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
              "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def line(img, a, b, col, th, dash=0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if dash <= 0:
        cv2.line(img, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), (0, 0, 0), th + max(2, th // 2), cv2.LINE_AA)
        cv2.line(img, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), col, th, cv2.LINE_AA)
        return
    L = float(np.linalg.norm(b - a))
    n = max(1, int(L / dash))
    for i in range(0, n, 2):
        p, q = a + (b - a) * i / n, a + (b - a) * min(n, i + 1) / n
        cv2.line(img, tuple(np.round(p).astype(int)), tuple(np.round(q).astype(int)), col, th, cv2.LINE_AA)


def dot(img, p, col, r):
    c = tuple(np.round(p).astype(int))
    cv2.circle(img, c, r + max(1, r // 3), (0, 0, 0), -1, cv2.LINE_AA)
    cv2.circle(img, c, r, col, -1, cv2.LINE_AA)


def draw_hand(img, px21, s, faint=False):
    th, r = max(1, int(3 * s)), max(2, int(7 * s))
    col = (200, 200, 200) if faint else LINE_HAND
    for a, b in HAND_EDGES:
        line(img, px21[a], px21[b], col, th if not faint else max(1, th // 2))
    if faint:
        return
    for i in HAND_IDS:
        dot(img, px21[i], HAND_COL[i], r)


def point_colors(kind, n):
    if kind.startswith("gripper8"):
        return G8_COL
    if kind.startswith("v1"):                       # 가운데·엄지 쪽 손끝·검지 쪽 손끝·손목 쪽·옆
        return [(255, 255, 255), C_THUMB, C_INDEX, (170, 60, 200), (230, 40, 40)]
    return [(255, 80, 80)] * n


def draw_gripper(img, px, s, kind="gripper8"):
    th, r = max(1, int(3 * s)), max(2, int(7 * s))
    for a, b in POINT_SETS[kind]["edges"]:
        line(img, px[a], px[b], LINE_GRIP, th)
    cols = point_colors(kind, len(px))
    for i, p in enumerate(px):
        dot(img, p, cols[i], r)


def gap_line(img, a, b, closed, s):
    line(img, a, b, (255, 60, 60) if closed else (120, 255, 120), max(1, int(2 * s)), dash=max(4, int(10 * s)))


class DemoScene:
    """가짜 시범 한 개를 시뮬 장면 (카메라 0 자리) 에서 손 / 로봇으로 다시 그린다."""

    def __init__(self, ep, task, rot="paper9", kind="v1m"):
        self.task, self.kind = task, kind
        meta = load_meta(ep)
        self.meta = meta
        self.gt = np.load(ep / "truth.npy")
        self.curl = float(meta.get("curl", 0.0))
        cal = calibs(meta)[0]
        self.W, self.H = cal.w, cal.h
        self.sim = PiperSim(task, cams={"cam0": cv_camera(cal, task)}, hand=True, offscreen=(max(1920, cal.w), max(1080, cal.h)))
        self.sim.reset(meta["cube_xy"], meta["pad_xy"], settle=0.0)
        # 손 21점 (참값, 잡음 없음) 과 손 → 로봇 (처음 5장 평균을 기준으로, build_dataset 과 같음)
        self.hands = [hand21(g[:3], self._R(g), g[3], self.curl) for g in self.gt]
        self.h2r = HandToRobot(task, rot=rot)
        self.h2r(np.mean(self.hands[:5], axis=0))
        self.q = HOME_Q.copy()
        self.k_ik = -1

    @staticmethod
    def _R(g):
        y = g[7] if len(g) > 7 else 0.0
        c, s = math.cos(y), math.sin(y)
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ DOWN

    def pose(self, k):
        pos, R, closed, gap = self.h2r(self.hands[k])
        # 역기구학은 앞 장면 답에서 이어 풂 (build_dataset 과 같은 길)
        start = self.k_ik + 1 if k > self.k_ik else 0
        if start == 0:
            self.q = HOME_Q.copy()
        for j in range(start, k + 1, max(1, (k + 1 - start) // 20 or 1)):
            p_j, R_j, _, _ = self.h2r(self.hands[j])
            self.q = self.sim.kin.ik(p_j, R_j, self.q, iters=40)
        self.q = self.sim.kin.ik(pos, R, self.q, iters=80)
        self.k_ik = k
        return pos, R, closed, gap

    def frame(self, k, crop=None):
        import mujoco
        sim, d = self.sim, self.sim.data
        g = self.gt[k]
        pos, R, closed, gap = self.pose(k)
        a = sim.cube_qadr
        d.qpos[a:a + 3] = g[4:7]
        d.qpos[a + 3:a + 7] = [1, 0, 0, 0]
        d.qpos[sim.jq] = self.q
        w = min(GRIP_OPEN, self.task["cube_size"] / 2) if closed else GRIP_OPEN
        d.qpos[sim.fq] = [w, -w]
        mujoco.mj_forward(sim.model, d)
        p_r, R_r = sim.kin.fk(self.q)
        H21 = self.hands[k]
        sim.set_hand(H21)
        img_hand = sim.render("cam0", self.W, self.H, show=("hand",))
        img_robot = sim.render("cam0", self.W, self.H, show=("robot",))
        P_hand = sim.project("cam0", H21, self.W, self.H)
        P_on_hand = sim.project("cam0", robot_points(pos, R, closed, self.kind), self.W, self.H)
        P_robot = sim.project("cam0", robot_points(p_r, R_r, closed, self.kind), self.W, self.H)
        return {"hand": img_hand, "robot": img_robot, "P_hand": P_hand, "P_on_hand": P_on_hand, "P_robot": P_robot,
                "closed": closed, "gap": gap}

    def crop_box(self, ks, aspect=4 / 3, pad=0.35):
        pts = []
        for k in ks:
            pts.append(self.sim.project("cam0", self.hands[k], self.W, self.H))
        pts.append(self.sim.project("cam0", np.array([[*self.meta["pad_xy"], TABLE_Z], [*self.meta["cube_xy"], TABLE_Z]]),
                                    self.W, self.H))
        P = np.concatenate(pts)
        x0, y0 = P.min(0)
        x1, y1 = P.max(0)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        w, h = (x1 - x0) * (1 + pad), (y1 - y0) * (1 + pad)
        if w / h < aspect:
            w = h * aspect
        else:
            h = w / aspect
        w, h = min(w, self.W), min(h, self.H)
        cx, cy = np.clip(cx, w / 2, self.W - w / 2), np.clip(cy, h / 2, self.H - h / 2)
        return int(cx - w / 2), int(cy - h / 2), int(w), int(h)


def panels(fr, box, out_w, kind="gripper8"):
    """한 순간 → 세 칸 그림 (RGB, 각 칸 out_w 너비)."""
    x, y, w, h = box
    s_up = out_w / w
    outs = []
    for which in ("hand", "on_hand", "robot"):
        base = fr["robot"] if which == "robot" else fr["hand"]
        im = cv2.resize(np.ascontiguousarray(base[y:y + h, x:x + w]), (out_w, int(round(h * s_up))), interpolation=cv2.INTER_CUBIC)
        sc = out_w / 640.0
        T = lambda P: (np.asarray(P) - [x, y]) * s_up  # noqa: E731
        if which == "hand":
            draw_hand(im, T(fr["P_hand"]), sc)
            gap_line(im, T(fr["P_hand"])[4], T(fr["P_hand"])[8], fr["closed"], sc)
        elif which == "on_hand":
            draw_hand(im, T(fr["P_hand"]), sc, faint=True)
            draw_gripper(im, T(fr["P_on_hand"]), sc, kind)
        else:
            draw_gripper(im, T(fr["P_robot"]), sc, kind)
        outs.append(im)
    return outs


def label(im, text, size, xy=(0.025, 0.02), fill=(255, 255, 255)):
    pil = Image.fromarray(im)
    d = ImageDraw.Draw(pil)
    f = font(size)
    x, y = int(xy[0] * im.shape[1]), int(xy[1] * im.shape[0])
    bb = d.textbbox((x, y), text, font=f)
    d.rectangle([bb[0] - size // 3, bb[1] - size // 4, bb[2] + size // 3, bb[3] + size // 4], fill=(20, 20, 24))
    d.text((x, y), text, font=f, fill=fill)
    return np.asarray(pil)


def save_gif(frames, out, fps, colors=200, hold_s=1.0):
    """RGB 장면들 → GIF. 색 줄이기를 장면 몇 장에서 한 번 정하고, 점·선 색은 꼭 넣는다 (안 넣으면 베이지 바탕에 묻혀 색이 바램)."""
    keep = [(0, 0, 0), (255, 255, 255), (200, 200, 200), (20, 20, 24), (205, 205, 205), (240, 240, 240), (255, 230, 150),
            LINE_GRIP, (120, 255, 120), (255, 60, 60), (255, 80, 80), *HAND_COL.values(), *G8_COL, *OBJ_COL]
    keep = list(dict.fromkeys(keep))
    sample = np.concatenate([frames[i] for i in np.linspace(0, len(frames) - 1, min(6, len(frames))).astype(int)], axis=0)
    base = Image.fromarray(sample).quantize(colors=min(256 - len(keep), colors), method=Image.Quantize.MEDIANCUT)
    pal = base.getpalette()[:3 * min(256 - len(keep), colors)]
    pal += [c for rgb in keep for c in rgb]
    pal += [0] * (768 - len(pal))
    pimg = Image.new("P", (1, 1))
    pimg.putpalette(pal)
    imgs = [Image.fromarray(f).quantize(palette=pimg, dither=Image.Dither.NONE) for f in frames]
    imgs += [imgs[-1]] * int(fps * hold_s)
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=int(1000 / fps), loop=0, optimize=True)
    return len(imgs)


def pick_moments(gt, task):
    """벌린 손이 정육면체 바로 위에 내려온 장면, 쥐고 들어 올린 장면."""
    h = task["cube_size"] / 2
    close = np.where(gt[:, 3] < task["grip_close_m"])[0]
    k_close = int(close[0]) if len(close) else len(gt) // 2
    k_open = max(0, k_close - 3)
    lifted = np.where((gt[:, 3] < task["grip_close_m"]) & (gt[:, 6] > TABLE_Z + h + 0.04))[0]
    k_hold = int(lifted[len(lifted) // 3]) if len(lifted) else min(len(gt) - 1, k_close + 15)
    return k_open, k_hold


def cmd_figure(a):
    from pathlib import Path
    task = load_task(a.task)
    sc = DemoScene(Path(a.demo), task, a.rot, a.points)
    k_open, k_hold = pick_moments(sc.gt, task)
    box = sc.crop_box([k_open, k_hold])
    rows = []
    nr = len(POINT_SETS[sc.kind]["offsets"])
    titles = ["① 손 점 9개 (손목·엄지 4·검지 4)", f"② 그 손 자세 → 로봇 점 {nr}개", "③ 같은 자세의 시뮬 PiPER"]
    for k, name in ((k_open, "손가락 벌림"), (k_hold, "쥐고 들어 올림")):
        fr = sc.frame(k)
        ims = panels(fr, box, a.panel_w, sc.kind)
        fs = int(a.panel_w * 0.040)
        ims = [label(im, t, fs) for im, t in zip(ims, titles)]
        ims[0] = label(ims[0], f"{name} · 엄지-검지 {fr['gap'] * 100:.1f} cm → 집게 {'닫힘' if fr['closed'] else '열림'}",
                       int(fs * 0.85), xy=(0.025, 0.91), fill=(255, 230, 150))
        gap = np.full((ims[0].shape[0], 8, 3), 30, np.uint8)
        rows.append(np.concatenate([ims[0], gap, ims[1], gap, ims[2]], axis=1))
    sep = np.full((8, rows[0].shape[1], 3), 30, np.uint8)
    out = np.concatenate([rows[0], sep, rows[1]], axis=0)
    Image.fromarray(out).save(a.out)
    print(f"{a.out}: {out.shape[1]}x{out.shape[0]}, 장면 {k_open}·{k_hold}")


def cmd_demo(a):
    from pathlib import Path
    task = load_task(a.task)
    sc = DemoScene(Path(a.demo), task, a.rot, a.points)
    ks = list(range(0, len(sc.gt), a.every))
    box = sc.crop_box(ks)
    fps = float(sc.meta["fps"]) / a.every
    imgs = []
    titles = ["손 점 9개", f"손 위의 로봇 점 {len(POINT_SETS[sc.kind]['offsets'])}개", "시뮬 PiPER"]
    for k in ks:
        fr = sc.frame(k)
        ims = panels(fr, box, a.panel_w, sc.kind)
        fs = int(a.panel_w * 0.05)
        ims = [label(im, t, fs) for im, t in zip(ims, titles)]
        gap = np.full((ims[0].shape[0], 6, 3), 30, np.uint8)
        imgs.append(np.concatenate([ims[0], gap, ims[1], gap, ims[2]], axis=1))
    n = save_gif(imgs, a.out, fps, a.colors)
    print(f"{a.out}: {n}장 {imgs[0].shape[1]}x{imgs[0].shape[0]}, {os.path.getsize(a.out) / 1e6:.1f} MB")


def cmd_eval(a):
    from sim_eval import Runner, run_episode
    W, H = (int(v) for v in a.res.lower().split("x"))
    run = Runner(a.policy)
    task = run.cfg["task"]
    kind = run.kind
    sim = PiperSim(task, offscreen=(max(1920, W), max(1080, H)))
    rng = np.random.default_rng(a.seed)
    for _ in range(a.ep + 1):
        cube_xy, pad_xy = sample_layout(task, rng)
    trace, frames = [], []
    # 그림은 sim.move 뒤에 찍히므로 점도 움직인 뒤의 것 (robot_after·obj_after) 을 그린다
    r = run_episode(sim, run, task, cube_xy, pad_xy, frames=frames, wh=(W, H), cam=a.cam, trace=trace)
    # 카메라는 고정이라 투영은 마지막 상태로 계산해도 같다
    hz = task["policy_hz"]
    s = W / 1280.0
    f1, f2 = font(int(H * 0.030)), font(int(H * 0.022))
    imgs = []
    n_r = run.cfg["n_robot"]
    for k, (im, tr) in enumerate(zip(frames, trace)):
        im = np.ascontiguousarray(im)
        # 앞으로 3초 점 궤적 (점선), 점마다 같은 색
        fut = tr["fut"]                                              # (C, N, 3)
        cols = point_colors(kind, n_r)
        for i in range(n_r):
            P = sim.project(a.cam, fut[:, i], W, H)
            for j in range(len(P) - 1):
                line(im, P[j], P[j + 1], cols[i], max(1, int(2 * s)), dash=max(3, int(6 * s)))
        # 물체 점
        Po = sim.project(a.cam, tr["obj_after"], W, H)
        for p, c in zip(Po, OBJ_COL):
            dot(im, p, c, max(3, int(8 * s)))
        # 지금 로봇 점 (그 박자 관측) 을 집게 윤곽으로
        draw_gripper(im, sim.project(a.cam, tr["robot_after"], W, H), s * 1.2, kind)
        pil = Image.fromarray(im)
        d = ImageDraw.Draw(pil)
        d.rectangle([0, 0, W, int(H * 0.095)], fill=(20, 20, 24))
        d.text((int(W * 0.02), int(H * 0.012)), a.title, font=f1, fill=(240, 240, 240))
        t = k / hz
        d.text((int(W * 0.02), int(H * 0.055)),
               f"하늘색 실선 = 지금 로봇 점 {n_r}개 · 점선 = 정책이 낸 앞으로 3초 · 초록 = 물체 점 · 초당 {hz}번 · {t:4.1f}초"
               + (f" · 결과: {'성공' if r['success'] else '실패'}" if k == len(frames) - 1 else ""),
               font=f2, fill=(205, 205, 205))
        imgs.append(np.asarray(pil))
    n = save_gif(imgs, a.out, hz, a.colors, hold_s=1.5)
    print(f"{a.out}: {n}장 {W}x{H}, {os.path.getsize(a.out) / 1e6:.1f} MB, {r}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("figure", "demo"):
        p = sub.add_parser(name)
        p.add_argument("demo")
        p.add_argument("--task", default=None)
        p.add_argument("--rot", default="paper9")
        p.add_argument("--points", default="v1m", help="로봇 점 묶음 (points.POINT_SETS): v1m (기본, 정책에 쓰는 것) 또는 gripper8 (집게 윤곽)")
        p.add_argument("--panel-w", type=int, default=960 if name == "figure" else 480)
        p.add_argument("--every", type=int, default=3)
        p.add_argument("--colors", type=int, default=200)
        p.add_argument("--out", required=True)
    p = sub.add_parser("eval")
    p.add_argument("policy")
    p.add_argument("--ep", type=int, default=0)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--res", default="1280x720")
    p.add_argument("--cam", default="close")
    p.add_argument("--colors", type=int, default=200)
    p.add_argument("--title", default="손 점 9개 → 로봇 점 5개로 배운 Point Policy · 가짜 손 시범 40개 · 시뮬 PiPER · 처음 보는 자리")
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    {"figure": cmd_figure, "demo": cmd_demo, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
