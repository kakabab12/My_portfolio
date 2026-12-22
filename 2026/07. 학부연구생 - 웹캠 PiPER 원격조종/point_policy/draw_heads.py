"""동작 만드는 방식 비교 그림 (2026-12-22): 같은 입력에서 바로 예측(det)과 확산(diff)이 내는 앞날 집게 길.

새로 만든 가짜 시범(학습에 없던 자리)에서 정육면체를 들어 올린 순간의 입력을 뽑아 두 정책에 똑같이 넣는다.
  split   : 똑같은 판 두 개 과제에서 두 정책이 낸 앞날 20걸음 (위에서 본 그림)
  denoise : 확산 정책이 잡음에서 길을 만들어 가는 과정 네 칸

  .venv/bin/python point_policy/draw_heads.py split   --det 정책 --diff 정책 --data ds.npz --out 그림.png [--en]
"""
import argparse
import json

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from sim_eval import Runner
from train import Windows

NAVY, ORANGE, GRAY, PAD = "#01438F", "#D9610B", "#8A94A0", "#CFE0F5"


def moments(ds, task, up=0.035):
    """시범마다 정육면체를 up 만큼 들어 올린 첫 걸음."""
    out, s = [], 0
    for e in ds["episode_ends"]:
        z = ds["obj_pts"][s:e, 0, 2]
        k = np.where((ds["grip"][s:e] > 0.5) & (z > z[0] + up))[0]
        out.append(s + int(k[0]) if len(k) else None)
        s = int(e)
    return out


def inputs(run, W, i):
    P, G, _, _ = W.batch(np.array([i]))
    mean, std = torch.tensor(W.mean), torch.tensor(W.std)               # 새 자료의 고르기 → 정책의 고르기
    P = (P * std + mean - torch.tensor(run.mean)) / torch.tensor(run.std)
    return P.float().to(run.dev), G.float().to(run.dev)


def scene(ax, ds, i, task, now=True):
    h = task["pad_size"] / 2
    for p in ds["obj_pts"][i, 1:]:
        ax.add_patch(Rectangle((-(p[1] + h) * 100, (p[0] - h) * 100), 2 * h * 100, 2 * h * 100, fc=PAD, ec="#7FA8D9", lw=1.2, zorder=1))
    c = ds["obj_pts"][i, 0]
    if now:
        ax.plot(-c[1] * 100, c[0] * 100, "s", ms=11, color="#B3261E", zorder=6)


def finish(ax, lim):
    ax.set_xlim(*lim[0]); ax.set_ylim(*lim[1]); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#C9CED6")


def limits(ds, i, pad=9):
    P = np.concatenate([ds["obj_pts"][i], ds["obj_pts"][i][:1]])
    x, y = -P[:, 1] * 100, P[:, 0] * 100
    cx, cy, r = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2, max(np.ptp(x), np.ptp(y)) / 2 + pad
    return (cx - r, cx + r), (cy - r * 0.86, cy + r * 0.86)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["split", "denoise"])
    ap.add_argument("--det"); ap.add_argument("--diff", required=True); ap.add_argument("--data", required=True)
    ap.add_argument("--eps", type=int, nargs="+", default=[0, 1, 2]); ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--out", required=True); ap.add_argument("--en", action="store_true")
    a = ap.parse_args()
    ds = np.load(a.data); task = json.loads(str(ds["task"])); W = Windows(ds, 10, 20)
    ks = moments(ds, task)
    diff = Runner(a.diff)
    plt.rcParams.update({"font.family": ["Liberation Sans", "Noto Sans CJK KR"], "font.size": 13})
    if a.kind == "split":
        det = Runner(a.det)
        rows = [("Deterministic\n(Point Policy)" if a.en else "바로 예측\n(Point Policy)", det, NAVY), (f"Diffusion\n{a.n} samples" if a.en else f"확산\n{a.n}번 뽑음", diff, ORANGE)]
        fig, ax = plt.subplots(2, len(a.eps), figsize=(3.35 * len(a.eps), 6.35), dpi=220, squeeze=False)
        for r, (name, run, col) in enumerate(rows):
            for c, e in enumerate(a.eps):
                i = ks[e]; P, G = inputs(run, W, i); n = a.n if run.diff else 1
                fut, _ = run.predict(P.expand(n, -1, -1, -1), G.expand(n, -1))
                scene(ax[r, c], ds, i, task)
                now = ds["robot_pts"][i, 0]
                for f in fut:
                    q = np.r_[now[None], f[:, 0]] * 100
                    ax[r, c].plot(-q[:, 1], q[:, 0], "-", color=col, lw=3.0 if n == 1 else 1.0, alpha=1.0 if n == 1 else 0.55, zorder=4)
                    ax[r, c].plot(-q[-1, 1], q[-1, 0], "o", ms=8 if n == 1 else 4, color=col, zorder=5)
                finish(ax[r, c], limits(ds, i))
            ax[r, 0].set_ylabel(name, fontsize=21, fontweight="bold", color=col)
        for c in range(len(a.eps)):
            ax[0, c].set_title(f"{'Scene' if a.en else '장면'} {c + 1}", fontsize=21)
        fig.tight_layout(pad=0.6)
    else:
        i = ks[a.eps[0]]; P, G = inputs(diff, W, i); keep = []
        diff.net.sample(P.expand(a.n, -1, -1, -1), G.expand(a.n, -1), gen=diff.gen, keep=keep)
        pick = [0, 4, 7, len(keep) - 1]
        fig, ax = plt.subplots(1, 4, figsize=(13.2, 3.35), dpi=220)
        for c, j in enumerate(pick):
            k, x = keep[j]; x = x.cpu().numpy()[..., :3]
            f = (x + 1) / 2 * (diff.hi - diff.lo) + diff.lo
            scene(ax[c], ds, i, task)
            for m, q in enumerate(f * 100):
                ax[c].plot(-q[:, 1], q[:, 0], "-", color=ORANGE, lw=1.1, alpha=0.6, zorder=4)
            finish(ax[c], limits(ds, i))
            t = f"k = {k}"
            ax[c].set_title(t + ((": pure noise" if a.en else ": 잡음뿐") if c == 0 else (": robot path" if a.en else ": 로봇 길") if c == 3 else ""), fontsize=14, fontweight="bold")
        fig.tight_layout(pad=0.5)
    fig.savefig(a.out, facecolor="white"); print(a.out)


if __name__ == "__main__":
    main()
