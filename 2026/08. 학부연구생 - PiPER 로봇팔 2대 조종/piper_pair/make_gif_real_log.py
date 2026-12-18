"""실물 팔이 보낸 관절 각도 기록(real_home_test_*.json)을 시뮬 모델로 다시 그려 4K GIF 로 (12/18 일지용).

카메라 녹화가 없어도, 실물 PiPER 가 CAN 으로 보낸 관절 각도(0.05초마다)를 MuJoCo 모델에 그대로 놓고 그린다.
그림 속 팔 모양은 실물이 보낸 각도 그대로이고, 책상·물체는 그리지 않는다 (기록에 없음).

  webcam_piper/.venv/bin/python make_gif_real_log.py data/real_home_test_20261218_150506.json --out 실물_시험_1218_4k.gif
"""
import argparse
import json
import os

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco
import numpy as np
from PIL import Image, ImageDraw

from make_gif_pair import font, model, quant
from piper_kin import TABLE_Z, PiperKin

STEPS = [(0.0, 1.0, "1. 연결 (따라가기 끔)"), (1.0, 5.1, "2. 4초에 걸쳐 앞 25 cm, 책상 위 10 cm 로"),
         (5.1, 7.1, "3. 그 자리 2초"), (7.1, 99.0, "4. B: 처음 자세로")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="3840x2160")
    ap.add_argument("--fps", type=float, default=8.0)
    ap.add_argument("--colors", type=int, default=128)
    a = ap.parse_args()
    w, h = map(int, a.res.split("x"))
    L = json.load(open(a.log, encoding="utf-8"))["log"]
    t = np.array([e["t"] for e in L]) - L[0]["t"]
    Q = np.array([e["q"] for e in L], float)
    W = np.array([e.get("w") or 0.0 for e in L], float)
    kin = PiperKin()
    m = model("cubes", w, h)
    d = mujoco.MjData(m)
    for o in ("cube_left", "cube_right"):                         # 기록에 없는 물체·판은 화면 밖으로
        adr = int(m.joint(o + "_free").qposadr[0])
        d.qpos[adr:adr + 7] = [0, 0, -5, 1, 0, 0, 0]
    for p in ("pad_left", "pad_right"):
        m.body_pos[m.body(p).id] = [0, 0, -5]
    home_l = Q[0].copy()
    r = mujoco.Renderer(m, h, w)
    vo = mujoco.MjvOption()
    vo.geomgroup[0] = 0
    vo.sitegroup[:] = 0
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0.14, -0.25, 1.06]                           # 오른팔 (밑동 y = −0.25), 옆에서 보면 앞·위 움직임이 잘 보임
    cam.distance, cam.azimuth, cam.elevation = 1.02, 72.0, -14.0
    f1, f2 = font(int(h * 0.030)), font(int(h * 0.024))
    frames = []
    for tk in np.arange(0.0, t[-1], 1.0 / a.fps):
        i = int(np.argmin(np.abs(t - tk)))
        for pre, q, g in (("R_", Q[i], W[i]), ("L_", home_l, 0.0)):
            d.qpos[[m.joint(f"{pre}robot0_joint{j}").qposadr[0] for j in range(1, 7)]] = q
            d.qpos[[m.joint(f"{pre}gripper0_finger_joint{j}").qposadr[0] for j in (1, 2)]] = [g / 2, -g / 2]
        mujoco.mj_forward(m, d)
        r.update_scene(d, camera=cam, scene_option=vo)
        im = Image.fromarray(r.render())
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, w, int(h * 0.105)], fill=(20, 20, 24))
        dr.text((int(w * 0.02), int(h * 0.012)), "실물 PiPER 가 CAN 으로 보낸 관절 각도를 시뮬 모델에 그대로 놓고 그림 · 12/18 정해진 움직임 시험",
                font=f1, fill=(240, 240, 240))
        p, _ = kin.fk(Q[i])
        step = next(s for t0, t1, s in STEPS if t0 <= tk < t1)
        dr.text((int(w * 0.02), int(h * 0.060)),
                f"{tk:4.1f}초 · {step} · 집게 끝: 밑동 앞 {p[0] * 100:4.1f} cm, 책상 위 {(p[2] - TABLE_Z) * 100:4.1f} cm",
                font=f2, fill=(205, 205, 205))
        frames.append(quant(im, a.colors))
    frames[0].save(a.out, save_all=True, append_images=frames[1:], duration=int(1000 / a.fps), loop=0, optimize=False)
    r.close()
    print(f"{a.out}: {len(frames)}장, {os.path.getsize(a.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
