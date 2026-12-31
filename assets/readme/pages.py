"""README 배너에 들어갈 글과 그림 목록. 고친 뒤 `python3 assets/readme/build.py` 를 돌린다.

kind: hero = 사진 배너, banner = 선 그림 배너, small = 하위 문서용 작은 배너
pics: (파일, 움직이는 그림이면 몇 번째 장면 0~1, 자를 자리 왼쪽·위·오른쪽·아래 비율)
"""
HOME = "포트폴리오"
YT = "https://www.youtube.com/shorts/RBSCCwu8Yuc"
LAB = "https://github.com/kakabab12/LAB-1309"
Y26, Y25, Y24, Y21, ME = "2026/", "2025/", "2024/", "2021/", "개인 프로젝트/"
P1 = Y26 + "01. 광명테크 인턴 - 배리어프리 키오스크"
P2 = Y26 + "02. SW파일럿 - TurtleBot3 자율주행 로봇"
P3 = Y26 + "03. 캡스톤 - 스마트팩토리 비전검사"
P4 = Y26 + "04. 메디컬 머신러닝 대회"
P5 = Y26 + "05. 웹캠 로봇팔 원격조종"
P6 = Y26 + "06. 웹서버 DB 연동 기초"
P7 = Y26 + "07. 학부연구생 - 웹캠 PiPER 원격조종"
P8 = Y26 + "08. 학부연구생 - PiPER 로봇팔 2대 조종"
P11 = Y26 + "11. 학부연구생 - 말로 시키는 로봇팔 AI"
Q1 = Y25 + "01. 캡스톤 - 라즈베리파이 선별시스템"
Q2 = Y25 + "02. SW파일럿 - 웹 로봇제어 UI"
Q3 = Y25 + "03. XAMPP 웹 자기소개서"
vla = ("assets/readme/vla_장면1135_1.png", 0, None)
vla_after = ("assets/readme/vla_장면1135_2.png", 0, None)
two = (P8 + "/assets/시뮬_팔2대.gif", .5, (.14, .13, .86, .73))
hands = (P8 + "/assets/손9점_웹캠2대_1216.gif", .5, (0, .14, .5, 1))
kiosk = (P1 + "/assets/headtracker_nose.gif", .875, (0, .07, 1, .5))
chart = (P1 + "/리모콘 ui/gesture_kiosk/데이터 수치/그림/10_카메라위치.png", 0, (0, .12, 1, 1))
patrol = (P2 + "/assets/patrol_map.png", 0, (-.42, .0, 1.42, .85))
patrol_s = (P2 + "/assets/patrol_map.png", 0, (-.05, .0, 1.05, .85))
cell = (P3 + "/assets/실물_전체구성_0528.jpg", 0, None)
act = (P3 + "/assets/실물_ACT_1층적재.gif", .5, None)
medical = (P4 + "/assets/dashboard_result.png", 0, (.1, .33, .9, .73))
arm = (P5 + "/assets/joint_mapping.png", 0, None)
guest = (P6 + "/assets/guestbook_add.gif", .9, None)
screen = (P7 + "/assets/실물_조종화면.png", 0, (0, .22, .42, 1))
pp = (P7 + "/point_policy/img/pp_sim_4k.gif", .5, (.1, .12, .9, 1))

PAGES = {
    "README.md": dict(slug="home", kind="hero", eyebrow="이지용  ·  개발 포트폴리오", title="카메라로 사람을 읽어\n기계를 움직입니다",
                      sub="키오스크 입력 장치, 자율주행 로봇, 비전 검사 설비,\n연구실 로봇팔을 만들었습니다", chips=["컴퓨터 비전", "로봇", "실시간 추론"],
                      pics=[vla, kiosk, cell, patrol_s, medical, two], layout="grid", stats="stats_home",
                      buttons=[("로봇팔 시연 영상", "play", YT, 1), ("프로젝트 보기", "home", "#한눈에-보기"), ("연구 기록 LAB-1309", "book", LAB), ("기술 용어집", "doc", "기술_용어집.md"), ("실행 가이드", "code", "실행_가이드.md")]),
}


def add(path, slug, kind, eyebrow, title, sub, **k):
    PAGES[path.rstrip("/") + "/README.md"] = dict(slug=slug, kind=kind, eyebrow=eyebrow, title=title, sub=sub, **k)


add(Y26, "2026", "hero", "포트폴리오  ·  2026", "2026년 작업", "학부연구생, 기업 인턴, 캡스톤, 팀 로봇,\n대회까지 아홉 가지입니다", name="2026년",
    chips=["프로젝트 9개"], pics=[vla, kiosk, patrol_s, cell, medical, arm, screen, two], layout="grid")
add(P1, "2601", "hero", "2026  ·  01  ·  기업 인턴", "배리어프리 키오스크\n입력 장치", "손을 쓰기 어려운 사람이 고개와 입만으로\n민원발급기를 쓰게 합니다", name="01 배리어프리 키오스크",
    chips=["2026.07 ~ 09", "MediaPipe", "OpenVINO", "웹캠 1대"], pics=[chart, kiosk], layout="two", stats="stats_01",
    buttons=[("최종본 코드", "code", P1 + "/리모콘 ui/gesture_kiosk/README.md", 1), ("개발일지 42편", "book", P1 + "/광명테크 개발 일지"), ("측정 그림", "chart", P1 + "/리모콘 ui/gesture_kiosk/데이터 수치/그림/README.md")])
add(P2, "2602", "hero", "2026  ·  02  ·  팀 프로젝트", "TurtleBot3\n자율주행 로봇", "네 가지 방법으로 조종하고, 지도를 만들어\n스스로 순찰합니다", name="02 TurtleBot3",
    chips=["2026.08", "ROS 2", "SLAM · Nav2", "Jetson"], pics=[patrol], layout="one")
add(P3, "2603", "hero", "2026  ·  03  ·  캡스톤 2단계", "스마트팩토리\n비전 검사", "색을 나누고 무게 숫자를 읽어\n로봇팔이 통을 쌓습니다", name="03 스마트팩토리 비전 검사",
    chips=["2026 1학기", "4인 팀", "TensorRT", "ACT"], pics=[cell, act], layout="tall")
add(P4, "2604", "hero", "2026  ·  04  ·  대회", "수술 위험도와\n수술 시간 예측", "수술 전 데이터로 예측하고\n그렇게 판단한 근거까지 보여 줍니다", name="04 수술 위험도 예측",
    chips=["2026.05", "LightGBM", "XGBoost", "SHAP"], pics=[medical], layout="one")
add(P5, "2605", "hero", "2026  ·  05  ·  개인", "웹캠 하나로\n로봇팔 원격조종", "팔꿈치를 90° 굽히면\n로봇도 90° 굽게 했습니다", name="05 웹캠 로봇팔",
    chips=["2026.08", "MediaPipe", "SO-ARM-101", "lerobot"], pics=[arm], layout="one")
add(P6, "2606", "hero", "2026  ·  06  ·  학습", "웹 서버와 DB\n연동 기초", "같은 방명록을 서버와 DB만 바꿔 만들고\n15챕터 교재를 썼습니다", name="06 웹서버 + DB",
    chips=["Flask", "FastAPI", "SQLite", "MongoDB"], pics=[guest], layout="one")
add(P7, "2607", "hero", "2026  ·  07  ·  학부연구생", "웹캠으로 실물\nPiPER 원격조종", "사람 손을 재서 연구실 로봇팔이\n따라 집게 합니다", name="07 웹캠 PiPER",
    chips=["2026.11", "MediaPipe", "삼각측량", "CAN"], pics=[screen, pp], layout="two",
    buttons=[("시연 영상", "play", YT, 1), ("이어서 만든 팔 두 대 조종", "home", P8 + "/README.md"), ("코드", "code", P7 + "/webcam_piper/README.md"), ("연구 기록", "book", LAB)])
add(P8, "2608", "hero", "2026  ·  08  ·  학부연구생", "두 손으로\n로봇팔 두 대 조종", "왼손은 왼팔을, 오른손은 오른팔을 움직이고\n두 팔이 부딪히지 않게 막습니다", name="08 PiPER 팔 2대",
    chips=["2026.12", "MediaPipe", "삼각측량", "MuJoCo"], pics=[two, hands], layout="two", stats="stats_08",
    buttons=[("실물로 해 본 결과", "chart", "#실물-로봇팔로-처음-1218", 1), ("한 대 조종 (07번)", "home", P7 + "/README.md"), ("연구 기록", "book", LAB + "/tree/main/13_PiPER_팔2대_조종")])
add(Y25, "2025", "banner", "포트폴리오  ·  2025", "2025년 작업", "라즈베리파이 선별 시스템, 웹으로 움직이는 로봇, 웹 자기소개서", name="2025년", motif="webrobot")
add(Q1, "2501", "hero", "2025  ·  01  ·  캡스톤 1단계", "라즈베리파이\n선별 시스템", "카메라로 크기와 불량을 가려\n로봇팔이 상자를 나누어 놓습니다", name="01 라즈베리파이 선별",
    chips=["2025 2학기", "YOLOv8-seg", "ONNX", "Flask"], pics=[(Q1 + "/assets/arm_sort.jpg", 0, None), (Q1 + "/assets/dashboard.png", 0, None)], layout="two",
    buttons=[("시연 영상", "play", "https://www.youtube.com/shorts/V4KHITXtLEk", 1), ("영상 4편 모두 보기", "home", "#시연-영상"), ("2단계 (2026)", "chart", P3 + "/README.md")])
add(Q2, "2502", "hero", "2025  ·  02  ·  SW파일럿", "웹으로 움직이는\n로봇 관제 화면", "화면을 누르면 그 자리의 좌표를\nROS로 보냅니다", name="02 웹 로봇제어 UI",
    chips=["2025", "roslib.js", "Canvas"], pics=[(Q2 + "/assets/robotui.gif", .75, None)], layout="one")
add(Q3, "2503", "banner", "2025  ·  03  ·  수업 과제", "XAMPP 웹 자기소개서", "Apache, PHP, MySQL 위에서 만든 첫 자기소개 사이트 (2025-07)", name="03 XAMPP 웹 자기소개서", motif="browser")
add(Y24, "2024", "banner", "포트폴리오  ·  2024", "2024년 작업", "임베디드 리눅스와 웹 DB 연동을 배운 해입니다", name="2024년", motif="delivery")
add(Y24 + "01. 임베디드 리눅스 - 배달감지 카메라", "2401", "hero", "2024  ·  01  ·  수업 프로젝트", "배달감지 카메라", "현관 앞에 상자가 놓이면\n화면에 알려 줍니다", name="01 배달감지 카메라",
    chips=["2024 2학기", "임베디드 리눅스"], pics=[(Y24 + "01. 임베디드 리눅스 - 배달감지 카메라/assets/delivery_detect.gif", .5, None)], layout="one")
add(Y24 + "02. ASP + DB 연동", "2402", "banner", "2024  ·  02  ·  수업 과제", "ASP + DB 연동", "Access 데이터베이스를 조회하고, 넣고, 고치고, 지웠습니다", name="02 ASP + DB", motif="server")
add(Y21, "2021", "banner", "포트폴리오  ·  2021", "2021년 작업", "Node.js와 MongoDB를 처음 써 본 해입니다", name="2021년", motif="browser")
add(Y21 + "01. Express 블로그 - 게시판", "2101", "hero", "2021  ·  01  ·  수업 실습", "Express 블로그", "글을 쓰고 읽고\n댓글을 다는 게시판입니다", name="01 Express 블로그",
    chips=["2021.06", "Node.js", "MongoDB"], pics=[(Y21 + "01. Express 블로그 - 게시판/201119160이지용 실행화면-1.PNG", 0, (.275, .08, .725, .48))], layout="one")
add(ME, "me", "banner", "포트폴리오  ·  개인 프로젝트", "개인 프로젝트", "연도를 정하기 어렵거나 오래 이어 온 작업입니다", name="개인 프로젝트", motif="terminal")
add(ME + "고클린 - 윈도우 최적화 도구", "me_goclean_top", "small", "개인 프로젝트", "고클린, 윈도우 최적화 도구", "배치 파일에서 시작해 두 번 다시 만든 윈도우 도구입니다", motif="terminal", name="윈도우 최적화 도구")
add(ME + "고클린 - 윈도우 최적화 도구/beta.ver", "me_goclean", "hero", "개인 프로젝트  ·  윈도우 도구", "SYSTEM CLEANER", "PC 청소, 게임 모드, 진단을\n한 화면에 모았습니다", name="BETA 1.0",
    chips=["BETA 1.0", "Python", "exe 배포"], pics=[(ME + "고클린 - 윈도우 최적화 도구/beta.ver/demo/demo.gif", .125, None)], layout="one")

# 01 키오스크 아래
E = "2026  ·  01 배리어프리 키오스크"
add(P1 + "/리모콘 ui/gesture_kiosk", "2601_final", "small", E, "gesture_kiosk 최종본", "헤드트래커와 손 제스처를 모두 넣은 마지막 판입니다", motif="face", name="리모콘 ui (최종본)")
add(P1 + "/리모콘 ui/gesture_kiosk/데이터 수치/그림", "2601_fig", "small", E + "  ·  최종본", "측정 그림", "그림생성.py 가 원자료 CSV 로 그린 것입니다", motif="bars")
add(P1 + "/리모콘 ui/사이드 프로젝트/depth_realtime", "2601_depth", "small", E, "CPU 실시간 깊이 추정", "일반 카메라로 깊이를 어림하고, 깊이에 따라 조명을 바꿉니다", motif="camera_stand", name="실시간 깊이 추정")
add(P1 + "/gesture_model", "2601_model", "small", E, "제스처 인식 모델 사용 설명서", "손등과 팔꿈치를 보고 동작 하나를 판정하는 단순화 판입니다 (2026-07)", motif="hand_arm", name="gesture_model")
add(P1 + "/GMtech_project", "2601_gm", "small", E, "손 제스처 인식 본체", "2026-07-23 ~ 08-04, 손 모양과 쓸기 방향으로 명령을 만듭니다", motif="hand_arm", name="GMtech_project")
add(P1 + "/GMtech_project/gesture_kiosk", "2601_gm_k", "small", E + "  ·  GMtech_project", "gesture_kiosk, 손 제스처 본체", "웹캠 한 대로 손짓을 읽어 키오스크에 보냅니다", motif="hand_arm", name="gesture_kiosk")
add(P1 + "/GMtech_project2/GMtech_project", "2601_gm2", "small", E, "손끝 방향판 (D-pad)", "2026-08 초, 손끝이 가리키는 네 방향을 읽습니다", motif="hand_arm", name="GMtech_project2")
add(P1 + "/GMtech_project2/GMtech_project/gesture_kiosk", "2601_gm2_k", "small", E + "  ·  GMtech_project2", "gesture_kiosk, 손끝 방향판", "본체에서 갈라져 나온 방향 판정 판입니다", motif="hand_arm", name="gesture_kiosk")
add(P1 + "/주 목표/OpenVINO.ver", "2601_ov", "small", E, "OpenVINO 버전", "2026-07-06 ~ 07-24, 인텔 CPU와 내장 그래픽만으로 돌립니다", motif="gauge", name="OpenVINO.ver")
add(P1 + "/주 목표/OpenVINO.ver/gesture_kiosk", "2601_ov_k", "small", E + "  ·  OpenVINO.ver", "gesture_kiosk, OpenVINO 판", "그래픽카드가 있는지 스스로 찾아 맞춥니다", motif="gauge", name="gesture_kiosk")
add(P1 + "/프로토타입_1/GMtech_project_CPU", "2601_cpu", "small", E + "  ·  프로토타입", "프로토타입, CPU 판", "2026-07-13, 실제 키오스크처럼 그래픽카드 없이 돌립니다", motif="gauge", name="프로토타입 CPU 판")
add(P1 + "/프로토타입_1/GMtech_project_CPU/gesture_kiosk", "2601_cpu_k", "small", E + "  ·  프로토타입", "gesture_kiosk, CPU 판", "손 제스처와 주민등록증을 CPU로 읽습니다", motif="hand_arm", name="gesture_kiosk")
add(P1 + "/프로토타입_1/GMtech_project_GPU", "2601_gpu", "small", E + "  ·  프로토타입", "프로토타입, GPU 판", "2026-07-13, CPU 판과 성능을 견주려고 만들었습니다", motif="gauge", name="프로토타입 GPU 판")
add(P1 + "/프로토타입_1/GMtech_project_GPU/gesture_kiosk", "2601_gpu_k", "small", E + "  ·  프로토타입", "gesture_kiosk, GPU 판", "NVIDIA 그래픽카드가 있을 때를 가정한 판입니다", motif="hand_arm", name="gesture_kiosk")
add(P1 + "/헤드트래커_프로토타입_win.ver", "2601_win", "small", E + "  ·  헤드트래커", "헤드트래커 프로토타입, 윈도우판", "2026-07 중순, 고개와 입으로 조작하는 방식을 처음 만든 곳입니다", motif="face", name="헤드트래커 윈도우판")
add(P1 + "/헤드트래커_프로토타입_win.ver/gesture_kiosk", "2601_win_k", "small", E + "  ·  헤드트래커", "gesture_kiosk, 헤드트래커 윈도우판", "얼굴의 점을 읽어 커서를 움직입니다", motif="face", name="gesture_kiosk")
add(P1 + "/헤드트래커_프로토타입_rpi.ver/gesture_kiosk", "2601_rpi_k", "small", E + "  ·  헤드트래커", "gesture_kiosk, 라즈베리파이 5판", "윈도우판을 2026-07-22에 옮긴 것입니다", motif="face", name="헤드트래커 라즈베리파이판")

# 02 TurtleBot3 아래
E, B = "2026  ·  02 TurtleBot3", P2 + "/로봇 프로젝트 본체"
add(B, "2602_body", "small", E, "로봇 프로젝트 본체", "SW 파일럿 로보틱스 1팀의 코드와 문서입니다", motif="rover", name="로봇 프로젝트 본체")
add(B + "/sw/robot", "2602_robot", "small", E + "  ·  본체", "손짓으로 TurtleBot3 조종", "젯슨 오린 나노에서 Flask와 ROS 2로 돌립니다", motif="rover", name="손짓 조종")
add(B + "/sw/robot/firmware/esp32_mpu6050_glove", "2602_glove", "small", E + "  ·  본체", "자이로 장갑 송신기", "ESP32와 MPU6050으로 손의 기울기를 보냅니다", motif="hand_arm", name="자이로 장갑")
add(B + "/sw/robot/so101_mediapipe_arm", "2602_so101", "small", E + "  ·  본체", "SO-101 팔 관절 조종", "웹캠에 비친 한쪽 팔로 SO-101 로봇팔을 움직입니다", motif="arm", name="SO-101 팔 조종")
add(B + "/sw/robot/runtime_sources", "2602_src", "small", E + "  ·  본체", "실행 소스 묶음", "전체 실행에 필요한 소스와 설정을 모았습니다", motif="folder", name="실행 소스 묶음")
add(B + "/sw/robot/runtime_sources/ros2_ws/src/dyeun_robotics", "2602_pbl", "small", E + "  ·  실행 소스", "SW 파일럿 로보틱스 PBL", "선을 따라 움직이는 운반 로봇을 만든 학습 기록입니다", motif="rover", name="로보틱스 PBL")
add(B + "/sw/robot/runtime_sources/ros2_ws/src/dyeun_robotics/sound_anomaly", "2602_sound", "small", E + "  ·  실행 소스", "기어박스 소리 이상 감지", "마이크 소리를 3초마다 듣고 정상인지 판정합니다", motif="pulse", name="소리 이상 감지")
add(B + "/led_test_ws/src/led_status_node", "2602_led", "small", E + "  ·  본체", "Jetson LED 시험", "ROS 2로 초록과 빨간 LED를 켜고 끕니다", motif="terminal", name="LED 시험")
add(B + "/TurtleBot3_오류_분석_및_해결_2026-08-17", "2602_err", "small", E + "  ·  본체", "Jetson으로 옮길 때의 오류 분석", "원인을 찾아 정상으로 돌려놓은 기록입니다 (2026-08-17)", motif="papers", name="오류 분석")

# 05 웹캠 로봇팔 아래
E = "2026  ·  05 웹캠 로봇팔"
add(P5 + "/MediaPipe-SO-ARM101", "2605_v1", "small", E, "1일차 판, 2D 좌표로 따라 하기", "2026-08-21, 웹캠의 x, y 좌표만 씁니다", motif="arm", name="1일차 판")
add(P5 + "/lerobot 연동판", "2605_v2", "small", E, "lerobot 연동판, 3D 좌표로 따라 하기", "몸통 기준 3D 좌표로 바꿔 떨림을 줄였습니다", motif="arm", name="lerobot 연동판")
add(P5 + "/lerobot 연동판/작업 일지", "2605_log", "small", E + "  ·  lerobot 연동판", "작업 일지", "무엇을 왜 바꿨는지 날짜별로 적었습니다", motif="calendar", name="작업 일지")

# 07 웹캠 PiPER 아래
E = "2026  ·  07 웹캠 PiPER"
add(P7 + "/webcam_piper", "2607_webcam", "small", E, "webcam_piper 프로그램", "웹캠으로 손을 재서 PiPER 한 대를 움직이고 시범을 기록합니다", motif="hand_arm", name="webcam_piper")
add(P7 + "/webcam_piper/stand", "2607_stand", "small", E, "C920 스탠드", "나사 없이 끼워 맞추는 높이 60 cm 카메라 기둥", motif="camera_stand")
add(P7 + "/webcam_piper/stand_high", "2607_high", "small", E, "APC930 높은 기둥", "금속 나사 없이 끼워 맞추는 높이 80 cm 카메라 기둥", motif="camera_stand")
add(P7 + "/point_policy", "2607_point", "small", E, "사람 손 영상으로 로봇 가르치기", "논문 Point Policy 방식을 시뮬 PiPER로 확인했습니다", motif="points", name="point_policy")
add(P7 + "/연구 일지", "2607_log", "small", E, "연구 일지", "처음 만든 날과 실물 시험을 마무리한 날의 기록입니다", motif="calendar", name="연구 일지")

# 수업 과제와 정리 노트
for y, h, n, hs, ns in [
        (Y24, "03", "04", "순서도, 관계를 표로 바꾸기, 기획서 두 편입니다", "네 과목을 1주차부터 차례로, 모두 22편입니다"),
        (Y25, "04", "05", "ERD, 개발 계획서, 저장 프로시저, 사진 분류입니다", "일곱 과목을 1주차부터 차례로, 모두 93편입니다"),
        (Y26, "09", "10", "C 프로그래밍과 운영체제 과제입니다", "세 과목을 1주차부터 차례로, 모두 38편입니다")]:
    a = "포트폴리오  ·  " + y[:4]
    add(y + h + ". 수업 과제", y[2:4] + h, "small", a, "수업 과제", hs, motif="papers", name=h + " 수업 과제")
    add(y + n + ". 수업 정리 노트", y[2:4] + n, "small", a, "수업 정리 노트", ns, motif="book", name=n + " 수업 정리 노트")
for d, s, t, sub, m in [
        (Y24 + "03. 수업 과제/01. 소프트웨어 사고 - 순서도", "2403_1", "순서도로 만든 프로그램", "입력에서 버블 정렬까지, 순서도 64개로 논리를 익혔습니다", "board"),
        (Y24 + "03. 수업 과제/02. 데이터베이스 - ERD", "2403_2", "관계를 표로 바꾸기", "말로 적힌 상황을 개체, 관계, 표로 옮겼습니다", "server"),
        (Y25 + "04. 수업 과제/01. 데이터베이스 - 항공권 예약 ERD", "2504_1", "항공권 예약 ERD", "회원이 비행기 좌석을 예약하는 상황을 그렸습니다", "server"),
        (Y25 + "04. 수업 과제/03. 데이터베이스 프로그래밍", "2504_3", "데이터베이스 프로그래밍", "저장 프로시저로 규칙을 지키고 파이썬에서 불러 씁니다", "terminal"),
        (Y25 + "04. 수업 과제/04. 실감응용인공지능 - CIFAR-10", "2504_4", "CIFAR-10 사진 분류", "작은 사진 10종을 나누어 시험 정확도 92.19%를 얻었습니다", "bars"),
        (Y26 + "09. 수업 과제/01. C 프로그래밍", "2609_1", "C 프로그래밍", "함수, 배열, 구조체, 파일 프로그램 아홉 개입니다", "terminal"),
        (Y26 + "09. 수업 과제/02. 운영체제 - RW Lock", "2609_2", "Mutex와 RW Lock 비교", "읽기가 많을 때 잠금 방식에 따라 얼마나 빨라지는지 쟀습니다", "gauge"),
        (Y26 + "09. 수업 과제/03. 운영체제 - 멀티스레드", "2609_3", "멀티스레드로 1억 칸 더하기", "스레드의 효과와 캐시의 효과를 나누어 쟀습니다", "gauge")]:
    add(d, s, "small", d[:4] + "  ·  수업 과제", t, sub, motif=m)
for y, n, cs in [
        (Y24, "04", [("임베디드 리눅스", "명령어, LED, 스위치, 센서", "board"), ("오토모티브", "자율주행차의 눈, 머리, 손발", "rover"),
                     ("SW와 논리적 사고", "순서도로 배운 조건, 반복, 배열, 정렬", "board"), ("데이터베이스", "개체와 관계로 그리기", "server")]),
        (Y25, "05", [("논리회로", "0과 1로 만드는 회로", "board"), ("데이터베이스", "설계, SQL, 정규화, 회복", "server"), ("소프트웨어공학", "계획에서 유지보수까지", "papers"),
                     ("컴퓨터 네트워크", "응용 계층, 전송 계층, 보안", "server"), ("데이터통신", "네트워크 계층, 링크 계층, 무선", "server"), ("실감응용인공지능", "텐서에서 합성곱 신경망까지", "bars"),
                     ("태권도와 K-문화콘텐츠", "태권도가 콘텐츠가 되는 과정", "papers")]),
        (Y26, "10", [("운영체제", "프로세스, 스레드, CPU 스케줄링", "gauge"), ("웹 프로그래밍", "HTML과 CSS를 주차별로", "browser"), ("영상처리", "k-최근접 이웃에서 합성곱 신경망까지", "bars")])]:
    for i, (c, sub, m) in enumerate(cs, 1):
        add(f"{y}{n}. 수업 정리 노트/{c}", f"{y[2:4]}{n}_{i}", "small", y[:4] + "  ·  수업 정리 노트", c, sub, motif=m)

add(P11, "2611", "hero", "2026  ·  11  ·  학부연구생", "말로 시키는\n로봇팔 AI", "일하는 도중에 새 명령을 받아도\n처음으로 돌아가지 않고 둘 다 끝냅니다", name="11 말로 시키는 로봇팔 AI",
    chips=["2026.09 ~", "SmolVLA", "PyTorch", "MuJoCo"], pics=[vla, vla_after], layout="two", stats="stats_11",
    buttons=[("결과 보기", "chart", "#결과", 1), ("찾아서 고친 문제", "code", "#재-보고-찾아서-고친-문제"), ("연구 기록 LAB-1309", "book", LAB)])

STATS = {
    "stats_11": [("50 / 50", "일 두 개를 모두 끝낸 장면", "시뮬 기본 설정, 처음 보는 장면"), ("39 / 50", "지시문만 바꾸고 다시 시도", "같은 장면에서 비교한 방법"),
                 ("4 / 50", "물체를 떨어뜨린 장면", "비교 방법은 27 / 50"), ("35초", "한 장면에 걸린 평균 시간", "비교 방법은 71초")],
    "stats_home": [("50 / 50", "도중에 온 새 명령까지 끝냄", "시뮬 기본 설정, 일 2개, 새 장면"), ("10.4 ms", "키오스크 화면 1프레임", "19.8 ms에서 47% 줄임"),
                   ("0.7 cm", "실물 로봇팔이 목표를 따라간 오차", "중간값, 80초 시험"), ("99.0%", "로봇팔 통 적재 3단계", "시뮬레이션 기본 장면, 논문")],
    "stats_01": [("1.1 GB", "배포 용량", "8 GB에서 86% 줄임"), ("10.4 ms", "화면 1프레임", "19.8 ms에서 47% 줄임"),
                 ("0.78 px", "끌기 중 커서 떨림", "2.05 px에서 62% 줄임"), ("4초 안", "카메라 고장 뒤 자동 복구", "전에는 조용히 멈춤")],
    "stats_08": [("96 · 94%", "왼손 · 오른손이 잡힌 비율", "두 손 녹화 366장면, 손 9점"), ("4 / 4", "막대를 두 팔로 같이 들기", "시뮬, 각본으로 만든 손"),
                 ("13.9° → 8.3°", "손 방향이 장면마다 바뀐 크기", "손 점 21개 → 9개"), ("0.32° 안", "처음 자세로 돌아간 관절 차", "실물 한 대, 1.5초")],
}
