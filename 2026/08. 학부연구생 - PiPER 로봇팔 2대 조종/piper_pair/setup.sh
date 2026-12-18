#!/bin/bash
# 처음 한 번만 (12/18): 이 폴더에 파이썬 환경(.venv)을 만들고 손 모델을 받는다. 우분투 기준.
#   bash setup.sh
# uv 가 있으면 uv 로 (파이썬 3.12 도 알아서 받음), 없으면 python3 -m venv (우분투는 sudo apt install python3-venv 가 필요할 수 있음).
set -e
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$D"
if command -v uv >/dev/null 2>&1; then
    uv venv -p 3.12 .venv
    uv pip install -p .venv/bin/python -r requirements.txt
else
    python3 -m venv .venv
    .venv/bin/pip install -U pip
    .venv/bin/pip install -r requirements.txt
fi
.venv/bin/python download_models.py
chmod +x start_piper_pair.sh
echo
echo "준비 끝. 다음:"
echo "  1. aruco_a4.pdf 를 A4 로 인쇄해 책상에 붙이기 (가운데 + 가 로봇 기준점)"
echo "  2. 렌즈 보정 (카메라마다 한 번, lens_a4.pdf 인쇄해 손에 들고):  .venv/bin/python intrinsics.py --cams 0 2"
echo "  3. 카메라 겨냥 확인:  .venv/bin/python cam_check.py"
echo "  4. 실행:  ./start_piper_pair.sh   (팔 CAN 이 없으면 시뮬로 켜는데, 시뮬은 로봇 모델 파일이 있어야 함)"
