#!/bin/bash
# 바탕화면 아이콘 'PiPER 시뮬 조종 (팔 2대)' 이 부르는 스크립트 (12/1).
# 프로그램 하나 (teleop_pair.py): 카메라 두 대로 두 손을 재고, 시뮬 PiPER 두 대를 움직이고, 기록한다. 왼손 → 왼팔, 오른손 → 오른팔.
# 뜨는 창: 카메라 화면 + MuJoCo 화면 (로봇 뒤에서 본 모습).
#   start_piper_sim_pair.sh          정육면체 둘 (팔마다 하나씩)
#   start_piper_sim_pair.sh bar      두 팔로 긴 막대 들기
# 키: SPACE 두 팔 따라가기/멈춤, 1 왼팔만, 2 오른팔만, R 기록, B 처음 자세, X 지우기, N 새 자리, Q 끝.
# 속도 제한은 한 대 아이콘(start_piper.sh, start_piper_sim.sh)과 같다 (teleop_pair.py --arm-args 기본값).

D=/home/user/smolVLA/webcam_piper
PY=$D/.venv/bin/python
SCENE=cubes
[ "$1" = "bar" ] || [ "$2" = "bar" ] && SCENE=bar

run() {
    cd "$D" || exit 1
    echo "== PiPER 시뮬 조종, 팔 2대 (실물 팔 아님) =="
    "$PY" -u teleop_pair.py --robot sim --cam 0 --cam2 2 --scene "$SCENE" 2>&1 | grep --line-buffered -v -E "^(INFO|W0000|I0000|WARNING: Logging|Corrupt JPEG)"
    echo
    read -r -p "끝났습니다. 기록은 $D/data 에 있습니다. Enter 로 창 닫기 " _
}

case "$1" in
    run) run ;;
    *) gnome-terminal --title="PiPER 시뮬 조종 (팔 2대)" --geometry=110x24 -- bash "$D/start_piper_sim_pair.sh" run "$SCENE" ;;
esac
