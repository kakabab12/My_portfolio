"""시뮬 PiPER 두 대 (MuJoCo) — 팔 2대 조종용 (2026-12-01).

12/1 사용자: "로봇팔 2대 사용해서 움직여야 하는데 2대 기준으로 해줘".
한 장면에 PiPER 두 대를 나란히 놓는다: 왼팔 밑동 (0, +gap/2, 0.90), 오른팔 밑동 (0, −gap/2, 0.90), 둘 다 앞(x)을 본다 (기본 gap 0.5 m).
팔마다 PairArm 이 실물 팔(robots.AgxBusArm)·SimArm 과 같은 꼴이라 robot_server 의 안전장치·처음 자세(B)·기록을 그대로 쓴다.
  - 관절 좌표는 팔마다 자기 밑동 기준 (piper_kin 그대로). 세계 좌표는 밑동 y 만큼만 다르다.
  - 제어: PD + 중력 보상 + 목표 속도 앞먹임 (sim_arm.SimArm 과 같은 값).
  - 물리는 한 스레드에서 실제 시간 빠르기로 (2 ms 한 걸음), 카메라 front·wrist_left·wrist_right 도 같은 스레드에서 그린다.

장면 (--scene)
  cubes  정육면체 둘(왼쪽 빨강, 오른쪽 초록)과 판 둘(왼쪽 파랑, 오른쪽 보라). 팔마다 자기 쪽 정육면체를 자기 쪽 판에 놓기
  bar    긴 막대 하나 (길이 34 cm, 4x4 cm) 를 두 팔로 양 끝을 잡아 같이 들어 긴 판 위에 놓기 (한 팔로는 수평으로 못 듦)
실물에서만 알 수 있는 것 (마찰, 그리퍼 힘, CAN 지연, 실제 두 팔 사이 거리)은 이 시뮬로 확인되지 않는다.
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

from piper_kin import HOME_Q, TABLE_Z  # noqa: E402
from robots import GRIP_MAX  # noqa: E402
from sim_scene import FINGERS, GRIP_OPEN, JOINTS, KD, KP, ROBOT_XML, SITE, look_at  # noqa: E402

SIDES = ("left", "right")
PREFIX = {"left": "L_", "right": "R_"}
SIGN = {"left": 1.0, "right": -1.0}
CUBE = 0.045
PAD = 0.10
BAR = (0.02, 0.17, 0.02)                          # 막대 반 폭(x)·반 길이(y, 좌우로 길게)·반 높이 (m)
BAR_PAD = (0.06, 0.20)                            # 막대 판 반 크기 (x, y)
CAMS = {"front": "front", "wrist_left": "L_robot0_eye_in_hand", "wrist_right": "R_robot0_eye_in_hand"}
LIFT_M = 0.02                                     # 이만큼 들리면 '들었음'


class PairCam:
    """recorder.CamGrabber 와 같은 꼴 (ok, latest, latest_with_time, close). 그림은 SimPair 스레드가 채운다."""

    def __init__(self, world, name):
        self.world, self.name, self.ok = world, name, True

    def latest_with_time(self):
        self.world.cam_want = time.monotonic()                 # 12/1: 기록할 때만 제 박자로 그린다 (아니면 초당 5장)
        with self.world.cam_lock:
            f = self.world.frames.get(self.name)
        return f if f is not None else (np.zeros((self.world.cam_h, self.world.cam_w, 3), np.uint8), time.monotonic(), -1)

    def latest(self):
        return self.latest_with_time()[0]

    def close(self):
        pass


class PairArm:
    """두 대 중 한 대. robot_server 가 쓰는 팔 함수들 (관절은 이 팔 밑동 기준)."""
    is_real = False

    def __init__(self, world, side):
        self.w, self.side = world, side
        m = world.model
        p = PREFIX[side]
        self.jq = np.array([m.joint(p + j).qposadr[0] for j in JOINTS])
        self.jd = np.array([m.joint(p + j).dofadr[0] for j in JOINTS])
        self.fq = np.array([m.joint(p + j).qposadr[0] for j in FINGERS])
        self.act_j = np.array([m.actuator(f"{p}robot0_torq_j{i}").id for i in range(1, 7)])
        self.act_f = np.array([m.actuator(f"{p}gripper0_gripper_finger_joint{i}").id for i in (1, 2)])
        self.tlo = np.array([m.actuator_ctrlrange[a][0] for a in self.act_j])
        self.thi = np.array([m.actuator_ctrlrange[a][1] for a in self.act_j])
        self.lo = np.array([m.jnt_range[m.joint(p + j).id][0] for j in JOINTS])
        self.hi = np.array([m.jnt_range[m.joint(p + j).id][1] for j in JOINTS])
        self.site = m.site(p + SITE).id
        self.q_cmd = np.clip(world.q0, self.lo, self.hi)
        self.qd_cmd = np.zeros(6)
        self._cmd_t = 0.0
        self.w_cmd = 2 * GRIP_OPEN

    def _ctrl(self, d, now):
        q, qd = d.qpos[self.jq], d.qvel[self.jd]
        qd_cmd = self.qd_cmd if now - self._cmd_t < 0.1 else np.zeros(6)
        tau = KP * (self.q_cmd - q) + KD * (qd_cmd - qd) + d.qfrc_bias[self.jd]
        d.ctrl[self.act_j] = np.clip(tau, self.tlo, self.thi)
        g = float(np.clip(self.w_cmd / 2, 0.0, GRIP_OPEN))
        d.ctrl[self.act_f[0]], d.ctrl[self.act_f[1]] = g, -g

    # ───────── 실물 팔과 같은 꼴 ─────────
    def joints(self):
        with self.w.lock:
            return self.w.data.qpos[self.jq].copy()

    def joint_vel(self):
        with self.w.lock:
            return self.w.data.qvel[self.jd].copy()

    def gripper(self):
        with self.w.lock:
            return float(self.w.data.qpos[self.fq[0]] - self.w.data.qpos[self.fq[1]])

    def gripper_force(self):
        with self.w.lock:
            return float(np.abs(self.w.data.actuator_force[self.act_f]).mean())

    def _set_cmd(self, q, dq=None):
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
        pass                                              # 세상(SimPair)은 pair_server 가 닫는다

    def ee_pos(self):
        """집게 끝 (세계 좌표)."""
        with self.w.lock:
            return self.w.data.site_xpos[self.site].copy()


class SimPair:
    def __init__(self, gap=0.5, scene="cubes", q0=None, viewer=False, cam_hz=15.0, cam_size=(640, 480), seed=0,
                 cams=tuple(CAMS), realtime=1.0, layout=None):
        self.gap, self.scene = float(gap), scene
        self.cam_w, self.cam_h = int(cam_size[0]), int(cam_size[1])
        self.q0 = HOME_Q.copy() if q0 is None else np.asarray(q0, np.float64).copy()
        self.model = self._build()
        self.data = mujoco.MjData(self.model)
        self.rng = np.random.default_rng(seed)
        self.lock = threading.Lock()
        self.cam_lock = threading.Lock()
        self.frames = {}
        self.cam_names = [c for c in cams if c]
        self.cam_hz, self.realtime = float(cam_hz), float(realtime)
        self.want_viewer, self.viewer = viewer, None
        self.cam_want = -1e9
        self._new_layout, self._stop = False, False
        self.steps, self.lag_max = 0, 0.0
        self.view_t, self.step_gap = [], []                   # 12/2: 창을 새로 그린 때, 물리 한 번 돌린 사이 (끊김 재기)
        self.arm_contact_steps = 0                        # 두 팔이 서로 닿은 걸음 수 (0 이어야 함)
        self.arms = {s: PairArm(self, s) for s in SIDES}
        self._geom_side = np.zeros(self.model.ngeom, np.int8)
        for g in range(self.model.ngeom):
            n = self.model.body(self.model.geom_bodyid[g]).name
            self._geom_side[g] = 1 if n.startswith("L_") else 2 if n.startswith("R_") else 0
        self.objs = ["cube_left", "cube_right"] if scene == "cubes" else ["bar"]
        self.pads = ["pad_left", "pad_right"] if scene == "cubes" else ["pad_bar"]
        self.obj_q = {o: int(self.model.joint(o + "_free").qposadr[0]) for o in self.objs}
        self.obj_v = {o: int(self.model.joint(o + "_free").dofadr[0]) for o in self.objs}
        self.pad_b = {p: self.model.body(p).id for p in self.pads}
        self.layout = layout if layout is not None else self._sample()
        self._reset()
        self.ready = threading.Event()
        self.th = threading.Thread(target=self._run, daemon=True)
        self.th.start()
        self.ready.wait(15.0)

    # ───────── 장면 만들기 ─────────
    def _build(self):
        spec = mujoco.MjSpec()
        spec.compiler.degree = False
        spec.option.timestep = 0.002
        spec.option.integrator = mujoco.mjtIntegrator.mjINT_IMPLICITFAST
        spec.visual.global_.offwidth = max(1920, self.cam_w)
        spec.visual.global_.offheight = max(1080, self.cam_h)
        wb = spec.worldbody
        for s in SIDES:
            ch = mujoco.MjSpec.from_file(str(ROBOT_XML))
            ch.compiler.degree = False
            spec.attach(ch, prefix=PREFIX[s], frame=wb.add_frame(pos=[0, SIGN[s] * self.gap / 2, 0]))
        wb.add_light(pos=[0.3, 0.0, 2.4], dir=[0, 0, -1], diffuse=[0.7, 0.7, 0.7], castshadow=True)
        wb.add_light(pos=[1.2, -0.8, 1.8], dir=[-0.6, 0.4, -0.6], diffuse=[0.35, 0.35, 0.35], castshadow=False)
        wb.add_geom(name="floor", type=mujoco.mjtGeom.mjGEOM_PLANE, size=[3, 3, 0.1], rgba=[0.55, 0.55, 0.58, 1], group=2)
        wb.add_geom(name="table", type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0.25, 0.0, TABLE_Z / 2],
                    size=[0.45, 0.45 + self.gap / 2, TABLE_Z / 2], rgba=[0.80, 0.76, 0.70, 1],
                    friction=[1.0, 0.005, 0.0001], group=2)

        def obj(name, size, rgba, mass):
            b = wb.add_body(name=name, pos=[0.3, 0, TABLE_Z + size[2]])
            b.add_freejoint(name=name + "_free")
            b.add_geom(name=name + "_geom", type=mujoco.mjtGeom.mjGEOM_BOX, size=list(size), rgba=rgba, mass=mass,
                       friction=[1.2, 0.005, 0.0001], condim=4, group=2)

        def pad(name, half, rgba):
            b = wb.add_body(name=name, pos=[0.3, 0, TABLE_Z])
            b.add_geom(name=name + "_geom", type=mujoco.mjtGeom.mjGEOM_BOX, pos=[0, 0, 0.0005],
                       size=[half[0], half[1], 0.0005], rgba=rgba, contype=0, conaffinity=0, group=2)
        if self.scene == "cubes":
            h = CUBE / 2
            obj("cube_left", (h, h, h), [0.85, 0.2, 0.15, 1], 0.05)
            obj("cube_right", (h, h, h), [0.15, 0.65, 0.25, 1], 0.05)
            pad("pad_left", (PAD / 2, PAD / 2), [0.15, 0.35, 0.85, 1])
            pad("pad_right", (PAD / 2, PAD / 2), [0.55, 0.25, 0.75, 1])
        elif self.scene == "bar":
            obj("bar", BAR, [0.90, 0.55, 0.10, 1], 0.15)
            pad("pad_bar", BAR_PAD, [0.15, 0.35, 0.85, 1])
        else:
            raise ValueError(f"모르는 장면 {self.scene}")
        wb.add_camera(name="front", pos=[1.25, 0.0, 1.62], quat=look_at([1.25, 0.0, 1.62], [0.22, 0.0, 0.93]), fovy=50)
        wb.add_camera(name="top", pos=[0.28, 0.0, 2.1], quat=look_at([0.28, 0.0, 2.1], [0.28, 0.0, 0.9], up=(1, 0, 0)), fovy=45)
        wb.add_camera(name="side", pos=[0.95, -0.95, 1.55], quat=look_at([0.95, -0.95, 1.55], [0.2, 0.0, 0.95]), fovy=50)
        return spec.compile()

    def _sample(self):
        """물체·판 자리 (세계 좌표 xy). 팔이 편히 닿는 곳: 밑동에서 앞 20~36 cm, 자기 밑동 좌우 13 cm 안."""
        r = self.rng
        if self.scene == "bar":
            x = r.uniform(0.22, 0.27)
            return {"bar": [float(x), float(r.uniform(-0.02, 0.02))], "pad_bar": [float(x + r.uniform(0.11, 0.13)), 0.0]}
        out = {}
        for s in SIDES:
            cy = SIGN[s] * self.gap / 2
            for _ in range(1000):
                c = np.array([r.uniform(0.20, 0.36), cy + r.uniform(-0.13, 0.13)])
                p = np.array([r.uniform(0.20, 0.36), cy + r.uniform(-0.13, 0.13)])
                if np.linalg.norm(c - p) >= 0.13:
                    break
            out[f"cube_{s}"], out[f"pad_{s}"] = c.tolist(), p.tolist()
        return out

    def _place(self):
        for o in self.objs:
            a = self.obj_q[o]
            h = BAR[2] if o == "bar" else CUBE / 2
            self.data.qpos[a:a + 3] = [*self.layout[o], TABLE_Z + h]
            self.data.qpos[a + 3:a + 7] = [1, 0, 0, 0]
            self.data.qvel[self.obj_v[o]:self.obj_v[o] + 6] = 0
        for p in self.pads:
            self.model.body_pos[self.pad_b[p]] = [*self.layout[p], TABLE_Z]

    def _reset(self):
        mujoco.mj_resetData(self.model, self.data)
        for s in SIDES:
            a = self.arms[s]
            self.data.qpos[a.jq] = a.q_cmd
            self.data.qpos[a.fq] = [GRIP_OPEN, -GRIP_OPEN]
        self._place()
        mujoco.mj_forward(self.model, self.data)
        for _ in range(150):
            for s in SIDES:
                self.arms[s]._ctrl(self.data, 0.0)
            mujoco.mj_step(self.model, self.data)

    # ───────── 물리 스레드 ─────────
    def _render_cams(self, renderers, vopt):
        now = time.monotonic()
        out = {}
        for name in self.cam_names:
            r = renderers[name]
            with self.lock:                               # 장면을 옮기는 동안만 잡고, 그리는 동안은 놓는다 (제어가 안 기다리게)
                r.update_scene(self.data, camera=CAMS[name], scene_option=vopt)
            out[name] = np.ascontiguousarray(r.render()[:, :, ::-1])
        with self.cam_lock:
            n = self.frames.get("_n", -1) + 1
            for k, v in out.items():
                self.frames[k] = (v, now, n)
            self.frames["_n"] = n

    def _check_contacts(self):
        d = self.data
        if d.ncon:
            g = d.contact.geom[:d.ncon]
            s = self._geom_side[g]
            if np.any(s[:, 0] * s[:, 1] == 2):            # 한쪽은 왼팔, 한쪽은 오른팔
                self.arm_contact_steps += 1

    def _run(self):
        dt = self.model.opt.timestep
        renderers, vopt = {}, mujoco.MjvOption()
        vopt.geomgroup[0] = 0
        vopt.sitegroup[:] = 0
        try:
            for name in self.cam_names:
                renderers[name] = mujoco.Renderer(self.model, self.cam_h, self.cam_w)
        except Exception as e:                            # noqa: BLE001
            print(f"[시뮬 카메라] 그릴 수 없음 ({e}) — 사진 없이")
            self.cam_names, renderers = [], {}
        if self.want_viewer:
            try:
                from mujoco import viewer as mj_viewer
                self.viewer = mj_viewer.launch_passive(self.model, self.data, key_callback=self._key,
                                                       show_left_ui=False, show_right_ui=False)
                with self.viewer.lock():
                    self.viewer.cam.lookat[:] = [0.2, 0.0, 0.95]
                    # 로봇 뒤에서 본다 (화면 왼쪽 = 왼팔, 사람이 자기 두 손을 보는 것과 같은 쪽)
                    self.viewer.cam.distance, self.viewer.cam.azimuth, self.viewer.cam.elevation = 1.35, 0.0, -45.0
                    self.viewer.opt.geomgroup[0] = 0
            except Exception as e:                        # noqa: BLE001
                print(f"[시뮬 창] 열 수 없음 ({e}) — 창 없이")
                self.viewer = None
        if self.cam_names:
            self._render_cams(renderers, vopt)
        self.ready.set()
        t_sim0, t_wall0 = 0.0, time.monotonic()
        next_cam = next_view = time.monotonic()
        while not self._stop:
            now = time.monotonic()
            due = (now - t_wall0) * self.realtime - t_sim0
            n = int(due / dt)
            if n > 0:
                n = min(n, 50)
                self.step_gap.append(now)
                if len(self.step_gap) > 20000:
                    del self.step_gap[:10000]
                with self.lock:
                    if self._new_layout:
                        self._apply_new_layout()
                    for _ in range(n):
                        t_ = time.monotonic()
                        for s in SIDES:
                            self.arms[s]._ctrl(self.data, t_)
                        mujoco.mj_step(self.model, self.data)
                    self._check_contacts()
                    self.steps += n
                t_sim0 += n * dt
                lag = due - n * dt
                if lag > 0.1:
                    self.lag_max = max(self.lag_max, lag)
                    t_wall0 += lag / self.realtime
            if self.cam_names and now >= next_cam:
                self._render_cams(renderers, vopt)
                next_cam = now + 1.0 / (self.cam_hz if now - self.cam_want < 0.5 else min(5.0, self.cam_hz))
            elif self.cam_names and now - self.cam_want < 0.5 and next_cam - now > 1.0 / self.cam_hz:
                next_cam = now                                 # 방금 기록을 시작함: 바로 그린다
            if self.viewer is not None and now >= next_view:
                if not self.viewer.is_running():
                    self.viewer = None
                else:
                    with self.lock:
                        self.viewer.sync()
                    self.view_t.append(time.monotonic())
                    if len(self.view_t) > 20000:
                        del self.view_t[:10000]
                next_view = now + 1 / 30
            time.sleep(0.001)
        if self.viewer is not None:
            self.viewer.close()
            self.viewer = None
        self._renderers = renderers                       # 프로그램이 끝날 때까지 붙잡아 둠 (닫는 순서 때문에 코어 덤프, 11/30)

    def smooth_report(self, since=0.0):
        """창 그리기·물리 박자가 끊긴 정도 (12/2). 돌려줌 글 한 줄."""
        out = []
        for name, ts in (("창", self.view_t), ("물리", self.step_gap)):
            t = np.array([x for x in ts if x >= since])
            if len(t) < 10:
                continue
            d = np.diff(t) * 1000
            out.append("%s 초당 %.0f번, 100 ms 넘게 멈춤 %d번, 가장 긴 멈춤 %.0f ms" % (name, len(d) / (t[-1] - t[0]), int((d > 100).sum()), d.max()))
        return " / ".join(out)

    def _key(self, keycode):
        if keycode in (ord("N"), ord("n")):
            self._new_layout = True

    def _apply_new_layout(self):
        self._new_layout = False
        if any(self.lifted(o) for o in self.objs):
            print("[시뮬] 물체를 들고 있어서 새 자리를 만들지 않음")
            return
        self.layout = self._sample()
        self._place()
        mujoco.mj_forward(self.model, self.data)
        print("[시뮬] 새 자리: " + ", ".join(f"{k} ({v[0]:.2f}, {v[1]:.2f})" for k, v in self.layout.items()))

    def new_layout(self):
        self._new_layout = True

    # ───────── 장면 상태 ─────────
    def obj_pos(self, o):
        a = self.obj_q[o]
        return self.data.qpos[a:a + 3].copy()

    def lifted(self, o):
        h = BAR[2] if o == "bar" else CUBE / 2
        return bool(self.obj_pos(o)[2] > TABLE_Z + h + LIFT_M)

    def on_pad(self, o):
        """물체 가운데가 자기 판 위에 내려앉았고, 그 팔(막대는 두 팔) 그리퍼가 1 cm 넘게 열려 있으면."""
        p = self.pads[0] if o == "bar" else o.replace("cube", "pad")
        c, pd = self.obj_pos(o), self.model.body_pos[self.pad_b[p]]
        half = BAR_PAD if o == "bar" else (PAD / 2, PAD / 2)
        h = BAR[2] if o == "bar" else CUBE / 2
        ok = abs(c[0] - pd[0]) < half[0] and abs(c[1] - pd[1]) < half[1] and c[2] < TABLE_Z + h + 0.01
        arms = SIDES if o == "bar" else (o.split("_")[1],)
        return bool(ok and all(self.arms[s].w_cmd > 0.01 for s in arms))

    def bar_tilt_deg(self):
        """막대가 수평에서 기운 각 (도)."""
        a = self.obj_q["bar"]
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, self.data.qpos[a + 3:a + 7])
        return float(np.degrees(np.arcsin(np.clip(abs(R.reshape(3, 3)[2, 1]), 0, 1))))

    def scene_row(self):
        """기록 한 줄에 붙일 장면 상태."""
        with self.lock:
            out = {}
            for o in self.objs:
                a = self.obj_q[o]
                out[f"sim_{o}"] = self.data.qpos[a:a + 7].copy()
                out[f"sim_{o}_lifted"] = self.lifted(o)
                out[f"sim_{o}_on_pad"] = self.on_pad(o)
            for p in self.pads:
                out[f"sim_{p}"] = self.model.body_pos[self.pad_b[p]].copy()
            return out

    def cameras(self):
        return {n: PairCam(self, n) for n in self.cam_names}

    def render(self, cam="front", w=1280, h=720):
        """그림 한 장 (시험·일지용, 다른 스레드에서 부르지 말 것 — 물리 스레드를 멈춘 뒤)."""
        r = mujoco.Renderer(self.model, h, w)
        v = mujoco.MjvOption()
        v.geomgroup[0] = 0
        v.sitegroup[:] = 0
        r.update_scene(self.data, camera=cam, scene_option=v)
        return r.render()

    def close(self):
        self._stop = True
        self.th.join(timeout=3.0)
