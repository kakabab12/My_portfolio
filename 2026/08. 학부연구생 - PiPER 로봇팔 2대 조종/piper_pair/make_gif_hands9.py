"""두 웹캠 손 9점 움짤 (12/16, rec_two_webcams.py 로 녹화한 것). 얼굴이 나오는 위쪽은 잘라 냄 (CROP: 카메라마다 x0, y0, x1, y1).
  python make_gif_hands9.py 녹화폴더 출력폴더 높이 색수 흐림 이름 [frames]
  12/16 GIF: 340 128 0.6 (825x379, 14.6 MB). mp4: 720 255 0 ... frames 로 장면 그림을 뽑아 ffmpeg -crf 20 으로 묶음"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from teleop_pair import draw_hand_points
D, OUT = sys.argv[1], sys.argv[2]
H, NCOL, BLUR, NAME = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
os.makedirs(OUT, exist_ok=True)
z = np.load(D + "/hands.npz"); px = z["px"]; tt = z["t"]
CROP = [(250, 380, 1650, 1536), (250, 150, 1900, 1536)]
TITLE, GAP = int(H * 0.115), 8
FONT = ImageFont.truetype("/usr/share/fonts/truetype/nanum/NanumSquareB.ttf", int(H * 0.062))
titles = ["80 cm 스탠드 웹캠", "모니터 위 웹캠"]
frames = []
for k in range(len(z["names"])):
    tiles = []
    for c in (0, 1):
        x0, y0, x1, y1 = CROP[c]
        im = cv2.imread(f"{D}/p{k:04d}_c{c}.jpg")[y0:y1, x0:x1]
        if BLUR > 0:
            im = cv2.GaussianBlur(im, (0, 0), BLUR * (y1 - y0) / H)          # 줄이기 전 흐림: 카메라 잡음 줄여 GIF 를 작게
        s = H / (y1 - y0)
        im = cv2.resize(im, (round((x1 - x0) * s), H), interpolation=cv2.INTER_AREA)
        for h in px[k, c]:
            if np.isfinite(h).all():
                draw_hand_points(im, (h - [x0, y0]) * s, (60, 200, 60), "paper9", "pinch")
        tiles.append(im)
    W = sum(t.shape[1] for t in tiles) + GAP
    canvas = Image.new("RGB", (W, H + TITLE), "white")
    d = ImageDraw.Draw(canvas)
    x = 0
    for t, ti in zip(tiles, titles):
        canvas.paste(Image.fromarray(t[:, :, ::-1]), (x, TITLE))
        d.text((x + t.shape[1] / 2, TITLE / 2), ti, font=FONT, fill=(31, 35, 40), anchor="mm")
        x += t.shape[1] + GAP
    frames.append(canvas)
durs = np.diff(tt[:, 0]) * 1000
durs = [int(round(v / 10) * 10) for v in np.r_[durs, durs[-1]]]
mosaic = Image.fromarray(np.vstack([np.asarray(frames[i]) for i in np.linspace(0, len(frames) - 1, 8).astype(int)]))
pal = mosaic.quantize(colors=NCOL, method=Image.Quantize.MEDIANCUT)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
g = f"{OUT}/{NAME}.gif"
q[0].save(g, save_all=True, append_images=q[1:], duration=durs, loop=0, optimize=True)
frames[100].save(f"{OUT}/{NAME}.png")
if len(sys.argv) > 7:                                  # mp4 용 장면 그림 (ffmpeg 로 묶음)
    fd = f"{OUT}/{NAME}_frames"; os.makedirs(fd, exist_ok=True)
    for i, f in enumerate(frames):
        a_ = np.asarray(f); Image.fromarray(a_[: a_.shape[0] // 2 * 2, : a_.shape[1] // 2 * 2]).save(f"{fd}/{i:04d}.png")
    print("fps %.2f" % (1000.0 / np.mean(durs)))
print(NAME, frames[0].size, "%.1f MB" % (os.path.getsize(g) / 1e6))
