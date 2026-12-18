#!/bin/bash
# 바탕화면 아이콘 'PiPER 조종' 이 부르는 스크립트 (12/18, 아이콘 하나로 합침).
# 손 9점 + 손목 돌림 (teleop_pair.py) 하나로, 꽂혀 있는 팔 수에 맞춰 켠다:
#   CAN 이 can_left·can_right 로 둘   → 실물 두 대
#   CAN 이 하나 (보통 can0)            → 그 팔이 실물 오른팔, 왼팔은 가상 팔 (오른손으로 조종)
#   CAN 이 이름 없이 둘 (can0, can1)   → 어느 쪽이 왼팔인지 물어봄
#   CAN 이 없음                         → MuJoCo 시뮬 두 대 (실물 아님)
# 키 (카메라 창): SPACE 두 팔, 1 왼팔만, 2 오른팔만, B 처음 자세, R 기록, O 집게 돌리는 방식, TAB 손 점, Q 끝.
#   start_piper_pair.sh        새 터미널 창을 띄워 실행
#   start_piper_pair.sh run    이 터미널에서 바로
#   start_piper_pair.sh sim    팔이 꽂혀 있어도 시뮬로

D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=$D/.venv/bin/python                                        # 카메라·손 (MediaPipe)
FILTER='^(INFO|W0000|I0000|WARNING: Logging|Corrupt JPEG)'

can_list() { ip -br link show type can 2>/dev/null | awk '{print $1}'; }

can_up() {                                                    # 꺼져 있으면 켬 (비밀번호는 사람이 넣음)
    local c=$1
    ip link show "$c" 2>/dev/null | grep -q "state UP" && return 0
    echo "CAN($c) 이 꺼져 있어 켭니다. 비밀번호를 물으면 입력하세요."
    sudo ip link set "$c" down 2>/dev/null
    sudo ip link set "$c" up type can bitrate 1000000 || { echo "CAN($c) 을 못 켬: USB-CAN 어댑터 연결을 확인하세요"; return 1; }
}

arm_ready() {                                                 # 팔이 답하는지, 교시 모드가 아닌지 (듣기만 함, 움직이지 않음)
    local c=$1 out
    while true; do
        out=$("$PY" "$D/save_home.py" --can "$c" --show 2>&1)
        echo "[$c] $(echo "$out" | head -1)"
        if echo "$out" | grep -q "못 받음"; then
            read -r -p "[$c] 팔이 답하지 않습니다. 팔 전원을 켜고 Enter (그만두려면 Ctrl+C) " _
        elif echo "$out" | grep -q "교시"; then
            echo "[$c] 팔이 교시 모드(손으로 끌기)라 명령을 받지 않습니다. 팔을 한 손으로 받친 채 전원을 껐다 켜세요."
            read -r -p "[$c] 껐다 켰으면 Enter (그만두려면 Ctrl+C) " _
        else
            return 0
        fi
    done
}

run() {
    cd "$D" || exit 1
    echo "== PiPER 조종 (손 9점, 손목 돌림) =="
    if [ ! -x "$PY" ]; then
        echo "파이썬 환경이 없습니다. 먼저 이 폴더에서:  bash setup.sh"
        read -r -p "Enter 로 닫기 " _; exit 1
    fi
    mapfile -t CANS < <(can_list)
    ARGS=()
    if [ "$1" = "sim" ] || [ ${#CANS[@]} -eq 0 ]; then
        [ "$1" = "sim" ] || echo "꽂힌 팔(CAN)이 없어 시뮬 두 대로 켭니다 (실물 아님)."
        if [ ! -f "$D/../real_piper/kin/robot_full.xml" ]; then          # 시뮬 로봇 모델은 공개 저장소에 없음 (메시·라이선스)
            echo "시뮬 로봇 모델(real_piper/kin/robot_full.xml)이 없어 시뮬은 켤 수 없습니다. 팔을 USB-CAN 으로 꽂고 다시 켜세요."
            read -r -p "Enter 로 닫기 " _; exit 1
        fi
        ARGS=(--robot sim)
    else
        if printf '%s\n' "${CANS[@]}" | grep -qx can_left && printf '%s\n' "${CANS[@]}" | grep -qx can_right; then
            L=can_left; R=can_right
        elif [ ${#CANS[@]} -eq 1 ]; then
            L=none; R=${CANS[0]}
            echo "팔 한 대 (${R}): 실물 오른팔로 씁니다. 왼팔은 화면 속 가상 팔입니다."
        else
            echo "CAN 이 ${#CANS[@]} 개입니다: ${CANS[*]}"
            echo "  1) ${CANS[0]} = 왼팔, ${CANS[1]} = 오른팔"
            echo "  2) ${CANS[0]} = 오른팔, ${CANS[1]} = 왼팔"
            read -r -p "어느 쪽인가요? (1/2, 모르면 Ctrl+C 로 그만두고 팔 하나씩 꽂아 확인) " ans
            case "$ans" in
                1) L=${CANS[0]}; R=${CANS[1]} ;;
                2) L=${CANS[1]}; R=${CANS[0]} ;;
                *) echo "그만둡니다."; read -r -p "Enter 로 닫기 " _; exit 1 ;;
            esac
        fi
        for c in $L $R; do
            [ "$c" = none ] && continue
            can_up "$c" || { read -r -p "Enter 로 닫기 " _; exit 1; }
            arm_ready "$c"
        done
        ARGS=(--robot agxbus --can-left "$L" --can-right "$R")
    fi
    # 안전 안내의 Enter 는 이 터미널에서 (카메라 창은 그 뒤에 뜸). 출력 거르기는 줄 단위라 안내 줄이 늦게 보일 수 있어 실물일 때는 거르지 않음
    if [ "${ARGS[1]}" = sim ]; then
        "$PY" -u teleop_pair.py "${ARGS[@]}" --cam 0 --cam2 2 2>&1 | grep --line-buffered -v -E "$FILTER"
    else
        "$PY" -u teleop_pair.py "${ARGS[@]}" --cam 0 --cam2 2
    fi
    echo
    read -r -p "끝났습니다. 기록은 $D/data 에 있습니다. Enter 로 창 닫기 " _
}

case "$1" in
    run) run ;;
    sim) run sim ;;
    *) gnome-terminal --title="PiPER 조종" --geometry=110x30 -- bash "$D/start_piper_pair.sh" run ;;
esac
