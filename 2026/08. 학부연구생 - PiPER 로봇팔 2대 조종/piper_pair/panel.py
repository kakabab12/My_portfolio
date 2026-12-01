"""오른쪽 로봇 그림 (teleop.py · robot_server.py 가 같이 씀, 2026-11-15). mediapipe 필요 없음."""
import cv2
import numpy as np

from geometry import A4_D, A4_W
from piper_kin import TABLE_Z

DISP_H = 540
PANEL_W = 400


def robot_panel(kin, q, target, x0, y0, width, follow, rec, extra=()):
    """위에서 본 로봇 책상 (위) + 옆에서 본 모습 (아래). extra = 옆 그림 오른쪽에 쓸 짧은 글 (연결 상태 등)."""
    img = np.full((DISP_H, PANEL_W, 3), 245, np.uint8)
    pts = kin.link_points(q)
    s = 420.0                                                  # 1 m = 420 px
    # 위에서 본 그림: 로봇 앞(x) = 화면 위, 로봇 왼쪽(y) = 화면 왼쪽
    def top(p):
        return (int(PANEL_W / 2 - p[1] * s), int(255 - p[0] * s))
    corners = [(x0 - A4_D / 2, y0 + A4_W / 2), (x0 - A4_D / 2, y0 - A4_W / 2),
               (x0 + A4_D / 2, y0 - A4_W / 2), (x0 + A4_D / 2, y0 + A4_W / 2)]
    cv2.polylines(img, [np.array([top((a, b)) for a, b in corners])], True, (180, 180, 180), 1)
    cv2.drawMarker(img, top((x0, y0)), (120, 120, 120), cv2.MARKER_CROSS, 12, 1)
    cv2.circle(img, top((0, 0)), 14, (90, 90, 90), -1)
    for a, b in zip(pts[:-1], pts[1:]):
        cv2.line(img, top(a), top(b), (60, 60, 60), 3)
    if target is not None:
        cv2.circle(img, top(target), 6, (0, 0, 255), 2)
    cv2.circle(img, top(pts[-1]), 5, (0, 160, 0), -1)
    cv2.putText(img, "robot desk (top)", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    # 옆에서 본 그림: x = 오른쪽, z = 위
    y_tab = DISP_H - 18
    def side(p):
        return (int(30 + p[0] * s * 0.75), int(y_tab - (p[2] - TABLE_Z) * s * 0.75))
    cv2.line(img, (0, y_tab), (PANEL_W, y_tab), (150, 150, 150), 2)
    cv2.line(img, side((x0 - A4_D / 2, 0, TABLE_Z)), side((x0 + A4_D / 2, 0, TABLE_Z)), (180, 180, 180), 4)
    for a, b in zip(pts[:-1], pts[1:]):
        cv2.line(img, side(a), side(b), (60, 60, 60), 3)
    if target is not None:
        cv2.circle(img, side(target), 6, (0, 0, 255), 2)
    cv2.circle(img, side(pts[-1]), 5, (0, 160, 0), -1)
    cv2.putText(img, "robot (side)", (8, 372), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    z = pts[-1][2] - TABLE_Z
    w_txt = f"gripper {width*1000:4.0f} mm" if np.isfinite(width) else "gripper ?"
    lines = [f"tip x {pts[-1][0]*100:5.1f} y {pts[-1][1]*100:5.1f} z {z*100:4.1f} cm",
             w_txt, "FOLLOW ON" if follow else "follow off (SPACE)"]
    if rec:
        lines.append("REC")
    for i, t in enumerate(lines):
        cv2.putText(img, t, (8, 282 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                    (0, 0, 200) if t in ("REC", "FOLLOW ON") else (0, 0, 0), 1)
    for i, t in enumerate(extra):                              # 연결 상태: 옆 그림 오른쪽 빈 곳 ("!" 로 시작하면 빨강)
        cv2.putText(img, t.lstrip("!"), (212, 392 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                    (0, 0, 200) if t.startswith("!") else (0, 0, 0), 1)
    return img


def pair_panel(kin, states, gap, dist=None, rec=False, extra=(), stop=0.02, slow=0.08):
    """팔 두 대를 위에서 본 그림 + 상태 글 (teleop_pair.py, 2026-12-01).
    states: {"left"/"right": {q, tgt, w, follow, hand(손 보임), near(막힌 정도 0~1), msg}} — 관절·목표는 팔 밑동 좌표."""
    img = np.full((DISP_H, PANEL_W, 3), 245, np.uint8)
    s = 330.0                                                  # 1 m = 330 px
    y_base = 280                                               # 밑동 줄 (화면 세로)

    def top(p, yb):
        return (int(PANEL_W / 2 - (p[1] + yb) * s), int(y_base - p[0] * s))
    cv2.putText(img, "two arms, seen from above", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.line(img, (PANEL_W // 2, 40), (PANEL_W // 2, y_base + 10), (215, 215, 215), 1)
    for i in (1, 2, 3, 4, 5):                                  # 앞으로 10 cm 마다
        yy = int(y_base - 0.1 * i * s)
        cv2.line(img, (20, yy), (PANEL_W - 20, yy), (228, 228, 228), 1)
    for side, col in (("left", (190, 90, 20)), ("right", (30, 130, 30))):
        st = states.get(side)
        yb = gap / 2 if side == "left" else -gap / 2
        cv2.circle(img, top((0, 0), yb), 12, (90, 90, 90), -1)
        if st is None or st.get("q") is None:
            continue
        pts = kin.link_points(np.asarray(st["q"], float))
        for a, b in zip(pts[:-1], pts[1:]):
            cv2.line(img, top(a, yb), top(b, yb), col, 4 if st.get("follow") else 2)
        if st.get("tgt") is not None:
            cv2.circle(img, top(st["tgt"], yb), 7, (0, 0, 255), 2)
        cv2.circle(img, top(pts[-1], yb), 5, col, -1)
    if dist is not None:
        bad = dist < stop + 0.015
        warn = dist < slow
        c = (0, 0, 220) if bad else (0, 130, 230) if warn else (60, 120, 60)
        cv2.putText(img, f"arms apart {dist * 100:.0f} cm" + ("  TOO CLOSE" if bad else "  slow" if warn else ""), (8, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, c, 2 if warn else 1)
    for side, x0, col in (("left", 8, (190, 90, 20)), ("right", PANEL_W // 2 + 4, (30, 130, 30))):
        st = states.get(side) or {}
        q = st.get("q")
        lines = [side.upper() + " ARM"]
        if q is not None:
            tip = kin.fk(np.asarray(q, float))[0]
            w = st.get("w")
            lines += [f"x {tip[0]*100:4.0f} y {tip[1]*100:4.0f} z {(tip[2]-TABLE_Z)*100:4.1f} cm",
                      (f"gripper {w*1000:3.0f} mm" if w is not None and np.isfinite(w) else "gripper ?")]
        lines.append("FOLLOW ON" if st.get("follow") else "follow off")
        lines.append("hand seen" if st.get("hand") else "!hand not seen")
        for i, t in enumerate(lines):
            red = t.startswith("!") or t == "FOLLOW ON"
            cv2.putText(img, t.lstrip("!"), (x0, 345 + 19 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.47,
                        (0, 0, 200) if red else (col if i == 0 else (0, 0, 0)), 2 if i == 0 else 1)
    if rec:
        cv2.circle(img, (PANEL_W - 60, 14), 7, (0, 0, 230), -1)
        cv2.putText(img, "REC", (PANEL_W - 48, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 230), 2)
    for i, t in enumerate([e for e in extra if e]):
        cv2.putText(img, t.lstrip("!"), (8, 452 + 18 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 200) if t.startswith("!") else (0, 0, 0), 1)
    return img
