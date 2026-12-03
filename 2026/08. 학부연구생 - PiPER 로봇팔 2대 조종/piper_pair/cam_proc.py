"""카메라 한 대 + 손 찾기를 따로 떼어 돌리는 프로세스 (2026-12-01, 팔 2대 조종의 렉 줄이기).

한 프로그램 안에서 두 카메라 손 찾기 · 손 맞추기 · 그리기를 같이 하면 파이썬이 서로를 기다린다. 카메라마다 프로세스를 하나씩 두면
손 찾기가 다른 일에 밀리지 않는다 (카메라 하나 평균 29 → 21 ms, 나쁜 10% 44 → 22 ms. i7-7700K, 그린 손 영상, 초당 30장).

  부모(teleop_pair.py): CamProc(번호, 폭, 높이, cond) → .out = (사진, 찍힌 때, 몇 번째, 손), 새 결과마다 cond 를 깨운다
  자식: 사진은 공유 메모리(/dev/shm) 네 칸에 돌려 쓰고, 손 점은 파이프로 보낸다. 부모가 끝나면 파이프가 닫혀 저절로 끝난다.
time.monotonic() 은 리눅스에서 프로세스끼리 같은 시계라 찍힌 때를 그대로 쓴다.
"""
import json
import mmap
import os
import pickle
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SLOTS = 4


class VideoCam:
    """시험용: 미리 그린 영상(JPEG 쌍을 담은 pickle)을 제 시간에 내주는 카메라. spec = {path, cam, fps, t0, lead, shift}"""

    def __init__(self, spec):
        import cv2
        self.cv2, self.s, self.ok = cv2, spec, True
        with open(spec["path"], "rb") as f:
            self.video = pickle.load(f)
        self._n, self._f = -1, None

    def latest_with_time(self):
        s, now = self.s, time.monotonic()
        tick = int((now - s["t0"] - s.get("shift", 0.0)) * s["fps"])
        n = int(max(0.0, now - s["t0"] - s["lead"]) * s["fps"])
        n = n % len(self.video) if s.get("loop") else min(n, len(self.video) - 1)
        if tick == getattr(self, "_tick", None):
            return self._f, self._t, self._tick
        if n != self._n:
            self._n, self._f = n, self.cv2.imdecode(np.frombuffer(self.video[n][s["cam"]], np.uint8), 1)
        self._tick, self._t = tick, s["t0"] + s.get("shift", 0.0) + tick / s["fps"]
        return self._f, self._t, self._tick

    def latest(self):
        return self.latest_with_time()[0]

    def close(self):
        pass


def child(a):
    """자식 쪽: 새 사진 → 손 찾기 → 부모에게."""
    import signal
    from multiprocessing.connection import Connection
    signal.signal(signal.SIGINT, signal.SIG_IGN)               # Ctrl+C 는 부모가 처리 (부모가 끝나면 파이프가 닫힘)
    import cv2
    cv2.setNumThreads(1)
    from hand import HandTracker
    from recorder import CamGrabber
    if a.get("cpus"):
        try:
            os.sched_setaffinity(0, a["cpus"])                 # 카메라마다 실제 코어 하나씩 (서로, 시뮬과 겹치지 않게)
        except (OSError, AttributeError):
            pass
    conn = Connection(a["fd"])
    if a.get("video"):
        grab = VideoCam(a["video"])
    else:
        import intrinsics
        fz = None if a["af"] else intrinsics.focus(a["index"], a["w"], a["h"])
        grab = CamGrabber(a["index"], a["w"], a["h"], mjpg=True, fps=30, lock_focus_after=None if a["af"] else 3.0, focus=fz, auto_bright=True)
    t0 = time.monotonic()
    while grab.ok and grab.latest() is None and time.monotonic() - t0 < 5.0:
        time.sleep(0.02)
    f = grab.latest() if grab.ok else None
    if f is None:
        conn.send(("fail", f"카메라 {a['index']} 을 못 엶"))
        return
    H, W = f.shape[:2]
    if H * W * 3 * SLOTS > a["size"]:
        conn.send(("fail", f"카메라 {a['index']} 사진이 너무 큼 ({W}x{H})"))
        return
    with open(a["shm"], "r+b") as fh:
        mem = mmap.mmap(fh.fileno(), a["size"])
    buf = [np.frombuffer(mem, np.uint8, H * W * 3, i * H * W * 3).reshape(H, W, 3) for i in range(SLOTS)]
    tr = HandTracker("right")
    tr.detect(f, time.monotonic() * 1000)                      # 첫 장은 준비 시간이 길어 미리 한 번
    conn.send(("open", H, W))
    seen, k = -1, 0
    stat = [] if os.environ.get("CAM_STAT") else None          # 시험: 시간 재기
    tst = 0.0
    try:
        while True:
            f, tf, n = grab.latest_with_time()
            if f is None or n == seen:
                if conn.poll(0):                               # 부모가 닫음
                    conn.recv()
                time.sleep(0.001)
                continue
            seen = n
            t1 = time.monotonic()
            d = tr.detect(f, tf * 1000)
            t2 = time.monotonic()
            k = (k + 1) % SLOTS
            np.copyto(buf[k], f)
            conn.send(("hand", k, tf, n, d))
            if stat is not None:
                stat.append((t1 - tf, t2 - t1, time.monotonic() - t2))
                if len(stat) == 300:
                    m = np.array(stat[60:]) * 1e3
                    print("[카메라 %d] 시작할 때 사진 나이 %.1f, 손 찾기 %.1f (나쁜 10%% %.1f), 보내기 %.1f ms, 찾은 사진 초당 %.1f" % (
                        a["index"], m[:, 0].mean(), m[:, 1].mean(), np.percentile(m[:, 1], 90), m[:, 2].mean(), 240 / (time.monotonic() - tst)), file=sys.stderr, flush=True)
                elif len(stat) == 60:
                    tst = time.monotonic()
    except (BrokenPipeError, EOFError, ConnectionResetError, OSError):
        pass
    finally:
        grab.close()


def core_groups():
    """실제 코어마다 논리 CPU 번호 묶음 [[0, 4], [1, 5], ...] (모르면 빈 목록)."""
    g = {}
    try:
        for c in sorted(os.sched_getaffinity(0)):
            with open(f"/sys/devices/system/cpu/cpu{c}/topology/core_id") as f:
                g.setdefault(int(f.read()), []).append(c)
    except (OSError, AttributeError, ValueError):
        return []
    return [g[k] for k in sorted(g)]


class CamProc:
    """부모 쪽: 자식 하나를 켜고 결과를 받는다."""

    def __init__(self, index, w, h, cond, af=False, video=None, cpus=None):
        from multiprocessing import Pipe
        self.index, self.cond = index, cond
        self.out, self.error, self.shape = (None, None, -1, None), None, None
        size = w * h * 3 * SLOTS
        base = "/dev/shm" if os.path.isdir("/dev/shm") else None
        fd, self.path = tempfile.mkstemp(prefix="piper_cam_", dir=base)
        os.ftruncate(fd, size)
        self.mem = mmap.mmap(fd, size)
        os.close(fd)
        self.conn, c2 = Pipe()
        spec = {"fd": c2.fileno(), "index": index, "w": w, "h": h, "af": af, "shm": self.path, "size": size, "video": video, "cpus": cpus}
        env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
        self.proc = subprocess.Popen([sys.executable, "-u", os.path.abspath(__file__), json.dumps(spec)], cwd=HERE, pass_fds=(c2.fileno(),), env=env)
        c2.close()
        self.running = True
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()

    def _run(self):
        buf = None
        try:
            while self.running:
                m = self.conn.recv()
                if m[0] == "hand":
                    with self.cond:
                        self.out = (buf[m[1]], m[2], m[3], m[4])
                        self.cond.notify()
                elif m[0] == "open":
                    H, W = m[1:]
                    buf = [np.frombuffer(self.mem, np.uint8, H * W * 3, i * H * W * 3).reshape(H, W, 3) for i in range(SLOTS)]
                    self._unlink()
                    self.shape = (H, W)
                elif m[0] == "fail":
                    self.error = m[1]
        except (EOFError, OSError, TypeError):                 # TypeError: 닫는 중에 읽음
            if self.running and self.error is None:
                self.error = f"카메라 {self.index} 손 찾기가 멈춤"
                print(f"[손 찾기] {self.error} (팔은 멈춥니다. Q 로 끄고 다시 켜세요)")

    def _unlink(self):
        try:
            os.unlink(self.path)
        except OSError:
            pass

    def wait_open(self, t_end):
        while self.shape is None and self.error is None and self.proc.poll() is None and time.monotonic() < t_end:
            time.sleep(0.02)
        return self.shape

    def close(self):
        self.running = False
        try:
            self.conn.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
        self._unlink()


if __name__ == "__main__":
    sys.path.insert(0, HERE)
    child(json.loads(sys.argv[1]))
    os._exit(0)                                                # MediaPipe 끝낼 때 정리에서 멈추는 일을 피함
