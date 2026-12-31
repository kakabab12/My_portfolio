<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2602_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2602_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2602_dark.webp">
  <img src="../../assets/readme/2602_light.webp" width="100%" alt="TurtleBot3 자율주행 로봇. 네 가지 방법으로 조종하고, 지도를 만들어 스스로 순찰합니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2026년</a> / <b>02 TurtleBot3</b><br>
이전: <a href="../01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/README.md">01 배리어프리 키오스크</a> &nbsp;·&nbsp; 다음: <a href="../03.%20캡스톤%20-%20스마트팩토리%20비전검사/README.md">03 스마트팩토리 비전 검사</a></sub></p>

<!-- readme-header:end -->

<div align="center">

[![ROS2](https://img.shields.io/badge/ROS_2_Humble-22314E?style=flat-square&logo=ros&logoColor=white)](../../기술_용어집.md#ros2)
[![Jetson](https://img.shields.io/badge/Jetson_Orin_Nano-76B900?style=flat-square&logo=nvidia&logoColor=white)](../../기술_용어집.md#jetson)
[![Ubuntu](https://img.shields.io/badge/Ubuntu_22.04-E95420?style=flat-square&logo=ubuntu&logoColor=white)](../../기술_용어집.md#ubuntu)
[![ESP32](https://img.shields.io/badge/ESP32-000000?style=flat-square&logo=espressif&logoColor=white)](../../기술_용어집.md#esp32)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0097A7?style=flat-square&logo=google&logoColor=white)](../../기술_용어집.md#mediapipe)

**2026 SW 파일럿 로보틱스 1팀** · 팀 프로젝트

</div>

TurtleBot3를 **네 가지 방식으로 조종**할 수 있게 만들고, 지도를 만들어 **스스로
순찰**하게 했습니다. 기어박스 소리를 듣고 이상하면 LED로 알립니다.

```mermaid
flowchart TD
    subgraph IN["조종 입력 (4종)"]
        G1["손 제스처<br/>웹캠 + MediaPipe"]
        G2["자이로 장갑<br/>ESP32 + MPU6050"]
        G3["조이스틱"]
        G4["Nav2 자율주행"]
    end
    IN --> MUX["cmd_vel_mux<br/>다중화 노드"]
    MUX --> BOT["TurtleBot3<br/>/cmd_vel"]
    MIC["USB 마이크"] --> SVM["소리 이상감지<br/>SVM 모델"]
    SVM --> LED["OpenCR LED"]
    BOT --> SAFE["안전 로직<br/>장애물 → 정지 → 후진 → 재개"]
```

<p align="center"><img src="assets/patrol_map.png" width="440" alt="SLAM 지도와 순찰 경로"><br>
<sub>SLAM으로 만든 연습장 지도(<a href="로봇%20프로젝트%20본체/sw/robot/maps/"><code>maps/시연용.pgm</code></a>, 약 2.2 m × 2.3 m) 위에
순찰 코드(<a href="로봇%20프로젝트%20본체/sw/robot/ros2_bridge/waypoint_patrol_demo.py"><code>waypoint_patrol_demo.py</code></a>)의
A→B→C→D 좌표를 그렸습니다. 가운데 마름모가 장애물이고, 로봇은 그 둘레를 돕니다</sub></p>

## 구현 기능

| 기능 | 구현 내용 |
|---|---|
| **손 제스처 조종** | 웹캠 → MediaPipe 손 인식 → 손가락 개수 명령(기본: 1개=전진 1m … 4개=좌회전 90°) 또는 D-pad 방향 → `/cmd_vel` 발행 |
| **자이로 장갑 조종** | ESP32 + MPU6050 장갑 펌웨어를 직접 작성하고, Wi-Fi로 기울기를 전송합니다 |
| **조이스틱 조종** | 조이스틱 입력을 `/cmd_vel`로 넘깁니다 |
| **다중 입력 조정** | 제스처·장갑·조이스틱·Nav2 중 하나만 로봇에 전달하는 mux 노드를 설계했습니다 |
| **지도 위 순찰** | SLAM으로 만든 연습장 지도 위에서 A→B→C→D→A를 한 바퀴 돕니다. 시연용 미션은 A→B와 D→A를 Nav2 자율주행으로, B→C는 손짓으로, C→D는 조이스틱으로 가며 조종 방법을 바꿔 갑니다. 네 구간을 모두 Nav2로 가는 순찰 코드도 따로 있습니다 |
| **안전 로직** | 자율주행 중 장애물을 감지하면 정지 → 후진 → 재개하는 상태 머신 |
| **소리 이상감지** | USB 마이크로 기어박스 소리를 듣고 SVM 모델로 이상을 판정해 LED로 알립니다 |
| **로봇팔 연동** | SO-101 6축 로봇팔을 사람 팔 동작으로 원격조종합니다 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| [**`로봇 프로젝트 본체/`**](로봇%20프로젝트%20본체/) | **실제 로봇 프로젝트.** 제스처 파이프라인, ROS 2 노드, 펌웨어, 지도, 실행 스크립트, 단위 테스트, 작업 기록이 들어 있습니다. **상세 설명은 그 안의 README 참고** |
| `chapter 2/` | ROS 2 교육 실습 **13편** — 리눅스 기본부터 노드·토픽·퍼블리셔·서브스크라이버·launch까지 |
| `과정 1/` | 로봇 설계 과제 **9편** — 모터·휠·센서·엔코더·차동구동·제어·마이크로컨트롤러 |

## 엔지니어링 포인트

<details>
<summary><b>하드웨어 없이도 검증되는 구조 — 펼쳐보기</b></summary>

<br>

로봇이 없어도 로직을 확인할 수 있게 **GPIO·하드웨어 접근부와 판단 로직을 떼어
놨습니다.** 로봇을 팀이 돌아가며 쓰다 보니 손에 없는 시간이 더 길었습니다.

단위 테스트로 검증하는 항목:
- 손 모양 판별 (21개 랜드마크 기하 규칙)
- D-pad 방향 매핑
- cmd_vel mux 우선순위 로직
- 웨이포인트 도착 판정
- LED 상태 머신 전이

</details>

<details>
<summary><b>Jetson 이전 트러블슈팅 6건 — 펼쳐보기</b></summary>

<br>

제어 컴퓨터를 Jetson Orin Nano로 옮기다가 **여섯 가지가 한꺼번에** 터졌습니다.
하나씩 **원인 → 조사 과정 → 수정 방법** 순으로 적어 뒀습니다.

| # | 문제 |
|:-:|---|
| 1 | 조이스틱 패키지의 잘못된 rosdep 선언 |
| 2 | Conda / 시스템 Python 충돌 |
| 3 | 불완전한 빌드 잔재 |
| 4 | 모터 토크 비활성화 |
| 5 | 라이다 모델 설정 오류 |
| 6 | 라이다 포트 별칭 오류 |

결국 OpenCR, LDS-03 라이다, 조이스틱, SLAM/Nav2가 **전부 도는** 상태로 마무리했습니다.
그때 원본 로그와 고친 설정 파일도 같이 남겨 뒀습니다.

[트러블슈팅 문서 보기](로봇%20프로젝트%20본체/TurtleBot3_오류_분석_및_해결_2026-08-17/README.md)

</details>

---

> 주의: `turtlebot3`, `DynamixelSDK`, `ld08_driver`, `coin_d4_driver` 등은
> **ROBOTIS 공식 오픈소스**입니다. 이 팀이 직접 작성한 것은
> `turtlebot3_waypoint_patrol`(순찰·안전정지), 제스처 파이프라인, ESP32 펌웨어,
> 소리 이상감지 패키지, LED 상태 노드입니다.
