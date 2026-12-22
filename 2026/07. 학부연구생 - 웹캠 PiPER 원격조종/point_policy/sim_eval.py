"""학습한 Point Policy 를 시뮬 PiPER 로 평가 (2026-11-27).

박자마다 (초당 policy_hz = 6, 논문과 같음):
  관측 = 시뮬 집게 자세·집게 상태로 만든 로봇 점 (정책 파일의 point_set: gripper8 = 집게 모양 8점, v1 = 11/27 의 5점) + 시뮬 물체 점 (정육면체 윗면 가운데·판 가운데) + 집게 상태, 지난 H 걸음
  정책 → 앞으로 C 걸음의 로봇 점·집게 → 지난 박자들이 같은 때를 두고 낸 값과 지수 가중 평균 (논문: exponential temporal averaging)
  → 다음 걸음 로봇 점 중 움직이지 않는 점에 강체를 맞춰 자세를 되찾음 (Kabsch) → 역기구학 → 1/6 초 동안 관절을 곧게 옮김
정육면체·판 자리는 시범과 같은 범위에서 새로 뽑는다 (--seed 로 가짜 시범과 다른 자리). 정책 계산은 1080 Ti 에서 수 ms 라 지연은 넣지 않았다.

  .venv/bin/python point_policy/sim_eval.py point_policy/runs/synth40/policy.pt --n 50 [--gif-dir 그림폴더 --gifs 3]
"""
import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np
import torch

from common import load_task
from model import build
from points import pose_from_points, robot_points
from sim_scene import PiperSim, sample_layout, sample_layout2


class Runner:
    def __init__(self, ckpt, dev=None, m=0.1, ta=0, noise_seed=0):
        """ta 0 = 박자마다 새로 내고 시간 평균 (논문 Point Policy), ta > 0 = 한 번 내서 ta 걸음 실행하고 다시 (Diffusion Policy)."""
        d = torch.load(ckpt, map_location="cpu", weights_only=False)
        c = d["cfg"]
        self.cfg = c
        self.dev = dev or ("cuda" if torch.cuda.is_available() else "cpu")
        self.net = build(c).to(self.dev)
        self.diff, self.ta = c.get("head", "det") == "diff", ta
        self.gen = torch.Generator(self.dev).manual_seed(noise_seed)
        if self.diff:
            self.lo, self.hi = np.array(c["lo"], np.float32), np.array(c["hi"], np.float32)
        self.net.load_state_dict(d["state"])
        self.net.eval()
        self.mean, self.std = np.array(c["mean"], np.float32), np.array(c["std"], np.float32)
        self.m = m
        self.kind = c.get("point_set", "v1")                 # 11/27 정책은 5점 (v1)

    def reset(self, pts0, grip0=0.0):
        H = self.cfg["hist"]
        self.hist = deque([pts0.copy()] * H, maxlen=H)
        self.ghist = deque([grip0] * H, maxlen=H)
        self.preds = []                                       # (만든 걸음, 점 (C,N,3), 집게 확률 (C,))
        self.k = 0

    @torch.no_grad()
    def predict(self, P, G):
        """고른 입력 (B, n, H, 3), (B, H) → 앞날 로봇 점 (B, C, N, 3) m, 집게 닫힘 (B, C)."""
        if self.diff:
            x = self.net.sample(P, G, gen=self.gen).cpu().numpy()
            fut = (x[..., :-1].reshape(len(x), x.shape[1], -1, 3) + 1) / 2 * (self.hi - self.lo) + self.lo
            return fut, (x[..., -1] + 1) / 2
        fut, gl = self.net(P, G)
        return fut.cpu().numpy().transpose(0, 2, 1, 3) * self.std + self.mean, torch.sigmoid(gl).cpu().numpy()

    @torch.no_grad()
    def step(self, pts, grip):
        """pts (N+K, 3) 지금 관측, grip 지금 집게 → 다음 걸음 로봇 점 (N,3), 집게 닫힘 확률."""
        self.hist.append(pts.copy())
        self.ghist.append(float(grip))
        P = (np.stack(self.hist, axis=1) - self.mean) / self.std           # (n, H, 3)
        G = np.array(self.ghist, np.float32)
        C = self.cfg["chunk"]
        if self.ta and self.preds and self.k - self.preds[-1][0] < self.ta:   # 먼저 낸 것을 이어서 실행
            k0, fut, gp = self.preds[-1]
            self.k += 1
            return fut[self.k - 1 - k0], float(gp[self.k - 1 - k0])
        Pt = torch.from_numpy(P[None].astype(np.float32)).to(self.dev)
        fut, gp = self.predict(Pt, torch.from_numpy(G[None]).to(self.dev))
        fut, gp = fut[0], gp[0]
        if self.ta:
            self.preds = [(self.k, fut, gp)]
            self.k += 1
            return fut[0], float(gp[0])
        self.preds.append((self.k, fut, gp))
        self.preds = [p for p in self.preds if self.k - p[0] < C]
        # 다음 걸음 (k+1) 을 두고 낸 예측들: 걸음 j 에서 낸 것의 (k − j) 번째. ACT 처럼 오래된 것에 w = exp(−m·i), i = 0 이 가장 오래됨
        items = sorted(self.preds, key=lambda p: p[0])
        w = np.exp(-self.m * np.arange(len(items)))
        w /= w.sum()
        pt = sum(wi * p[1][self.k - p[0]] for wi, p in zip(w, items))
        g = float(sum(wi * p[2][self.k - p[0]] for wi, p in zip(w, items)))
        self.k += 1
        return pt, g


def run_episode(sim, run, task, cube_xy, pad_xy, max_s=20.0, frames=None, wh=(480, 360), cam="front", trace=None,
                pos_from="fit"):
    """trace 에 리스트를 주면 박자마다 관측 로봇 점·물체 점·이번에 낸 앞날 로봇 점·집게를 남긴다 (그림용)."""
    dt = 1.0 / task["policy_hz"]
    sim.reset(cube_xy, pad_xy, q0=sim.start_q())
    p, R = sim.ee_pose()
    obs = np.concatenate([robot_points(p, R, False, run.kind), sim.object_points()])
    run.reset(obs, 0.0)
    lifted, done_k, ik_bad, res_max = False, 0, 0, 0.0
    for k in range(int(max_s / dt)):
        p, R = sim.ee_pose()
        obs = np.concatenate([robot_points(p, R, sim.closed, run.kind), sim.object_points()])
        pt, g = run.step(obs, float(sim.closed))
        pos, Rt, res = pose_from_points(pt, run.kind, pos_from)
        res_max = max(res_max, res)
        q, err = sim.ik(pos, Rt)
        ik_bad += err > 0.01
        if trace is not None:
            trace.append({"robot": obs[:run.cfg["n_robot"]].copy(), "obj": obs[run.cfg["n_robot"]:].copy(),
                          "fut": run.preds[-1][1].copy(), "next": np.asarray(pt).copy(), "grip": g, "closed": bool(sim.closed)})
        sim.move(q, g > 0.5, dt)
        if trace is not None:                                # 움직인 뒤 (그림과 같은 순간) 의 점
            p2, R2 = sim.ee_pose()
            trace[-1]["robot_after"] = robot_points(p2, R2, sim.closed, run.kind)
            trace[-1]["obj_after"] = sim.object_points()
        lifted |= sim.cube_lifted()
        if frames is not None:
            frames.append(sim.render(cam, *wh))
        # 끝: 놓았고, 성공 자리이고, 집게가 정육면체보다 4 cm 넘게 위에 1초
        ee = sim.ee_pose()[0]
        if lifted and sim.success() and ee[2] > sim.cube_pos()[2] + 0.04:
            done_k += 1
            if done_k >= task["policy_hz"]:
                break
        else:
            done_k = 0
    sim.closed = False
    sim.run(0.5)
    c = sim.cube_pos()
    dp = [float(np.linalg.norm(c[:2] - p[:2])) for p in sim.pads_pos()]
    return {"success": sim.success(), "lifted": bool(lifted), "seconds": round(sim.t, 1), "cube_end": np.round(c, 3).tolist(),
            "cube_to_pad_cm": round(100 * min(dp), 1), "pad": int(np.argmin(dp)),
            "ik_far": int(ik_bad), "rigid_res_mm": round(1000 * res_max, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("--task", default=None)
    ap.add_argument("--ik", choices=["numpy", "placo"], default="numpy", help="placo 는 point_policy/.venv 로 실행")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--max-s", type=float, default=20.0)
    ap.add_argument("--m", type=float, default=0.1, help="시간 평균 지수 (클수록 새 예측보다 옛 예측을 덜 씀… ACT 와 같은 꼴)")
    ap.add_argument("--pos-from", choices=["fit", "center"], default="fit",
                    help="점 → 집게 끝 위치: fit = 강체 맞춤 (11/27), center = 정책이 낸 집게 끝 가운데 점 (12/11)")
    ap.add_argument("--ta", type=int, default=0, help="0 = 시간 평균 (Point Policy), 8 = 한 번 내서 8걸음 실행 (Diffusion Policy)")
    ap.add_argument("--noise-seed", type=int, default=0)
    ap.add_argument("--gif-dir", default=None)
    ap.add_argument("--gifs", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    run = Runner(a.ckpt, m=a.m, ta=a.ta, noise_seed=a.noise_seed)
    task = load_task(a.task) if a.task else run.cfg["task"]
    sim = PiperSim(task, ik=a.ik)
    rng = np.random.default_rng(a.seed)
    results = []
    for e in range(a.n):
        cube_xy, pad_xy = (sample_layout2 if sim.n_pads > 1 else sample_layout)(task, rng)
        frames = [] if (a.gif_dir and e < a.gifs) else None
        r = run_episode(sim, run, task, cube_xy, pad_xy, a.max_s, frames, pos_from=a.pos_from)
        r.update(ep=e, cube_xy=np.round(cube_xy, 3).tolist(), pad_xy=np.round(pad_xy, 3).tolist())
        results.append(r)
        print(json.dumps(r), flush=True)
        if frames:
            import imageio
            Path(a.gif_dir).mkdir(parents=True, exist_ok=True)
            gp = Path(a.gif_dir) / f"eval_{e:02d}_{'ok' if r['success'] else 'fail'}.gif"
            imageio.mimsave(gp, frames, duration=1.0 / task["policy_hz"], loop=0)
    n_ok = sum(r["success"] for r in results)
    summ = {"ckpt": a.ckpt, "n": a.n, "success": n_ok, "rate": round(n_ok / a.n, 3),
            "lifted": sum(r["lifted"] for r in results), "seed": a.seed, "pos_from": a.pos_from,
            "head": run.cfg.get("head", "det"), "ta": a.ta, "pads": sim.n_pads}
    print(json.dumps(summ))
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": summ, "episodes": results}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
