"""시뮬 PiPER 팔 (MuJoCo) — 실물 팔 대신 robot_server.py --robot sim (2026-11-30).

11/30 사용자: "piper 로봇팔 석사형이 써야 한대서 가져갔어. 실물보다 시뮬레이션으로 동작하는지 확인해야 할 것 같아."
실물 팔(robots.AgxBusArm)과 같은 꼴이라 robot_server.py 의 안전장치·처음 자세(B)·기록·follower 를 그대로 쓴다.
  joints() 관절 6개 (rad)   gripper() 집게 폭 (m)   joint_vel()   gripper_force()
  send(q, width)   move_joints(q)   send_gripper(width)   move_mit(q, dq, kp, kd)   hold()   close()

장면은 point_policy/sim_scene.PiperSim (real_piper/kin/robot_full.xml + 책상·정육면체·판, 밑동 (0, 0, 0.90)).
  - 관절: 파이썬 PD + 중력 보상으로 목표 관절을 따라감 (sim_scene 과 같은 KP·KD). 실물 팔 안 제어기의 속도 제한은 없다
    → 속도 제한은 robot_server 의 Mapper(집게 끝 속도·관절 속도)와 HomeMove 가 건다 (실물과 같은 값).
  - 그리퍼: 두 손가락 위치 모터, 한쪽 = 폭/2 (0 ~ 3.5 cm, 실물 시뮬 최대 7 cm 와 같음).
  - MIT 모드: 실물처럼 kp·kd 로 모터를 바로 당기지 않고, 목표 관절만 받는다 (시뮬 PD 그대로). 실물 MIT 확인용이 아님.
  - 물리는 따로 도는 스레드에서 실제 시간 빠르기로 (2 ms 한 걸음). 카메라(손목 robot0_eye_in_hand, 앞 front)는 같은 스레드에서
    cam_hz 로 그려 둔다 (OpenGL 문맥이 그 스레드 것이라).
  - viewer=True 면 MuJoCo 창 (보기용). 창에서 N = 정육면체·판 새 자리 (집게가 정육면체를 들고 있지 않을 때만).

실물에서만 알 수 있는 것 (마찰, 그리퍼 힘, CAN 지연, 실물 관절 제어기의 반응)은 이 시뮬로 확인되지 않는다.
"""
import os
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PP = os.path.join(os.path.dirname(HERE), "point_policy")
if PP not in sys.path:
    sys.path.insert(0, PP)
os.environ.setdefault("MUJOCO_GL", "egl")

import mujoco  # noqa: E402

from common import load_task  # noqa: E402  (point_policy/common.py)
from piper_kin import HOME_Q, TABLE_Z  # noqa: E402
from robots import GRIP_MAX  # noqa: E402
from sim_scene import GRIP_OPEN, KD, KP, PiperSim, sample_layout  # noqa: E402

CAMS = {"wrist": "robot0_eye_in_hand", "front": "front"}


class SimCam:
    """recorder.CamGrabber 와 같은 꼴 (ok, latest, latest_with_time, close). 그림은 SimArm 스레드가 채운다."""

    def __init__(self, arm, name):
        self.arm, self.name, self.ok = arm, name, True

    def latest_with_time(self):
        with self.arm.cam_lock:
            f = self.arm.frames.get(self.name)
        return f if f is not None else (np.zeros((self.arm.cam_h, self.arm.cam_w, 3), np.uint8), time.monotonic(), -1)

    def latest(self):
        return self.latest_with_time()[0]

    def close(self):
        pass


class SimArm:
    is_real = False

    def __init__(self, q0=None, task=None, viewer=False, cam_hz=15.0, cam_size=(640, 480), seed=0, layout=None,
                 cams=("wrist", "front"), realtime=1.0):
        self.task = load_task(task)
        self.cam_w, self.cam_h = int(cam_size[0]), int(cam_size[1])
        self.sim = PiperSim(self.task, offscreen=(max(1920, self.cam_w), max(1080, self.cam_h)))
        self.rng = np.random.default_rng(seed)
        q0 = HOME_Q if q0 is None else np.asarray(q0, np.float64)
        cube_xy, pad_xy = layout if layout is not None else sample_layout(self.task, self.rng)
        self.sim.reset(np.asarray(cube_xy, float), np.asarray(pad_xy, float), q0=q0, settle=0.3)
        self.layout = (np.asarray(cube_xy, float).tolist(), np.asarray(pad_xy, float).tolist())
        s = self.sim
        self.lo = np.array([s.model.jnt_range[s.model.joint(j).id][0] for j in
                            [f"robot0_joint{i}" for i in range(1, 7)]])
        self.hi = np.array([s.model.jnt_range[s.model.joint(j).id][1] for j in
                            [f"robot0_joint{i}" for i in range(1, 7)]])
        self.q_cmd = np.clip(q0.copy(), self.lo, self.hi)
        self.qd_cmd = np.zeros(6)
        self._cmd_t = 0.0
        self.w_cmd = 2 * GRIP_OPEN
        self.lock = threading.Lock()
        self.cam_lock = threading.Lock()
        self.frames = {}
        self.cam_names = [c for c in cams if c]
        self.cam_hz = float(cam_hz)
        self.realtime = float(realtime)
        self.want_viewer = viewer
        self.viewer = None
        self._new_layout = False
        self._stop = False
        self.steps = 0
        self.lag_max = 0.0                     # 실제 시간보다 뒤처진 가장 큰 값 (s)
        self.ready = threading.Event()
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()
        self.ready.wait(10.0)

    # ───────── 물리 스레드 ─────────
    def _ctrl(self):
        s, d = self.sim, self.sim.data
        q, qd = d.qpos[s.jq], d.qvel[s.jd]
        # 11/30: 목표 속도도 넣음 (KD·(목표 속도 − 속도)). 위치만 보면 빠른 손에서 KD/KP × 속도만큼 늦는다 (3 rad/s 면 0.2 rad)
        qd_cmd = self.qd_cmd if time.monotonic() - self._cmd_t < 0.1 else 0.0 * self.qd_cmd
        tau = KP * (self.q_cmd - q) + KD * (qd_cmd - qd) + d.qfrc_bias[s.jd]
        d.ctrl[s.act_j] = np.clip(tau, s.lo, s.hi)
        g = float(np.clip(self.w_cmd / 2, 0.0, GRIP_OPEN))
        d.ctrl[s.act_f] = [g, -g]
        s.closed = self.w_cmd < 0.01                             # sim_scene.success() 의 '놓았나'

    def _render_cams(self, renderers, vopt):
        now = time.monotonic()
        out = {}
        for name in self.cam_names:
            r = renderers[name]
            r.update_scene(self.sim.data, camera=CAMS[name], scene_option=vopt)
            rgb = r.render()
            out[name] = np.ascontiguousarray(rgb[:, :, ::-1])     # BGR (recorder.jpeg 는 OpenCV 순서)
        with self.cam_lock:
            n = self.frames.get("_n", -1) + 1
            for k, v in out.items():
                self.frames[k] = (v, now, n)
            self.frames["_n"] = n

    def _run(self):
        s = self.sim
        dt = s.model.opt.timestep
        renderers, vopt = {}, mujoco.MjvOption()
        vopt.geomgroup[0] = 0                                    # 로봇 충돌 모양은 그림에서 숨김 (sim_scene.render 와 같음)
        vopt.sitegroup[:] = 0
        try:
            for name in self.cam_names:
                renderers[name] = mujoco.Renderer(s.model, self.cam_h, self.cam_w)
        except Exception as e:                                   # noqa: BLE001
            print(f"[시뮬 카메라] 그릴 수 없음 ({e}) — 사진 없이")
            self.cam_names, renderers = [], {}
        if self.want_viewer:
            try:
                from mujoco import viewer as mj_viewer
                self.viewer = mj_viewer.launch_passive(s.model, s.data, key_callback=self._key)
            except Exception as e:                               # noqa: BLE001
                print(f"[시뮬 창] 열 수 없음 ({e}) — 창 없이")
                self.viewer = None
        if self.cam_names:
            self._render_cams(renderers, vopt)
        self.ready.set()
        t_sim0, t_wall0 = 0.0, time.monotonic()
        next_cam = time.monotonic()
        next_view = time.monotonic()
        while not self._stop:
            now = time.monotonic()
            due = (now - t_wall0) * self.realtime - t_sim0
            n = int(due / dt)
            if n > 0:
                n = min(n, 50)                                   # 한 번에 0.1 s 넘게 따라잡지 않음 (밀리면 그냥 늦게 감)
                with self.lock:
                    if self._new_layout:
                        self._apply_new_layout()
                    for _ in range(n):
                        self._ctrl()
                        mujoco.mj_step(s.model, s.data)
                    self.steps += n
                t_sim0 += n * dt
                lag = due - n * dt
                if lag > 0.1:                                    # 계산이 실제 시간을 못 따라감: 시계를 당겨 맞춤
                    self.lag_max = max(self.lag_max, lag)
                    t_wall0 += lag / self.realtime
            if self.cam_names and now >= next_cam:
                with self.lock:
                    self._render_cams(renderers, vopt)
                next_cam = now + 1.0 / self.cam_hz
            if self.viewer is not None and now >= next_view:
                if not self.viewer.is_running():
                    self.viewer = None
                else:
                    with self.lock:
                        self.viewer.sync()
                next_view = now + 1 / 30
            time.sleep(0.001)
        # 11/30: 창(GLFW)을 먼저 닫고, 그림 그리는 문맥(EGL)은 스레드가 끝나며 함께 정리되게 둔다
        # (renderer.close() 를 창과 같이 부르면 끝낼 때 코어 덤프가 났다)
        if self.viewer is not None:
            self.viewer.close()
            self.viewer = None
        self._renderers = renderers                              # 프로그램이 끝날 때까지 붙잡아 둠

    def _key(self, keycode):
        if keycode in (ord("N"), ord("n")):
            self._new_layout = True

    def _apply_new_layout(self):
        """정육면체·판을 새 자리로 (lock 안에서). 집게가 정육면체를 들고 있으면 하지 않는다."""
        self._new_layout = False
        s = self.sim
        if s.cube_lifted():
            print("[시뮬] 정육면체를 들고 있어서 새 자리를 만들지 않음")
            return
        cube_xy, pad_xy = sample_layout(self.task, self.rng)
        a = s.cube_qadr
        s.data.qpos[a:a + 3] = [cube_xy[0], cube_xy[1], TABLE_Z + s.cube_h]
        s.data.qpos[a + 3:a + 7] = [1, 0, 0, 0]
        s.data.qvel[s.model.joint("cube_free").dofadr[0]:s.model.joint("cube_free").dofadr[0] + 6] = 0
        s.model.body_pos[s.pad_body] = [pad_xy[0], pad_xy[1], TABLE_Z]
        mujoco.mj_forward(s.model, s.data)
        self.layout = (cube_xy.tolist(), pad_xy.tolist())
        print("[시뮬] 새 자리: 정육면체 (%.2f, %.2f), 판 (%.2f, %.2f)" % (*cube_xy, *pad_xy))

    def new_layout(self):
        self._new_layout = True

    # ───────── 실물 팔과 같은 꼴 ─────────
    def joints(self):
        with self.lock:
            return self.sim.data.qpos[self.sim.jq].copy()

    def joint_vel(self):
        with self.lock:
            return self.sim.data.qvel[self.sim.jd].copy()

    def gripper(self):
        with self.lock:
            return float(self.sim.data.qpos[self.sim.fq[0]] - self.sim.data.qpos[self.sim.fq[1]])

    def gripper_force(self):
        with self.lock:
            return float(np.abs(self.sim.data.actuator_force[self.sim.act_f]).mean())

    def _set_cmd(self, q, dq=None):
        """관절 목표. 목표 속도는 주면 그것, 아니면 바로 전 목표와의 차이 / 시간 (부드럽게)."""
        q = np.clip(np.asarray(q, np.float64), self.lo, self.hi)
        now = time.monotonic()
        if dq is not None:
            v = np.asarray(dq, np.float64)
        elif self._cmd_t > 0 and 0.002 < now - self._cmd_t < 0.1:
            v = 0.5 * self.qd_cmd + 0.5 * (q - self.q_cmd) / (now - self._cmd_t)
        else:
            v = np.zeros(6)
        self.qd_cmd = np.clip(v, -5.0, 5.0)
        self.q_cmd = q
        self._cmd_t = now

    def send(self, q, width):
        self._set_cmd(q)
        self.w_cmd = float(np.clip(width, 0.0, GRIP_MAX))

    def move_joints(self, q):
        self._set_cmd(q)

    def send_gripper(self, width):
        self.w_cmd = float(np.clip(width, 0.0, GRIP_MAX))

    def move_mit(self, q, dq, kp, kd):
        self._set_cmd(q, dq)

    def hold(self):
        self.q_cmd = self.joints()
        self.qd_cmd = np.zeros(6)
        self._cmd_t = time.monotonic()

    def estop(self):
        self.hold()

    def close(self):
        self._stop = True
        self.th.join(timeout=3.0)

    # ───────── 시뮬에서만 ─────────
    def cameras(self):
        return {name: SimCam(self, name) for name in self.cam_names}

    def scene_row(self):
        """기록 한 줄에 붙일 장면 상태 (정육면체 위치·자세, 판 위치, 들었나, 성공)."""
        with self.lock:
            s = self.sim
            a = s.cube_qadr
            return {"sim_cube": s.data.qpos[a:a + 7].copy(), "sim_pad": s.pad_pos(),
                    "sim_lifted": s.cube_lifted(), "sim_on_pad": s.success()}

    def ee_pose(self):
        with self.lock:
            return self.sim.ee_pose()
