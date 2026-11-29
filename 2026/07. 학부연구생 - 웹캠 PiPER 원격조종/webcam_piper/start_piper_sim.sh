#!/bin/bash
# 바탕화면 아이콘 'PiPER 시뮬 조종' 이 부르는 스크립트 (11/30, 실물 팔을 석사형이 쓰는 동안).
#   start_piper_sim.sh          → 창 두 개를 띄움: 'PiPER 시뮬 서버' (MuJoCo 시뮬 팔 + 창) 와 'PiPER 카메라' (손 재기, 카메라 두 대)
#   start_piper_sim.sh server   → 시뮬 서버만
#   start_piper_sim.sh cam      → 카메라만 (서버가 켜질 때까지 기다렸다가 teleop)
# 끄기: 카메라 창 Q (또는 ESC), 서버 창 Ctrl+C. MuJoCo 창에서 N = 정육면체·판 새 자리.
# 속도 제한은 실물 아이콘(start_piper.sh)과 같게 둬서, 실물과 같은 느낌으로 연습한다.

D=/home/user/smolVLA/webcam_piper
SIM_PY=/home/user/smolVLA/.venv/bin/python                             # MuJoCo 가 깔린 쪽 (시뮬 팔)
CAM_PY=$D/.venv/bin/python                                             # MediaPipe venv (카메라)
PORT=5005
SERVER_ARGS="--robot sim --sim-viewer --lift 0 --max-speed 0.3 --joint-rate 1.5 --rot-rate 90"
CAM_ARGS="--cam 0 --cam2 2 --send 127.0.0.1"

server_up() { ss -Hlun "sport = :$PORT" 2>/dev/null | grep -q .; }

run_server() {
    cd "$D" || exit 1
    echo "== PiPER 시뮬 서버 (MuJoCo, 실물 팔 아님) =="
    if server_up; then
        echo "서버가 이미 켜져 있습니다 (포트 $PORT). 실물 서버나 다른 시뮬 서버를 먼저 끄세요."
        read -r -p "Enter 로 창 닫기 " _; exit 0
    fi
    "$SIM_PY" -u robot_server.py $SERVER_ARGS
    echo
    read -r -p "서버가 끝났습니다. Enter 로 창 닫기 " _
}

run_cam() {
    cd "$D" || exit 1
    echo "== PiPER 카메라 (손 재기) → 시뮬 팔 =="
    if ! server_up; then
        echo "시뮬 서버가 켜질 때까지 기다리는 중..."
        for _ in $(seq 120); do server_up && break; sleep 0.5; done
    fi
    if ! server_up; then
        echo "1분 동안 서버가 켜지지 않아 그만둡니다. 서버 창의 글을 확인하세요."; read -r -p "Enter 로 닫기 " _; exit 1
    fi
    "$CAM_PY" -u teleop.py $CAM_ARGS 2>&1 | grep --line-buffered -v -E "^(INFO|W0000|WARNING: Logging|Corrupt JPEG)"
    echo
    read -r -p "카메라가 끝났습니다. Enter 로 창 닫기 " _
}

case "$1" in
    server) run_server ;;
    cam) run_cam ;;
    *)
        gnome-terminal --title="PiPER 시뮬 서버" --geometry=110x30 -- bash "$D/start_piper_sim.sh" server
        sleep 1
        gnome-terminal --title="PiPER 카메라 (시뮬)" --geometry=110x20 -- bash "$D/start_piper_sim.sh" cam
        ;;
esac
