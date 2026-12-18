"""팔 2대를 움직이고 기록하는 쪽 (2026-12-01). teleop_pair.py 와 fake_pair.py 가 저절로 켜므로 따로 켤 필요 없다.

왼팔·오른팔 제어는 각각 robot_server.main (한 대 쓸 때와 같은 코드: 속도 제한, 작업 상자, 책상 닿음, 처음 자세 B, 0.5초 끊기면 멈춤)을
스레드 둘로 돌리고, 여기서는 두 팔에 공통인 것만 한다.
  - 팔 만들기: sim (MuJoCo 두 대), preview (가상 팔), agxbus·sdk (실물, CAN 두 개)
  - 두 팔이 서로 부딪히지 않게 (pair_guard.py): 2 cm 안으로는 더 다가가지 않고, 8 cm 안에서는 느려짐
  - 기록: 두 팔을 한 파일로 (ep_XXX.npz). 왼팔 값은 l_, 오른팔 값은 r_ 로 시작, 같은 시각끼리 맞춤
프로그램을 따로 두는 까닭: 손 찾기(MediaPipe)와 팔 제어가 한 파이썬 안에서 계산을 다투지 않게 (12/1), 실물은 agx-bus 가 깔린 파이썬이 다름.

왼팔 포트 5006, 오른팔 5007 (이 컴퓨터 안에서만 열림).
"""
import argparse
import os
import shlex
import signal
import sys
import threading
import time

import numpy as np

import robot_server
from home import HERE as HOME_DIR
from home import HOME_CLEAR, HOME_FILE, load_home, safe_target
from net import Server
from pair_guard import PairGuard, SideGuard
from piper_kin import PiperKin
from recorder import CamGrabber, FakeCam, Recorder

HERE = os.path.dirname(os.path.abspath(__file__))
SIDES = ("left", "right")
PORTS = {"left": 5006, "right": 5007}
LABEL = {"left": "왼팔", "right": "오른팔"}
PRE = {"left": "l_", "right": "r_"}


def home_file(side):
    """팔마다 저장한 처음 자세가 있으면 그것 (home_pose_left.json / home_pose_right.json), 없으면 한 대일 때 저장한 것."""
    p = os.path.join(HOME_DIR, f"home_pose_{side}.json")
    return p if os.path.exists(p) else HOME_FILE


class PairRecorder:
    """두 팔 기록을 한 파일로. 팔마다 SideRec 을 주면 robot_server 는 한 대일 때와 똑같이 쓴다.
    시작: 먼저 시작한 쪽이 열고 나중 쪽은 그냥 붙는다. 끝: 둘 다 끝났을 때 시각을 맞춰 저장한다 (1초 안에 상대가 안 끝나면 그대로 저장)."""
    # 두 팔이 같은 값인 것 (한 번만 저장)
    SHARED = ("front_jpg",)

    def __init__(self, out_dir, meta):
        self.base = Recorder(out_dir, meta)
        self.lock = threading.RLock()
        self.rows = {s: None for s in SIDES}
        self.done_rows = {s: None for s in SIDES}
        self.disc = {s: 0 for s in SIDES}
        self.disc_done, self.disc_path = 0, None
        self.active, self.stop_t, self.last = False, None, None
        self.sides = {s: SideRec(self, s) for s in SIDES}

    def start(self, side):
        with self.lock:
            if not self.active:
                self.active, self.last, self.stop_t = True, None, None
                self.done_rows = {s: None for s in SIDES}
                self.rows = {s: None for s in SIDES}
            self.rows[side] = []

    def add(self, side, row):
        with self.lock:
            if self.rows[side] is not None:
                self.rows[side].append(row)

    def stop(self, side):
        """이 팔 기록 끝. 둘 다 끝났으면 저장. 돌려줌 (파일, 줄 수) 또는 None."""
        with self.lock:
            if self.rows[side] is None:
                return None
            self.done_rows[side], self.rows[side] = self.rows[side], None
            if not any(self.rows[s] is not None for s in SIDES):
                return self._save()
            self.stop_t = time.monotonic()
        return self._expect()

    def _expect(self):
        n = len(self.base.saved)
        return os.path.join(self.base.dir, f"ep_{n:03d}.npz"), max(len(r) for r in self.done_rows.values() if r is not None)

    def _save(self):
        d, self.done_rows = self.done_rows, {s: None for s in SIDES}
        self.active, self.stop_t = False, None
        L, R = d["left"] or [], d["right"] or []
        if not L and not R:
            self.last = None
            return None
        self.base.start()
        for row in merge_rows(L, R, self.SHARED):
            self.base.add(**row)
        self.last = self.base.stop()
        return self.last

    def poll(self):
        """한쪽만 끝나고 1초 넘게 상대가 안 끝나면 (한쪽 스레드가 멈춘 경우) 있는 것만 저장."""
        with self.lock:
            if self.stop_t is not None and time.monotonic() - self.stop_t > 1.0:
                for s in SIDES:
                    if self.rows[s] is not None:
                        self.done_rows[s], self.rows[s] = self.rows[s], None
                self._save()

    def discard(self, side):
        """X 는 두 팔 쪽에 한 번씩 온다: 먼저 온 쪽이 지우고, 나중 쪽은 같은 답을 받는다."""
        with self.lock:
            self.disc[side] += 1
            if self.disc[side] > self.disc_done:
                self.disc_done = self.disc[side]
                self.disc_path = self.base.discard_last()
                if self.disc_path:
                    j = self.disc_path[:-4] + ".json"
                    if os.path.exists(j):
                        os.remove(j)
            return self.disc_path


class SideRec:
    """recorder.Recorder 와 같은 꼴 (on, start, add, stop, discard_last, saved, extra, dir)."""

    def __init__(self, pair, side):
        self.pair, self.side = pair, side
        self.extra = pair.base.extra

    @property
    def on(self):
        return self.pair.rows[self.side] is not None

    @property
    def saved(self):
        return self.pair.base.saved

    @property
    def dir(self):
        return self.pair.base.dir

    def start(self):
        self.pair.start(self.side)

    def add(self, **row):
        self.pair.add(self.side, row)

    def stop(self, keep=True):
        return self.pair.stop(self.side)

    def discard_last(self):
        return self.pair.discard(self.side)


def merge_rows(L, R, shared=()):
    """두 팔 줄을 시각으로 맞춘다: 기준은 더 긴 쪽, 상대는 가장 가까운 시각의 줄. 겹치는 때만 (둘 다 기록 중일 때)."""
    if not L or not R:                                    # 한 팔만 있으면 그대로 (상대는 없음)
        pre = "l_" if L else "r_"
        return [{"t": r["t"], **{(k if k in shared or k.startswith("sim_") or k == "t" else pre + k): v for k, v in r.items()}}
                for r in (L or R)]
    tl, tr = np.array([r["t"] for r in L]), np.array([r["t"] for r in R])
    t0, t1 = max(tl[0], tr[0]), min(tl[-1], tr[-1])
    base, other, tb, to, pb, po = (L, R, tl, tr, "l_", "r_") if len(L) >= len(R) else (R, L, tr, tl, "r_", "l_")
    out = []
    for i in range(len(base)):
        if not (t0 - 0.02 <= tb[i] <= t1 + 0.02):
            continue
        j = int(np.searchsorted(to, tb[i]))
        j = min(max(j, 0), len(to) - 1)
        if j > 0 and abs(to[j - 1] - tb[i]) <= abs(to[j] - tb[i]):
            j -= 1
        row = {"t": tb[i], "dt_pair": float(to[j] - tb[i])}
        for rr, pre in ((base[i], pb), (other[j], po)):
            for k, v in rr.items():
                if k == "t":
                    continue
                if k in shared or k.startswith("sim_"):
                    row[k] = v
                else:
                    row[pre + k] = v
        out.append(row)
    return out


class SideCtx:
    """robot_server.main 에 넘기는 한 팔 몫."""

    def __init__(self, side, arm, rec, cams, guard, sim, stop, world, pair_guard):
        self.side, self.label, self.arm, self.rec, self.cams = side, LABEL[side], arm, rec, cams
        self.guard, self.sim, self.stop = guard, sim, stop
        self.world, self.pg = world, pair_guard
        self.home_file = home_file(side)
        self.main_side = side == "left"                   # 두 팔 공통 알림(기록 저장 등)은 왼팔 쪽이 한 번만
        self.bye = False
        self.rate = None
        self.nl_prev = self.halt_prev = None

    def reply_extra(self, mapper, homing):
        d = {"side": self.side, "gap": self.pg.gap, "dist": (round(self.pg.dist, 4) if np.isfinite(self.pg.dist) else None),
             "near": round(float(mapper.guard_scale), 2), "blocks": self.pg.blocks, "rate": self.rate}
        if self.world is not None and self.main_side:
            d["scene"] = self.world.scene
            d["layout"] = {k: [round(float(v), 4) for v in xy] for k, xy in self.world.layout.items()}
            d["arm_contact"] = int(self.world.arm_contact_steps)
        return d


class SafeOut:
    """터미널 창이 닫혀도 (글을 쓸 곳이 없어도) 제어·저장이 멈추지 않게 (12/1)."""

    def __init__(self, f):
        self.f = f

    def write(self, s):
        try:
            return self.f.write(s)
        except (OSError, ValueError):
            return len(s)

    def flush(self):
        try:
            self.f.flush()
        except (OSError, ValueError):
            pass

    def __getattr__(self, k):
        return getattr(self.f, k)


def parse(argv=None):
    ap = argparse.ArgumentParser(description="팔 2대 (teleop_pair.py 가 저절로 켬)")
    ap.add_argument("--robot", choices=["sim", "preview", "agxbus", "sdk"], default="sim")
    ap.add_argument("--can-left", default="can_left", help="왼팔 CAN 이름 (실물). none = 실물 없이 가상 팔 (12/18 팔 한 대만 있을 때)")
    ap.add_argument("--can-right", default="can_right", help="오른팔 CAN 이름 (실물). none = 실물 없이 가상 팔")
    ap.add_argument("--arm-gap", type=float, default=0.50, help="두 팔 밑동 사이 (m). 실물이면 자로 잰 값을 넣을 것")
    ap.add_argument("--guard-stop", type=float, default=0.02, help="두 팔이 이보다 가까워지면 더 다가가지 않음 (m)")
    ap.add_argument("--guard-slow", type=float, default=0.08, help="이보다 가까우면 다가가는 움직임을 느리게 (m)")
    ap.add_argument("--no-guard", action="store_true", help="두 팔 부딪힘 막기를 끔 (시험용, 실물에서는 못 끔)")
    ap.add_argument("--scene", choices=["cubes", "bar"], default="cubes", help="시뮬 장면: 정육면체 둘 / 두 팔로 드는 막대")
    ap.add_argument("--sim-viewer", action="store_true")
    ap.add_argument("--sim-seed", type=int, default=0)
    ap.add_argument("--sim-new-layout", action="store_true", help="기록(R)을 시작할 때마다 물체·판 새 자리")
    ap.add_argument("--sim-cam-hz", type=float, default=15.0)
    ap.add_argument("--no-cams", action="store_true", help="시뮬 카메라를 그리지 않음 (빠름)")
    ap.add_argument("--speed", type=int, default=30, help="실물 팔 속도 %%")
    ap.add_argument("--out", default=os.path.join(HERE, "data"))
    ap.add_argument("--front-cam", type=int, default=None)
    ap.add_argument("--wrist-left", type=int, default=None)
    ap.add_argument("--wrist-right", type=int, default=None)
    ap.add_argument("--fake-cams", action="store_true", help="시험용 가짜 카메라")
    ap.add_argument("--arm-args", default="", help="두 팔 robot_server 설정 (예 \"--lift 0 --max-speed 0.3 --joint-rate 1.5 --rot-rate 90\")")
    ap.add_argument("--port-left", type=int, default=PORTS["left"])
    ap.add_argument("--port-right", type=int, default=PORTS["right"])
    ap.add_argument("--parent", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--run-seconds", type=float, default=None, help=argparse.SUPPRESS)
    return ap.parse_args(argv)


def main(argv=None):
    a = parse(argv)
    sys.stdout, sys.stderr = SafeOut(sys.stdout), SafeOut(sys.stderr)
    if hasattr(signal, "SIGHUP"):                         # 터미널 창을 닫으면: 바로 죽지 않고 기록을 저장한 뒤 끝낸다 (아래에서 teleop 이 사라진 것을 알아챔)
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
    real = a.robot in ("agxbus", "sdk")
    if real and a.no_guard:
        raise SystemExit("실물 팔에서는 두 팔 부딪힘 막기를 끌 수 없습니다")
    try:                                                  # 먼저 포트부터: 두 번 켜면 같은 팔에 명령이 겹치므로 팔을 건드리기 전에 그만둔다
        srvs = {s: Server(a.port_left if s == "left" else a.port_right, host="127.0.0.1") for s in SIDES}
    except OSError:
        raise SystemExit("[두 팔] 팔 2대 프로그램이 이미 켜져 있습니다. 먼저 켠 창을 Q 로 끄고 다시 켜세요") from None
    kin = PiperKin()
    world, arms = None, {}
    clear = HOME_CLEAR
    q0 = {}
    for s in SIDES:
        hq = load_home(home_file(s))
        q0[s] = None if hq is None else safe_target(kin, np.clip(hq, kin.lo, kin.hi), clear)[0]
    if a.robot == "sim":
        from sim_pair import CAMS, SimPair
        world = SimPair(gap=a.arm_gap, scene=a.scene, q0=q0["left"], viewer=a.sim_viewer, cam_hz=a.sim_cam_hz,
                        seed=a.sim_seed, cams=() if a.no_cams else tuple(CAMS))
        arms = world.arms
        print("[시뮬] MuJoCo PiPER 두 대 (실물 아님), 밑동 사이 %.0f cm, 장면 %s: %s%s"
              % (a.arm_gap * 100, a.scene, ", ".join(f"{k} ({v[0]:.2f}, {v[1]:.2f})" for k, v in world.layout.items()),
                 ", 창: N = 새 자리" if a.sim_viewer else ""))
    elif a.robot == "preview":
        from robots import Preview
        from piper_kin import HOME_Q
        arms = {s: Preview(HOME_Q if q0[s] is None else q0[s]) for s in SIDES}
    else:
        if a.can_left == a.can_right:
            raise SystemExit("왼팔과 오른팔의 CAN 이름이 같습니다")
        from robots import Preview, make_arm
        from piper_kin import HOME_Q
        can = {"left": a.can_left, "right": a.can_right}
        real_sides = [s for s in SIDES if can[s].lower() != "none"]      # 12/18: 실물이 한 대뿐이면 다른 쪽은 가상 팔
        if len(real_sides) == 2:
            print("\n[안전] 실물 팔 두 대입니다. 두 팔 둘레를 비우고, 전원 스위치 옆에 사람이 있어야 합니다.")
            print("       왼팔 %s, 오른팔 %s, 밑동 사이 %.0f cm (자로 잰 값과 같은지 확인), 속도 %d%%" % (a.can_left, a.can_right, a.arm_gap * 100, a.speed))
            print("       두 팔이 %.0f cm 안으로 가까워지면 더 다가가지 않지만, 밑동 사이 값이 틀리면 막지 못합니다." % (a.guard_stop * 100))
            print("       [주의] 두 대 실물은 아직 한 번도 돌려 보지 않았습니다. 처음에는 손을 천천히, 두 팔을 멀리 두고 시험하세요.")
        else:
            r = real_sides[0]
            o = [s for s in SIDES if s != r][0]
            hand = {"left": "왼손", "right": "오른손"}
            print("\n[안전] 실물 팔은 %s 한 대 (%s)이고, %s은 가상 팔입니다 (화면·기록에만 있음)." % (LABEL[r], can[r], LABEL[o]))
            print("       실물 팔 둘레를 비우고, 전원 스위치 옆에 사람이 있어야 합니다. 속도 %d%%" % a.speed)
            print("       %s으로 실물 %s을 움직입니다. %s은 가상 팔만 움직입니다." % (hand[r], LABEL[r], hand[o]))
        input("       준비됐으면 Enter (취소 Ctrl+C) ")
        arms = {s: make_arm(a.robot, can[s], a.speed) if s in real_sides else Preview(HOME_Q if q0[s] is None else q0[s])
                for s in SIDES}
    pg = PairGuard(a.arm_gap, stop=a.guard_stop, slow=a.guard_slow, kin=kin)
    for s in SIDES:
        pg.set(s, arms[s].joints())
    print("[두 팔] 지금 가장 가까운 거리 %.0f cm (%s ↔ %s). %.0f cm 안으로는 다가가지 않음"
          % (pg.dist * 100, *pg.pair, a.guard_stop * 100))
    cams = {s: {} for s in SIDES}
    if a.fake_cams:
        cams["left"] = {"front": FakeCam("front"), "wrist": FakeCam("wrist_left")}
        cams["right"] = {"wrist": FakeCam("wrist_right")}
    elif world is not None:
        wc = world.cameras()
        if wc:
            cams["left"] = {"front": wc["front"], "wrist": wc["wrist_left"]}
            cams["right"] = {"wrist": wc["wrist_right"]}
    else:
        if a.front_cam is not None:
            cams["left"]["front"] = CamGrabber(a.front_cam)
        if a.wrist_left is not None:
            cams["left"]["wrist"] = CamGrabber(a.wrist_left)
        if a.wrist_right is not None:
            cams["right"]["wrist"] = CamGrabber(a.wrist_right)
    meta = {"args": vars(a), "arms": 2, "arm_gap_m": a.arm_gap, "robot": a.robot,
            "note": "팔 2대. l_ 왼팔, r_ 오른팔. 관절·집게 끝 목표(target)는 팔마다 자기 밑동 좌표, 세계 좌표는 왼팔 y + gap/2, 오른팔 y − gap/2",
            **({"sim": {"scene": a.scene, "layout": world.layout,
                        "note": "MuJoCo 시뮬 팔 두 대 (실물 아님). sim_* 는 세계 좌표, 물체 = 위치(3)+사원수(4)"}} if world else {})}
    rec = PairRecorder(a.out, meta)
    stop = threading.Event()
    ctxs, ths = {}, []
    for s in SIDES:
        g = None if a.no_guard else SideGuard(pg, s)
        ctxs[s] = SideCtx(s, arms[s], rec.sides[s], cams[s], g, world if s == "left" else None, stop, world, pg)
    arm_argv = ["--robot", a.robot, "--out", a.out, "--speed", str(a.speed)] + shlex.split(a.arm_args or "")
    if a.sim_new_layout:
        arm_argv.append("--sim-new-layout")

    def run(s):
        try:
            robot_server.main(argv=arm_argv, srv=srvs[s], ctx=ctxs[s])
        except BaseException:                             # noqa: BLE001 — 한 팔이 멈추면 두 팔 다 멈춘다
            import traceback
            traceback.print_exc()
            print(f"[{LABEL[s]}] 제어가 멈췄습니다 (위 오류). 두 팔을 모두 멈춥니다")
        finally:
            stop.set()
            for o in SIDES:
                try:
                    arms[o].hold()
                except Exception:                         # noqa: BLE001
                    pass

    for s in SIDES:
        th = threading.Thread(target=run, args=(s,), daemon=True, name=s)
        th.start()
        ths.append(th)
    ppid = a.parent or None
    t0 = time.monotonic()
    try:
        while not stop.is_set():
            time.sleep(0.1)
            rec.poll()
            if all(ctxs[s].bye for s in SIDES):           # teleop 이 끝났다고 알림
                time.sleep(0.2)
                break
            if ppid and os.getppid() != ppid:             # teleop 이 갑자기 사라짐 (창을 닫음 등)
                print("[두 팔] 조종 프로그램이 없어져서 멈춥니다")
                break
            if a.run_seconds is not None and time.monotonic() - t0 > a.run_seconds:
                break
    except KeyboardInterrupt:
        pass
    stop.set()
    for th in ths:
        th.join(timeout=5.0)
    rec.poll()
    time.sleep(0.05)
    for c in list(cams["left"].values()) + list(cams["right"].values()):
        c.close()
    print(f"[끝] 기록 {len(rec.base.saved)}개" + (f" → {rec.base.dir}" if rec.base.saved else ""))
    if world is not None:
        print("[끝] 두 팔이 서로 닿은 적: %s, 다가가지 않게 막은 박자 %d" % ("없음" if world.arm_contact_steps == 0 else f"{world.arm_contact_steps} 번", pg.blocks))
        print("[끝] 시뮬 끊김: " + world.smooth_report(t0 + 5.0))
        world.close()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)                                           # MuJoCo 창·그림 문맥이 파이썬 종료 정리와 부딪혀 코어 덤프 (11/30) → 저장 뒤 바로 끝


if __name__ == "__main__":
    main()
