"""손 찾기가 얼마나 잘 되는지 재는 도구 (2026-12-09, 본인 "손 감지가 많이 약해").

  .venv/bin/python hand_bench.py record --cams 0 2 --secs 25     # 두 카메라 화면을 그대로 저장 (data/hand_bench/날짜.pkl)
  .venv/bin/python hand_bench.py eval data/hand_bench/XXX.pkl    # 같은 화면으로 설정을 바꿔 가며 손을 몇 번 찾는지 비교

녹화에는 사람이 찍히므로 data/ 안에만 두고 (gitignore) 어디에도 올리지 않는다.
eval 은 장면마다 두 카메라가 찾은 손 수를 센다. 두 손을 보여 주고 찍었으니 '두 카메라 모두 손 2개'가 많을수록 좋다.
"""
import argparse
import os
import pickle
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def record(a):
    import intrinsics
    from cam_check import free_cams
    from recorder import CamGrabber
    free_cams(a.cams)
    grabs = [CamGrabber(i, a.width, a.height, mjpg=True, fps=30, lock_focus_after=None,
                        focus=intrinsics.focus(i, a.width, a.height), auto_bright=True) for i in a.cams]
    t0 = time.monotonic()
    while any(g.latest() is None for g in grabs) and time.monotonic() - t0 < 6:
        time.sleep(0.05)
    frames, last = [], [-1] * len(grabs)
    win = "hand bench (recording)"
    shown = False
    start = None                                   # 스페이스를 누르면 3초 뒤부터 녹화 (손 준비)
    while True:
        now = time.monotonic()
        key = cv2.waitKey(1) & 0xFF
        if start is None and key == ord(" "):
            start = now + 3.0
        got = [g.latest_with_time() for g in grabs]
        imgs = [x[0] for x in got]
        if all(i is not None for i in imgs):
            view = np.hstack([cv2.resize(i, (480, 360)) for i in imgs])
            if start is None:
                msg = "press SPACE, then show BOTH hands"
            elif now < start:
                msg = f"get both hands ready: {start - now:.0f}"
            else:
                msg = f"REC {now - start:.0f}/{a.secs}s  move BOTH hands like teleop (left/right, near/far, open/close)"
                if all(x[2] != l for x, l in zip(got, last)) and now - (frames[-1][0] if frames else 0) >= 1 / a.fps:
                    last = [x[2] for x in got]
                    frames.append((now, [cv2.imencode(".jpg", i, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tobytes() for i in imgs]))
            cv2.putText(view, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            cv2.imshow(win, view)
            if not shown:
                shown = True
                try:
                    cv2.setWindowProperty(win, cv2.WND_PROP_TOPMOST, 1)   # 창이 다른 창 뒤에 숨지 않게
                except cv2.error:
                    pass
        if key in (ord("q"), 27) or (start is not None and now - start > a.secs):
            break
    for g in grabs:
        g.close()
    cv2.destroyAllWindows()
    os.makedirs(os.path.join(HERE, "data", "hand_bench"), exist_ok=True)
    out = os.path.join(HERE, "data", "hand_bench", time.strftime("%Y%m%d_%H%M%S") + ".pkl")
    with open(out, "wb") as f:
        pickle.dump({"cams": a.cams, "frames": frames}, f)
    print(f"저장: {out} ({len(frames)} 장면, 초당 {len(frames) / max(a.secs, 1):.1f})")


def brighten(img, target=110.0):
    """어두운 화면을 감마로 밝힌다 (평균 밝기를 target 쯤으로). 손 찾기에만 쓰고 위치 계산에는 영향 없음."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    m = float(g.mean()) / 255.0
    if m <= 0.01 or m * 255 >= target:
        return img
    gamma = np.log(target / 255.0) / np.log(m)
    lut = (np.linspace(0, 1, 256) ** gamma * 255).astype(np.uint8)
    return cv2.LUT(img, lut)


def clahe(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lab[..., 0] = cv2.createCLAHE(2.0, (8, 8)).apply(lab[..., 0])
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


VARIANTS = {
    "지금 (신뢰도 0.5)": (0.5, None),
    "신뢰도 0.3": (0.3, None),
    "밝게 + 0.5": (0.5, brighten),
    "밝게 + 0.3": (0.3, brighten),
    "CLAHE + 0.3": (0.3, clahe),
}


def evaluate(a):
    from hand import HandTracker
    with open(a.path, "rb") as f:
        d = pickle.load(f)
    frames = d["frames"]
    dec = [[cv2.imdecode(np.frombuffer(j, np.uint8), 1) for j in js] for _, js in frames]
    means = np.array([[cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).mean() for i in fr] for fr in dec])
    print(f"{len(frames)} 장면, 화면 평균 밝기 카메라별 {np.round(means.mean(0)).astype(int).tolist()}")
    names = list(VARIANTS) if not a.only else [v for v in VARIANTS if a.only in v]
    for name in names:
        conf, pre = VARIANTS[name]
        trs = [HandTracker("right", min_conf=conf) for _ in d["cams"]]
        counts = np.zeros((len(dec), len(trs)), int)
        t0 = time.monotonic()
        for k, ((t, _), fr) in enumerate(zip(frames, dec)):
            for c, (tr, img) in enumerate(zip(trs, fr)):
                x = pre(img) if pre else img
                r = tr.detect(x, t * 1000)
                counts[k, c] = 0 if r is None else len(r["all"])
        ms = (time.monotonic() - t0) / len(dec) / len(trs) * 1000
        both2 = np.mean(np.all(counts >= 2, axis=1))
        per = [f"카메라{c}: 손2 {np.mean(counts[:, c] >= 2) * 100:.0f}% · 손1 {np.mean(counts[:, c] == 1) * 100:.0f}% · 0 {np.mean(counts[:, c] == 0) * 100:.0f}%" for c in range(len(trs))]
        print(f"{name:14s} | 두 카메라 모두 손 2개 {both2 * 100:4.0f}% | " + " | ".join(per) + f" | 한 장 {ms:.0f} ms")
        for tr in trs:
            tr.close()


def replay_pair(a):
    """녹화를 조종 프로그램(teleop_pair)과 같은 손 짝짓기(HandPair)에 넣어서, 손을 어디서 놓치는지 본다.
    잡힘 / 1번 카메라에만 / 2번에만 / 둘 다 못 봄 은 teleop_pair 끝에 나오는 숫자와 같은 셈."""
    import collections
    from hand import HandTracker
    from hand_pair import SIDES, HandPair
    import teleop_pair as tp
    with open(a.path, "rb") as f:
        d = pickle.load(f)
    frames = d["frames"]
    dec = [[cv2.imdecode(np.frombuffer(j, np.uint8), 1) for j in js] for _, js in frames]
    h, w = dec[0][0].shape[:2]
    c1, c2, src, _ = tp.load_calibs(w, h, *d["cams"])
    if c1 is None:
        raise SystemExit("보정 파일이 없음")
    print(f"보정: {src}, 짝 기준 {a.max_err:.0f} px")
    pre = {"brighten": brighten, "clahe": clahe}.get(a.pre)
    trs = [HandTracker("right", min_conf=a.conf) for _ in d["cams"]]
    pair = HandPair(c1, c2, "whole", a.max_err)
    tally = {s: [0, 0, 0, 0] for s in SIDES}
    why = collections.Counter()
    errs, palms = [], []
    n_hands = np.zeros((len(dec), 2), int)
    t0 = frames[0][0]
    for k, ((t, _), fr) in enumerate(zip(frames, dec)):
        dets = [tr.detect(pre(img) if pre else img, t * 1000) for tr, img in zip(trs, fr)]
        l1, l2 = [(x or {}).get("all", []) for x in dets]
        n_hands[k] = len(l1), len(l2)
        got = pair(l1, l2, t, locked=False)
        for r in pair.why.split(", "):
            if r:
                why[r.split(" ")[0]] += 1
        for s in SIDES:
            tally[s][0 if s in got else pair.only.get(s, 3)] += 1
            if s in got:
                errs.append(got[s]["err_px"])
                palms.append(got[s]["palm_len"])
        if a.verbose and k % 15 == 0:
            print(f"  {t - t0:5.1f}s 손 수 {n_hands[k].tolist()} 잡음 {sorted(got)} 못 쓴 까닭: {pair.why}")
    for tr in trs:
        tr.close()
    n = len(dec)
    print(f"{n} 장면, 화면마다 손 2개: 카메라1 {np.mean(n_hands[:, 0] >= 2) * 100:.0f}%, 카메라2 {np.mean(n_hands[:, 1] >= 2) * 100:.0f}%")
    for s in SIDES:
        v = np.array(tally[s]) / n * 100
        print("[손] %s: 잡힘 %.0f%%, 1번 카메라에만 보임 %.0f%%, 2번에만 %.0f%%, 둘 다 못 봄 %.0f%%" % ("왼손" if s == "left" else "오른손", *v))
    if errs:
        print(f"잡힌 손의 두 화면 어긋남: 가운데 {np.median(errs):.1f} px, 90% {np.percentile(errs, 90):.1f} px; 손바닥 길이 가운데 {np.median(palms) * 100:.1f} cm")
    print("짝을 못 지은 까닭 (짝 후보 수): " + ", ".join(f"{k} {v}" for k, v in why.most_common()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("--cams", type=int, nargs=2, default=[0, 2])
    r.add_argument("--secs", type=float, default=25)
    r.add_argument("--fps", type=float, default=15)
    r.add_argument("--width", type=int, default=1280)
    r.add_argument("--height", type=int, default=960)
    e = sub.add_parser("eval")
    e.add_argument("path")
    e.add_argument("--only", default=None)
    pp = sub.add_parser("pair", help="녹화를 teleop_pair 와 같은 손 짝짓기에 넣어 보기")
    pp.add_argument("path")
    pp.add_argument("--conf", type=float, default=0.5)
    pp.add_argument("--pre", choices=["none", "brighten", "clahe"], default="none")
    pp.add_argument("--max-err", type=float, default=25.0)
    pp.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    {"record": record, "eval": evaluate, "pair": replay_pair}[a.cmd](a)


if __name__ == "__main__":
    main()
