"""손 점 21개 ↔ 9개 (논문 Point Policy) 를 같은 녹화로 견주기 (2026-12-11).

  python bench_points.py detect data/hand_bench/20261209_132130.pkl     MediaPipe 를 한 번만 돌려 손 화면 점을 저장 (*_det.pkl)
  python bench_points.py compare data/hand_bench/20261209_132130_det.pkl  두 방식으로 짝짓기·방향을 다시 풀어 숫자 비교

녹화(hand_bench.py record)는 카메라 두 대 사진 그대로라, 손 찾기 결과만 저장해 두면 짝짓기·방향 계산은 몇 초 만에 다시 돌릴 수 있다.
"""
import argparse
import math
import pickle
import sys

import cv2
import numpy as np


def detect(a):
    from hand import HandTracker
    with open(a.path, "rb") as f:
        d = pickle.load(f)
    trs = [HandTracker("right", min_conf=a.conf) for _ in d["cams"]]
    out = []
    for t, js in d["frames"]:
        row = []
        for tr, j in zip(trs, js):
            r = tr.detect(cv2.imdecode(np.frombuffer(j, np.uint8), 1), t * 1000)
            row.append([{k: h[k] for k in ("img_px", "world", "label", "score") if k in h} for h in (r or {}).get("all", [])])
        out.append((t, row))
    h, w = cv2.imdecode(np.frombuffer(d["frames"][0][1][0], np.uint8), 1).shape[:2]
    for tr in trs:
        tr.close()
    dst = a.path.replace(".pkl", "_det.pkl")
    with open(dst, "wb") as f:
        pickle.dump({"cams": d["cams"], "size": (w, h), "frames": out}, f)
    print(f"{len(out)} 장면 → {dst}")


def frame_of(m):
    """측정의 손바닥 쪽·닫히는 줄 → 직교 틀 (열 = 닫히는 줄, ·, 손바닥 쪽)."""
    n = np.asarray(m["normal"], float)
    c = np.asarray(m["axis"], float)
    c = c - (c @ n) * n
    k = np.linalg.norm(c)
    if k < 0.3:
        return None
    c = c / k
    return np.column_stack([c, np.cross(n, c), n])


def ang(A, B):
    return math.degrees(math.acos(float(np.clip((np.trace(A @ B.T) - 1) / 2, -1, 1))))


def compare(a):
    import teleop_pair as tp
    from hand_pair import SIDES, HandPair
    with open(a.path, "rb") as f:
        d = pickle.load(f)
    w, h = d["size"]
    c1, c2, src, _ = tp.load_calibs(w, h, *d["cams"])
    print(f"보정: {src}, {len(d['frames'])} 장면")
    res = {}
    for mode, grip, rot in (("all21", "whole", "-"), ("all21", "pinch", "-"), ("paper9", "pinch", "paper9"), ("paper9", "pinch", "base4")):
        pair = HandPair(c1, c2, grip, a.max_err, points=mode, rot=rot if rot != "-" else "base4")
        got_n = {s: 0 for s in SIDES}
        errs, jit, prev, chis, normals = [], {s: [] for s in SIDES}, {s: None for s in SIDES}, {s: [] for s in SIDES}, []
        for t, (l1, l2) in d["frames"]:
            got = pair(l1, l2, t)
            for s in SIDES:
                if s not in got:
                    prev[s] = None
                    continue
                got_n[s] += 1
                errs.append(got[s]["err_px"])
                chis[s].append(got[s]["chi"])
                F = frame_of(got[s])
                if F is not None and prev[s] is not None:
                    jit[s].append(ang(F, prev[s]))
                prev[s] = F
                normals.append((t, s, got[s]["normal"], got[s]["axis"]))
        n = len(d["frames"])
        j = np.concatenate([jit[s] for s in SIDES]) if any(jit[s] for s in SIDES) else np.array([np.nan])
        chi_ok = np.mean(np.concatenate([np.sign(chis[s]) == (1 if s == "right" else -1) for s in SIDES if chis[s]]))
        name = f"{mode}/{grip}" + ("" if rot == "-" else f"/{rot}")
        res[name] = {"normals": normals}
        res[name]["jit"] = j
        print(f"{name:19s} 잡힘 왼 {got_n['left'] / n * 100:4.0f}% 오 {got_n['right'] / n * 100:4.0f}% | 어긋남 가운데 {np.median(errs):4.1f} px"
              f" | 장면 사이 방향 바뀜 가운데 {np.median(j):4.1f}° 90% {np.percentile(j, 90):5.1f}° | 왼오른 판단이 맞는 쪽 {chi_ok * 100:4.1f}%")
    # 두 방식 손바닥 쪽이 얼마나 다른지 (같은 장면, 같은 손)
    A = {(round(t, 4), s): (nm, ax) for t, s, nm, ax in res["all21/whole"]["normals"]}
    dn = [math.degrees(math.acos(float(np.clip(np.dot(nm, A[(round(t, 4), s)][0]), -1, 1))))
          for t, s, nm, ax in res["paper9/pinch/base4"]["normals"] if (round(t, 4), s) in A]
    if dn:
        print(f"손바닥 쪽, 21점(손목·검지·새끼 뿌리) ↔ 9점: 가운데 {np.median(dn):.1f}°, 90% {np.percentile(dn, 90):.1f}° ({len(dn)} 장면)")


def shapes(a):
    """9점으로 손바닥 쪽·왼오른·손 길이를 어떻게 잴지 고르려고: 21점 식과 견줌."""
    import teleop_pair as tp
    from geometry import StereoHand, palm_normal, palm_normal9
    from hand_pair import chirality
    with open(a.path, "rb") as f:
        d = pickle.load(f)
    w, h = d["size"]
    c1, c2, _, _ = tp.load_calibs(w, h, *d["cams"])
    st = StereoHand(c1, c2, "whole", 12.0)
    rows = []
    for t, (l1, l2) in d["frames"]:
        for h1 in l1:
            for h2 in l2:
                r = st(h1["img_px"], h2["img_px"])
                if r is None:
                    continue
                X = r["tab21"]
                ln9 = np.linalg.norm(X[9] - X[0])
                if not 0.068 < ln9 < 0.14:
                    continue
                chi = chirality(X)
                if abs(chi) < 0.5:
                    continue
                s = 1.0 if chi > 0 else -1.0
                n21 = palm_normal(X, s)
                row = {"r": np.linalg.norm(X[5] - X[0]) / ln9}
                for name, (i, j) in {"n015": (1, 5), "n025": (2, 5)}.items():
                    n = np.cross(X[i] - X[0], X[j] - X[0]) * s
                    n /= np.linalg.norm(n)
                    row[name] = math.degrees(math.acos(float(np.clip(n @ n21, -1, 1))))
                row["n9"] = math.degrees(math.acos(float(np.clip(palm_normal9(X, s) @ n21, -1, 1))))
                for name, ids in {"c015": (0, 1, 5), "c025": (0, 2, 5)}.items():
                    i, j = ids[1], ids[2]
                    n = np.cross(X[i] - X[0], X[j] - X[0])
                    n /= np.linalg.norm(n)
                    curl = float((X[8] - X[5]) @ n) / max(np.linalg.norm(X[8] - X[5]), 1e-6)
                    th = float((X[4] - X[list(ids)].mean(0)) @ n) / 0.06
                    row[name] = np.sign(np.clip(2 * curl + th, -1, 1)) == s
                rows.append(row)
    print(f"두 화면 어긋남 12 px 안, 손 길이 보통, 21점 왼오른 판단이 확실한 짝 {len(rows)}개")
    if not rows:
        return
    print(f"손목→검지 뿌리 / 손목→가운데 손가락 뿌리: 가운데 {np.median([r['r'] for r in rows]):.3f}, 5~95% {np.percentile([r['r'] for r in rows], 5):.3f}~{np.percentile([r['r'] for r in rows], 95):.3f}")
    for k in ("n015", "n025", "n9"):
        v = [r[k] for r in rows]
        print(f"손바닥 쪽 {k}: 21점 식과 가운데 {np.median(v):.1f}°, 90% {np.percentile(v, 90):.1f}°")
    for k in ("c015", "c025"):
        print(f"왼오른 {k}: 21점 식과 같은 쪽 {np.mean([r[k] for r in rows]) * 100:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("detect")
    p.add_argument("path")
    p.add_argument("--conf", type=float, default=0.5)
    for name in ("compare", "shapes"):
        p = sp.add_parser(name)
        p.add_argument("path")
        p.add_argument("--max-err", type=float, default=25.0)
    a = ap.parse_args()
    {"detect": detect, "compare": compare, "shapes": shapes}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
