#!/bin/bash
# 바탕화면 아이콘 'PiPER 시뮬 조종' 이 부르는 스크립트 (11/30, 실물 팔을 석사형이 쓰는 동안).
# 프로그램 하나 (teleop.py --robot sim): 카메라 두 대로 손을 재고, 같은 프로그램 안의 MuJoCo 시뮬 PiPER 를 움직이고, 기록한다.
# 서버를 따로 켜지 않는다. 뜨는 창: 카메라 화면 + MuJoCo 화면.
# 키: SPACE 따라가기, R 기록 시작/끝, B 처음 자세, X 방금 기록 지우기, Q 끝. MuJoCo 창에서 N = 정육면체·판 새 자리.
# 속도 제한은 실물 아이콘(start_piper.sh)과 같게 둬서, 실물과 같은 느낌으로 연습한다.

D=/home/user/smolVLA/webcam_piper
PY=$D/.venv/bin/python                     # MediaPipe + MuJoCo (11/30 mujoco 3.8.1 설치)
SIM_ARGS="--lift 0 --max-speed 0.3 --joint-rate 1.5 --rot-rate 90"
ARGS="--robot sim --cam 0 --cam2 2"

run() {
    cd "$D" || exit 1
    echo "== PiPER 시뮬 조종 (실물 팔 아님) =="
    "$PY" -u teleop.py $ARGS --sim-args "$SIM_ARGS" 2>&1 | grep --line-buffered -v -E "^(INFO|W0000|I0000|WARNING: Logging|Corrupt JPEG)"
    echo
    read -r -p "끝났습니다. 기록은 $D/data 에 있습니다. Enter 로 창 닫기 " _
}

case "$1" in
    run) run ;;
    *) gnome-terminal --title="PiPER 시뮬 조종" --geometry=110x24 -- bash "$D/start_piper_sim.sh" run ;;
esac
