"""Point Policy 정책 (BAKU 식 트랜스포머, 논문 3장 C, 2026-11-27).

  - 점 하나(로봇 점 5개, 물체 점 K개)마다 지난 H 걸음(논문 10) 위치를 한 줄로 펴서 MLP 로 토큰 하나를 만든다.
  - 집게 지난 H 걸음으로 토큰 하나를 더 만든다.
  - 점마다 다른 이름표(학습되는 벡터)를 더해 누가 누군지 알게 한다.
  - 인과 가림 없는(non-causal) 트랜스포머를 지나, 로봇 점 토큰마다 앞으로 C 걸음(논문 20 = 3초)의 위치, 집게 토큰에서 앞으로 C 걸음의 닫힘을 낸다.
  - 학습 손실은 로봇 점 궤적 (평균 제곱) + 집게 (이진 교차 엔트로피).
사진은 넣지 않는다 (논문도 점만).
"""
import math

import torch
from torch import nn


def mlp(i, h, o, n=2):
    layers, d = [], i
    for _ in range(n - 1):
        layers += [nn.Linear(d, h), nn.GELU()]
        d = h
    layers.append(nn.Linear(d, o))
    return nn.Sequential(*layers)


class PointPolicy(nn.Module):
    def __init__(self, n_robot, n_obj, hist=10, chunk=20, d=256, layers=4, heads=4, dropout=0.1):
        super().__init__()
        self.n_robot, self.n_obj, self.hist, self.chunk = n_robot, n_obj, hist, chunk
        self.enc_pt = mlp(hist * 3, d, d)
        self.enc_grip = mlp(hist, d, d)
        self.ident = nn.Parameter(torch.randn(n_robot + n_obj + 1, d) * 0.02)
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout, batch_first=True, norm_first=True, activation="gelu")
        self.tf = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d)
        self.head_pt = mlp(d, d, chunk * 3)
        self.head_grip = mlp(d, d, chunk)

    def forward(self, pts, grip):
        """pts (B, n_robot + n_obj, H, 3) 고른 값, grip (B, H) 0/1 → (앞날 로봇 점 (B, n_robot, C, 3), 집게 로짓 (B, C))."""
        B = pts.shape[0]
        tok = torch.cat([self.enc_pt(pts.reshape(B, pts.shape[1], -1)), self.enc_grip(grip)[:, None]], dim=1)
        z = self.norm(self.tf(tok + self.ident[None]))
        fut = self.head_pt(z[:, :self.n_robot]).reshape(B, self.n_robot, self.chunk, 3)
        g = self.head_grip(z[:, -1])
        return fut, g


class PointDiffusion(nn.Module):
    """같은 점 토큰·같은 크기 트랜스포머에 동작 만드는 방식만 Diffusion Policy (Chi 외, RSS 2023, arXiv 2303.04137) 로 바꾼 것 (2026-12-22).

    앞날 C 걸음의 (로봇 점 n_robot×3 + 집게 1) 을 한 줄로 보고, 잡음에서 시작해 조금씩 잡음을 걷어 낸다.
      - 학습: 정답 줄에 잡음을 섞고 그 잡음을 맞히게 한다 (평균 제곱). 잡음 단계 100, 제곱 코사인 스케줄.
      - 실행: DDIM 10 단계. 시작 잡음이 다르면 다른 길이 나올 수 있다 (정답이 여럿인 시범을 평균 내지 않음).
    점 토큰을 만드는 부분·이름표·몸통(d, 층, 머리 수)은 PointPolicy 와 같다.
    """

    def __init__(self, n_robot, n_obj, hist=10, chunk=20, d=256, layers=4, heads=4, dropout=0.1, T=100):
        super().__init__()
        self.n_robot, self.n_obj, self.hist, self.chunk, self.d, self.T = n_robot, n_obj, hist, chunk, d, T
        self.act_dim = n_robot * 3 + 1
        self.enc_pt = mlp(hist * 3, d, d)
        self.enc_grip = mlp(hist, d, d)
        self.ident = nn.Parameter(torch.randn(n_robot + n_obj + 1, d) * 0.02)
        self.enc_act = nn.Linear(self.act_dim, d)
        self.pos = nn.Parameter(torch.randn(chunk, d) * 0.02)
        self.enc_t = mlp(d, d, d)
        layer = nn.TransformerEncoderLayer(d, heads, 4 * d, dropout, batch_first=True, norm_first=True, activation="gelu")
        self.tf = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d)
        self.head = mlp(d, d, self.act_dim)
        f = lambda t: math.cos((t + 0.008) / 1.008 * math.pi / 2) ** 2           # 제곱 코사인 (squaredcos_cap_v2)
        beta = torch.tensor([min(1 - f((i + 1) / T) / f(i / T), 0.999) for i in range(T)], dtype=torch.float32)
        self.register_buffer("abar", torch.cumprod(1 - beta, 0))

    def _t_emb(self, t):
        h = self.d // 2
        w = torch.exp(-math.log(10000.0) * torch.arange(h, device=t.device) / (h - 1))
        a = t.float()[:, None] * w[None]
        return self.enc_t(torch.cat([a.sin(), a.cos()], dim=-1))

    def obs_tokens(self, pts, grip):
        B = pts.shape[0]
        return torch.cat([self.enc_pt(pts.reshape(B, pts.shape[1], -1)), self.enc_grip(grip)[:, None]], dim=1) + self.ident[None]

    def eps(self, obs, x, t):
        """obs (B, n, d) 점 토큰, x (B, C, A) 잡음 섞인 앞날, t (B,) 단계 → 섞인 잡음 예측."""
        e = self._t_emb(t)[:, None]
        tok = torch.cat([obs, self.enc_act(x) + self.pos[None] + e], dim=1)
        return self.head(self.norm(self.tf(tok))[:, obs.shape[1]:])

    def loss(self, pts, grip, act):
        """act (B, C, A) 는 −1 ~ 1 로 고른 값."""
        B = act.shape[0]
        t = torch.randint(0, self.T, (B,), device=act.device)
        n = torch.randn_like(act)
        ab = self.abar[t][:, None, None]
        return ((self.eps(self.obs_tokens(pts, grip), ab.sqrt() * act + (1 - ab).sqrt() * n, t) - n) ** 2).mean()

    @torch.no_grad()
    def sample(self, pts, grip, steps=10, gen=None, keep=None):
        """keep 에 리스트를 주면 단계마다 (남은 잡음 단계, 줄) 을 남긴다 (그림용)."""
        B, dev = pts.shape[0], pts.device
        obs = self.obs_tokens(pts, grip)
        x = torch.randn(B, self.chunk, self.act_dim, device=dev, generator=gen)
        ts = torch.linspace(self.T - 1, 0, steps, device=dev).round().long()
        for i, t in enumerate(ts):
            if keep is not None:
                keep.append((int(t) + 1, x.clone()))
            ab = self.abar[t]
            e = self.eps(obs, x, t.expand(B))
            x0 = ((x - (1 - ab).sqrt() * e) / ab.sqrt()).clamp(-1, 1)
            ab2 = self.abar[ts[i + 1]] if i + 1 < steps else torch.ones((), device=dev)
            e = (x - ab.sqrt() * x0) / (1 - ab).sqrt()
            x = ab2.sqrt() * x0 + (1 - ab2).sqrt() * e
        if keep is not None:
            keep.append((0, x.clone()))
        return x


def build(cfg):
    """정책 파일의 cfg → 모델 (head 가 없으면 예전 정책 = 바로 예측)."""
    cls = PointDiffusion if cfg.get("head", "det") == "diff" else PointPolicy
    return cls(cfg["n_robot"], cfg["n_obj"], cfg["hist"], cfg["chunk"], cfg["d"], cfg["layers"])
