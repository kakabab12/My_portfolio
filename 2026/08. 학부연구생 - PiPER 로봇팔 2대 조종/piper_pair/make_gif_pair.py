"""팔 2대 기록(ep_XXX.npz, 시뮬)을 4K GIF 나 MP4 로 (일지용, 2026-12-01). 기록된 관절·물체 자리를 그대로 다시 놓고 크게 그린다.

  webcam_piper/.venv/bin/python make_gif_pair.py 큐브기록.npz 막대기록.npz --out 시뮬_팔2대_4k.gif --res 3840x2160
  webcam_piper/.venv/bin/python make_gif_pair.py 기록.npz --out 영상.mp4 --ffmpeg /경로/ffmpeg     # 12/9: 영상 (H.264, 초당 30장)
오른쪽 아래 작은 그림 둘은 그때 기록된 왼팔·오른팔 손목 카메라.
12/9: 왼쪽 아래 작은 그림 둘은 웹캠 두 대가 찾은 손 21점 (기록에 남은 점만 선으로. 웹캠 사진은 기록에 없어 사람은 안 나옴).
MP4 는 H.264 가 되는 ffmpeg 가 있어야 한다 (--ffmpeg, 또는 FFMPEG 환경변수, 또는 imageio-ffmpeg). 없으면 OpenCV mp4v 로 쓴다 (웹 브라우저에서는 안 열림).
"""
import argparse
import json
import os
import shutil
import subprocess

os.environ.setdefault("MUJOCO_GL", "egl")
import cv2
import mujoco
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from sim_pair import SimPair

FONT = [p for p in ("/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc") if os.path.exists(p)]
HAND_LINKS = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (5, 9), (9, 10), (10, 11), (11, 12),
              (9, 13), (13, 14), (14, 15), (15, 16), (13, 17), (17, 18), (18, 19), (19, 20), (0, 17)]
HAND_COL = {"l_": (255, 150, 40), "r_": (70, 170, 255)}        # 주황 = 왼손, 파랑 = 오른손
WHAT = {"cubes": "왼팔은 빨강을 파랑 판에, 오른팔은 초록을 보라 판에 (동시에)", "bar": "긴 막대를 두 팔로 양 끝을 잡아 같이 들어 판 위에"}


def font(n):
    return ImageFont.truetype(FONT[0], n) if FONT else ImageFont.load_default()


def model(scene, w, h):
    """물리 스레드 없이 장면 모델만."""
    s = SimPair.__new__(SimPair)
    s.scene, s.gap, s.cam_w, s.cam_h = scene, 0.5, w, h
    s.model = s._build()
    return s.model


def placed(z, o, i):
    """물체가 자기 판 위에 내려앉았는지 (12/9: 기록의 on_pad 는 그리퍼가 열려 있어야 참이라, 끝에 B 로 돌아가 닫히면 거짓이 됨)."""
    if o == "bar":
        return bool(z["sim_bar_on_pad"][i])
    from sim_pair import CUBE, PAD, TABLE_Z
    c, pd = np.asarray(z[f"sim_{o}"][i][:3]), np.asarray(z[f"sim_{o.replace('cube', 'pad')}"][i])
    return bool(abs(c[0] - pd[0]) < PAD / 2 and abs(c[1] - pd[1]) < PAD / 2 and c[2] < TABLE_Z + CUBE / 2 + 0.01)


def cam_size(path):
    """기록 때 웹캠 화면 크기 (ep_XXX.json 의 보정 값, 없으면 1280x960)."""
    try:
        with open(os.path.splitext(path)[0] + ".json", encoding="utf-8") as f:
            d = json.load(f)
        for v in d.values() if isinstance(d, dict) else []:
            if isinstance(v, dict) and "table" in v:
                return int(v["table"]["w"]), int(v["table"]["h"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return 1280, 960


def hand_box(z, suffix, cw, ch, aspect):
    """기록 내내 손이 있던 범위 (화면 px) 를 조금 넓혀 aspect(가로/세로) 로 맞춘 상자 — 칸에 손이 크게 보이게."""
    pts = [np.asarray(z[p + "lm2d" + suffix], float).reshape(-1, 2) for p in ("l_", "r_") if p + "lm2d" + suffix in z.files]
    pts = np.concatenate(pts) if pts else np.zeros((0, 2))
    pts = pts[np.all(np.isfinite(pts), axis=1)]
    if len(pts) < 10:
        return 0.0, 0.0, float(cw), float(ch)
    lo, hi = np.percentile(pts, 1, axis=0), np.percentile(pts, 99, axis=0)
    c, half = (lo + hi) / 2, (hi - lo) / 2 * 1.15 + 40
    if half[0] / half[1] < aspect:
        half[0] = half[1] * aspect
    else:
        half[1] = half[0] / aspect
    half = np.minimum(half, [cw / 2, ch / 2])
    c = np.clip(c, half, [cw - half[0], ch - half[1]])
    return float(c[0] - half[0]), float(c[1] - half[1]), float(c[0] + half[0]), float(c[1] + half[1])


def hand_panel(z, i, suffix, iw, ih, box, lw):
    """웹캠 한 대가 찾은 두 손 21점을 어두운 바탕에 선으로 (사진 없이). box: 보여 줄 화면 범위."""
    pan = Image.new("RGB", (iw, ih), (28, 30, 36))
    d = ImageDraw.Draw(pan)
    sc = np.array([iw / (box[2] - box[0]), ih / (box[3] - box[1])])
    org = np.array(box[:2])
    rr = max(2, lw)
    for p in ("l_", "r_"):
        k = p + "lm2d" + suffix
        if k not in z.files:
            continue
        pts = np.asarray(z[k][i], float)
        if not np.all(np.isfinite(pts)):
            continue
        q = (pts - org) * sc
        for a, b in HAND_LINKS:
            d.line([tuple(q[a]), tuple(q[b])], fill=HAND_COL[p], width=lw)
        for x, y in q:
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(250, 250, 250))
    return pan


def frames_of(path, w, h, fps, title, speed=1.0):
    """장면 그림을 하나씩 내어 준다 (4K 를 다 모아 두면 메모리가 모자람)."""
    z = np.load(path, allow_pickle=True)
    cw, ch = cam_size(path)
    hands = any(k in z.files and np.isfinite(np.asarray(z[k], float)).any() for k in ("l_lm2d", "r_lm2d"))   # 12/16 각본 손(점 없음)이면 빈 칸을 안 그림
    boxes = {sx: hand_box(z, sx, cw, ch, 4 / 3) for sx in ("", "_b")} if hands else {}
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
    ts = np.arange(t0, t1, speed / fps)                  # speed 2 = 2배 빠르게 (GIF 를 작게)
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
        ok = k == len(ts) - 1 and all(placed(z, o, i) for o in objs)
        dr.text((int(w * 0.02), int(h * 0.056)), f"{WHAT[scene]} · {tk - t0:4.1f}초" + (f" · {speed:g}배 빠르게" if speed != 1 else "") + (" · 결과: 성공" if ok else ""), font=f2, fill=(200, 200, 200))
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
        if hands:
            for n, (suffix, name) in enumerate((("", "웹캠 1 이 찾은 손 (점만)"), ("_b", "웹캠 2 이 찾은 손 (점만)"))):
                y0 = h - ih - int(h * 0.02)
                x0 = int(w * 0.012) + (iw + int(w * 0.012)) * n
                im.paste(hand_panel(z, i, suffix, iw, ih, boxes[suffix], max(2, w // 640)), (x0, y0))
                dr.rectangle([x0, y0, x0 + iw, y0 + ih], outline=(255, 255, 255), width=max(2, w // 900))
                dr.rectangle([x0, y0, x0 + iw, y0 + int(h * 0.030)], fill=(20, 20, 24))
                dr.text((x0 + int(w * 0.005), y0 + int(h * 0.004)), name, font=f3, fill=(255, 255, 255))
            ly = h - ih - int(h * 0.02) - int(h * 0.034)
            dr.text((int(w * 0.012), ly), "주황 = 왼손 → 왼팔,  파랑 = 오른손 → 오른팔", font=f3, fill=(235, 235, 235))
        yield im
    r.close()


def quant(im, colors):
    """GIF 색 줄이기. 손 선 색(주황·파랑)은 화면에서 차지하는 자리가 작아 그냥 줄이면 사라져서 (12/9 회색으로 나옴) 팔레트에 꼭 넣는다."""
    keep = [HAND_COL["l_"], HAND_COL["r_"], (250, 250, 250)]
    n = max(8, colors - len(keep))
    pal = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT).getpalette()[:3 * n]
    for c in keep:
        pal += list(c)
    pal += [0, 0, 0] * (256 - len(pal) // 3)
    p = Image.new("P", (1, 1))
    p.putpalette(pal)
    return im.convert("RGB").quantize(palette=p, dither=Image.Dither.NONE)


def find_ffmpeg(given):
    if given:
        return given
    if os.environ.get("FFMPEG"):
        return os.environ["FFMPEG"]
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return shutil.which("ffmpeg")


class Mp4:
    """그림을 하나씩 받아 MP4 로 (ffmpeg H.264 가 있으면 그것, 없으면 OpenCV mp4v)."""

    def __init__(self, path, w, h, fps, ffmpeg=None):
        self.path, self.n = path, 0
        exe = find_ffmpeg(ffmpeg)
        self.proc = self.cv = None
        if exe:
            self.proc = subprocess.Popen([exe, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                                          "-r", f"{fps}", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                                          "-preset", "medium", "-movflags", "+faststart", path], stdin=subprocess.PIPE)
        else:
            print("[영상] H.264 ffmpeg 가 없어 OpenCV mp4v 로 씀 (브라우저에서는 안 열림)")
            self.cv = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    def add(self, im):
        a = np.asarray(im.convert("RGB"))
        if self.proc:
            self.proc.stdin.write(a.tobytes())
        else:
            self.cv.write(a[:, :, ::-1])
        self.n += 1

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            self.proc.wait()
        else:
            self.cv.release()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eps", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--res", default="3840x2160")
    ap.add_argument("--fps", type=float, default=None, help="GIF 5, MP4 30")
    ap.add_argument("--ffmpeg", default=None)
    ap.add_argument("--speed", type=float, default=1.0, help="2 = 2배 빠르게 (장면 수 절반, GIF 크기 줄이기)")
    ap.add_argument("--colors", type=int, default=160)
    ap.add_argument("--title", default="시뮬 PiPER 두 대 · 사람 손 대신 가짜 두 손(각본) · 앞에서 본 모습 (화면 오른쪽이 왼팔)")
    a = ap.parse_args()
    w, h = (int(v) for v in a.res.lower().split("x"))
    mp4 = a.out.lower().endswith(".mp4")
    fps = a.fps or (30.0 if mp4 else 5.0)
    if mp4:
        vid = Mp4(a.out, w, h, fps, a.ffmpeg)
        for p in a.eps:
            last = None
            for f in frames_of(p, w, h, fps, a.title, a.speed):
                vid.add(f)
                last = f
            for _ in range(int(fps * 1.2)):                    # 끝 장면을 잠깐 멈춰 보여 줌
                vid.add(last)
        vid.close()
        print(f"{a.out}: {vid.n}장 {w}x{h} 초당 {fps:.0f}, {os.path.getsize(a.out) / 1e6:.1f} MB")
        return
    imgs = []
    for p in a.eps:
        fr = [quant(f, a.colors) for f in frames_of(p, w, h, fps, a.title, a.speed)]
        fr += [fr[-1]] * int(fps * 1.2)
        imgs += fr
    imgs[0].save(a.out, save_all=True, append_images=imgs[1:], duration=int(1000 / fps), loop=0, optimize=True)
    print(f"{a.out}: {len(imgs)}장 {w}x{h}, {os.path.getsize(a.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
