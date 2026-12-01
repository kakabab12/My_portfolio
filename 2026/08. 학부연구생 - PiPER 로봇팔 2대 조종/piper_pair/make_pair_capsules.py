"""로봇 모델(robot_full.xml)의 충돌 모양을 팔 두 대 거리 계산용 캡슐로 뽑아 kin/pair_capsules.json 에 남긴다 (2026-12-01).

pair_guard.py 는 mujoco 없이(실물 쪽 파이썬에는 mujoco 가 없음) 두 팔 사이 거리를 재야 해서, 모델의 충돌 모양을 미리 뽑아 둔다.
  - 팔 마디 7개는 모델에서도 캡슐이라 그대로 쓴다.
  - 손목 카메라와 손가락(네모)은 네모를 다 덮는 캡슐로 바꾼다 (실제보다 조금 크게 = 안전한 쪽). 손가락은 다 벌린 자리.
  - pad: 보이는 모양(메시)이 캡슐들 밖으로 가장 많이 나온 거리 (12/1 재 보니 2번 마디 2.9 cm 등). 거리 계산은 r + pad 로 한다.
  - 좌표는 붙어 있는 마디(robot0_base … robot0_link6) 기준. 마디 자세는 piper_kin 으로 구한다.
다시 만들기: webcam_piper/.venv/bin/python make_pair_capsules.py  (로봇 모델이 바뀌었을 때만)
"""
import json
import os

import mujoco
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
XML = os.path.join(os.path.dirname(HERE), "real_piper", "kin", "robot_full.xml")
OUT = os.path.join(HERE, "kin", "pair_capsules.json")
LINKS = ["robot0_base"] + [f"robot0_link{i}" for i in range(1, 7)]


def main():
    spec = mujoco.MjSpec.from_file(XML)
    spec.compiler.degree = False
    m = spec.compile()
    d = mujoco.MjData(m)
    d.qpos[m.joint("gripper0_finger_joint1").qposadr[0]] = 0.035      # 손가락 다 벌림
    d.qpos[m.joint("gripper0_finger_joint2").qposadr[0]] = -0.035
    mujoco.mj_forward(m, d)
    caps = []
    for g in range(m.ngeom):
        if not m.geom_contype[g]:
            continue
        b = int(m.geom_bodyid[g])
        while m.body(b).name not in LINKS:
            b = int(m.body_parentid[b])
        size, ty = m.geom_size[g], int(m.geom_type[g])
        if ty == int(mujoco.mjtGeom.mjGEOM_CAPSULE):
            r, half, axis = float(size[0]), float(size[1]), 2
        elif ty == int(mujoco.mjtGeom.mjGEOM_BOX):                    # 가장 긴 변을 따라, 나머지 두 변을 덮는 반지름
            axis = int(np.argmax(size))
            rest = [size[i] for i in range(3) if i != axis]
            r, half = float(np.hypot(*rest)), float(size[axis])
        else:
            raise ValueError(f"{m.geom(g).name}: 모르는 모양 {ty}")
        p, R = d.geom_xpos[g], d.geom_xmat[g].reshape(3, 3)
        pb, Rb = d.xpos[b], d.xmat[b].reshape(3, 3)
        ends = [p + s * half * R[:, axis] for s in (-1, 1)]
        caps.append({"name": m.geom(g).name, "link": m.body(b).name, "r": round(r, 5),
                     "a": np.round(Rb.T @ (ends[0] - pb), 6).tolist(), "b": np.round(Rb.T @ (ends[1] - pb), 6).tolist()})
    # 보이는 모양(메시 점)이 '자기 마디의' 캡슐 밖으로 얼마나 나오나 → 마디마다 그만큼 더 크게 본다 (어느 자세에서나 안전한 쪽)
    out = {}
    for link in LINKS:
        b0 = m.body(link).id
        R0, p0 = d.xmat[b0].reshape(3, 3), d.xpos[b0]
        pts = []
        for g in range(m.ngeom):
            if int(m.geom_type[g]) != int(mujoco.mjtGeom.mjGEOM_MESH):
                continue
            b = int(m.geom_bodyid[g])
            while m.body(b).name not in LINKS:
                b = int(m.body_parentid[b])
            if m.body(b).name != link:
                continue
            me = int(m.geom_dataid[g])
            v = m.mesh_vert[m.mesh_vertadr[me]:m.mesh_vertadr[me] + m.mesh_vertnum[me]]
            pts.append((d.geom_xpos[g] + v @ d.geom_xmat[g].reshape(3, 3).T - p0) @ R0)
        if not pts:
            continue
        P = np.vstack(pts)
        dist = np.full(len(P), np.inf)
        for c in caps:
            if c["link"] != link:
                continue
            ca, ab = np.array(c["a"]), np.array(c["b"]) - np.array(c["a"])
            t = np.clip(((P - ca) @ ab) / max(float(ab @ ab), 1e-12), 0, 1)
            dist = np.minimum(dist, np.linalg.norm(P - (ca + t[:, None] * ab), axis=1) - c["r"])
        out[link] = float(dist.max())
    for c in caps:
        c["pad"] = round(max(0.0, out.get(c["link"], 0.0)), 4)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"note": "make_pair_capsules.py 가 robot_full.xml 에서 뽑음. 손가락은 다 벌린 자리", "capsules": caps}, f,
                  ensure_ascii=False, indent=1)
    for c in caps:
        print(c["name"], c["link"], c["r"], "pad", c["pad"], c["a"], c["b"])


if __name__ == "__main__":
    main()
