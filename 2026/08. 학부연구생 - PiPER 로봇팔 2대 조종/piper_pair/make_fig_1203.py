"""12/3 일지 그림 (LAB-1309 2_PiPER_로봇팔/2_팔2대_조종/img). 사람이 나오는 사진은 쓰지 않는다.
  1) 렌즈_휨_두카메라.png: intrinsics.json 의 실제 렌즈 값으로, 화면 점이 휨을 펴면 얼마나 옮겨 가는지 (화살표 5배)
  2) 밝기_종이날아감.png: 12/3 카메라 2 에서 잰 값 — Brightness 를 낮추면 흰 종이가 안 날아감, 노출 시간은 거의 효과 없음
  3) 렌즈종이.png: 손에 드는 렌즈 보정 종이 (lens_a4.png 줄임)
  .venv/bin/python make_fig_1203.py OUT_DIR"""
import json
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np

for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",):
    if os.path.exists(p):
        font_manager.fontManager.addfont(p)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=p).get_name()
plt.rcParams["axes.unicode_minus"] = False
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)

d = json.load(open("intrinsics.json", encoding="utf-8"))
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))
for a, (k, v), name in zip(ax, sorted(d.items()), ("카메라 1", "카메라 2")):
    K, dist = np.array(v["K"]), np.array(v["dist"])
    gu, gv = np.meshgrid(np.linspace(20, 1260, 17), np.linspace(20, 940, 13))
    g = np.stack([gu, gv], -1).reshape(-1, 1, 2).astype(np.float64)
    und = cv2.undistortPoints(g, K, dist, P=K).reshape(-1, 2)
    dv = und - g.reshape(-1, 2)
    m = np.linalg.norm(dv, axis=1)
    q = a.quiver(g[:, 0, 0], g[:, 0, 1], dv[:, 0], dv[:, 1], m, angles="xy", scale_units="xy", scale=1 / 5, cmap="viridis", width=0.004)
    a.set_xlim(0, 1280); a.set_ylim(960, 0); a.set_aspect("equal")
    a.set_title(f"{name}: 초점 {K[0, 0]:.0f} px, 맞춤 오차 {v['rms_px']:.2f} px, 가장 큰 휨 {m.max():.0f} px", fontsize=12)
    a.set_xticks([0, 640, 1280]); a.set_yticks([0, 480, 960])
    plt.colorbar(q, ax=a, fraction=0.035, label="휨을 펴면 옮겨 가는 거리 (px)")
fig.suptitle("ABKO 웹캠 두 대의 렌즈 휨 (12/3 렌즈 종이로 잼, 화살표는 5배로 늘려 그림)", fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "렌즈_휨_두카메라.png"), dpi=130)
plt.close()

# 12/3 카메라 2 (책상 종이 영역) 에서 잰 값
rows = [("기본 (-7)", 57.3, 125.0), ("밝기 -30", 0.0, 102.9), ("밝기 -64", 0.0, 76.5),
        ("노출 시간 1/4", 79.8, 152.9), ("노출 시간 1/16", 60.8, 125.2)]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
lab = [r[0] for r in rows]
c = ["#888888", "#2a7de1", "#2a7de1", "#d9822b", "#d9822b"]
ax[0].bar(lab, [r[1] for r in rows], color=c)
ax[0].set_title("종이에서 하얗게 날아간 화소 (250 넘음, %)")
for i, r in enumerate(rows):
    ax[0].text(i, r[1] + 1.5, f"{r[1]:.0f}%", ha="center")
ax[0].set_ylim(0, 95)
ax[1].bar(lab, [r[2] for r in rows], color=c)
ax[1].set_title("화면 전체 평균 밝기 (0~255)")
for i, r in enumerate(rows):
    ax[1].text(i, r[2] + 2, f"{r[2]:.0f}", ha="center")
ax[1].set_ylim(0, 190)
for a in ax:
    a.tick_params(axis="x", labelsize=10)
    a.spines[["top", "right"]].set_visible(False)
fig.suptitle("12/3 카메라 2: 밝기(Brightness)를 낮추면 종이가 안 날아감. 노출 시간은 거의 효과 없음 (수동으로 바꾸면 오히려 밝아짐)", fontsize=12)
plt.tight_layout()
plt.savefig(os.path.join(OUT, "밝기_종이날아감.png"), dpi=130)
plt.close()

big = cv2.imread("lens_a4.png", 0)
cv2.imwrite(os.path.join(OUT, "렌즈종이.png"), cv2.resize(big, (1400, int(1400 * big.shape[0] / big.shape[1])), interpolation=cv2.INTER_AREA))
print("ok")
