"""팔 2대 기록(ep_XXX.npz, 시뮬)을 4K GIF 로 (일지용, 2026-12-01). 기록된 관절·물체 자리를 그대로 다시 놓고 크게 그린다.

  webcam_piper/.venv/bin/python make_gif_pair.py 큐브기록.npz 막대기록.npz --out 시뮬_팔2대_4k.gif --res 3840x2160
오른쪽 아래 작은 그림 둘은 그때 기록된 왼팔·오른팔 손목 카메라.
"""
import argparse
import os

os.environ.setdefault("MUJOCO_GL", "egl")
import cv2
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sim_pair import SimPair

FONT = [p for p in ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc") if os.path.exists(p)]
WHAT = {"cubes": "왼팔은 빨강을 파랑 판에, 오른팔은 초록을 보라 판에 (동시에)", "bar": "긴 막대를 두 팔로 양 끝을 잡아 같이 들어 판 위에"}


def font(n):
    return ImageFont.truetype(FONT[0], n) if FONT else ImageFont.load_default()


def model(scene, w, h):
    """물리 스레드 없이 장면 모델만."""
    s = SimPair.__new__(SimPair)
    s.scene, s.gap, s.cam_w, s.cam_h = scene, 0.5, w, h
    s.model = s._build()
    return s.model


def frames_of(path, w, h, fps, title):
    z = np.load(path, allow_pickle=True)
    scene = "bar" if "sim_bar" in z.files else "cubes"
    m = model(scene, w, h)
    d = mujoco.MjData(m)
    r = mujoco.Renderer(m, h, w)
    vo = mujoco.MjvOption()
    vo.geomgroup[0] = 0
    vo.sitegroup[:] = 0
    cam = mujoco.MjvCamera()
    cam.lookat[:] = [0.18, 0.0, 0.99]
    cam.distance, cam.azimuth, cam.elevation = 1.18, 180.0, -30.0
    t = z["t"] - z["t"][0]
    fol = np.flatnonzero(z["l_follow"].astype(bool) | z["r_follow"].astype(bool))
    t0, t1 = t[fol[0]], min(t[-1], t[fol[-1]] + 0.3)
    objs = ["bar"] if scene == "bar" else ["cube_left", "cube_right"]
    pads = ["pad_bar"] if scene == "bar" else ["pad_left", "pad_right"]
    f1, f2, f3 = font(int(h * 0.030)), font(int(h * 0.023)), font(int(h * 0.018))
    out = []
    ts = np.arange(t0, t1, 1.0 / fps)
    for k, tk in enumerate(ts):
        i = int(np.argmin(np.abs(t - tk)))
        for s, p, pre in (("left", "l_", "L_"), ("right", "r_", "R_")):
            d.qpos[[m.joint(f"{pre}robot0_joint{j}").qposadr[0] for j in range(1, 7)]] = z[p + "q"][i]
            g = float(z[p + "grip"][i]) / 2
            d.qpos[[m.joint(f"{pre}gripper0_finger_joint{j}").qposadr[0] for j in (1, 2)]] = [g, -g]
        for o in objs:
            a = int(m.joint(o + "_free").qposadr[0])
            d.qpos[a:a + 7] = z[f"sim_{o}"][i]
        for p_ in pads:
            m.body_pos[m.body(p_).id] = z[f"sim_{p_}"][i]
        mujoco.mj_forward(m, d)
        r.update_scene(d, camera=cam, scene_option=vo)
        im = Image.fromarray(r.render())
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, w, int(h * 0.095)], fill=(20, 20, 24))
        dr.text((int(w * 0.02), int(h * 0.011)), title, font=f1, fill=(240, 240, 240))
        ok = k == len(ts) - 1 and all(bool(z[f"sim_{o}_on_pad"][-1]) for o in objs)
        dr.text((int(w * 0.02), int(h * 0.056)), f"{WHAT[scene]} · {tk - t0:4.1f}초" + (" · 결과: 성공" if ok else ""), font=f2, fill=(200, 200, 200))
        iw, ih = int(w * 0.17), int(w * 0.17 * 0.75)
        for n, (key, name) in enumerate((("r_wrist_jpg", "오른팔 손목 카메라"), ("l_wrist_jpg", "왼팔 손목 카메라"))):
            pic = cv2.imdecode(np.frombuffer(bytes(z[key][i]), np.uint8), 1)[:, :, ::-1]
            y0 = h - ih - int(h * 0.02)
            # 앞에서 본 그림이라 화면 오른쪽이 왼팔 → 왼팔 카메라를 오른쪽에
            x0 = w - (iw + int(w * 0.012)) * (2 - n)
            im.paste(Image.fromarray(cv2.resize(pic, (iw, ih))), (x0, y0))
            dr.rectangle([x0, y0, x0 + iw, y0 + ih], outline=(255, 255, 255), width=max(2, w // 900))
            dr.rectangle([x0, y0, x0 + iw, y0 + int(h * 0.030)], fill=(20, 20, 24))
            dr.text((x0 + int(w * 0.005), y0 + int(h * 0.004)), name, font=f3, fill=(255, 255, 255))
        out.append(im)
    r.close()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eps", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="3840x2160")
    ap.add_argument("--fps", type=float, default=5.0)
    ap.add_argument("--colors", type=int, default=160)
    ap.add_argument("--title", default="시뮬 PiPER 두 대 · 사람 손 대신 가짜 두 손(각본) · 앞에서 본 모습 (화면 오른쪽이 왼팔)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.res.lower().split("x"))
    imgs = []
    for p in a.eps:
        fr = frames_of(p, w, h, a.fps, a.title)
        fr += [fr[-1]] * int(a.fps * 1.2)
        imgs += [f.quantize(colors=a.colors, method=Image.Quantize.MEDIANCUT) for f in fr]
    imgs[0].save(a.out, save_all=True, append_images=imgs[1:], duration=int(1000 / a.fps), loop=0, optimize=True)
    print(f"{a.out}: {len(imgs)}장 {w}x{h}, {os.path.getsize(a.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
