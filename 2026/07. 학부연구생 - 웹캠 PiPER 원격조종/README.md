<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2607_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2607_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2607_dark.webp">
  <img src="../../assets/readme/2607_light.webp" width="100%" alt="웹캠으로 실물 PiPER 원격조종. 사람 손을 재서 연구실 로봇팔이 따라 집게 합니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2026년</a> / <b>07 웹캠 PiPER</b><br>
이전: <a href="../06.%20웹서버%20DB%20연동%20기초/README.md">06 웹서버 + DB</a> &nbsp;·&nbsp; 다음: <a href="../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/README.md">08 PiPER 팔 2대</a></sub></p>

<p align="center">
<a href="https://www.youtube.com/shorts/RBSCCwu8Yuc"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2607_0_dark.svg"><img src="../../assets/readme/btn_2607_0_light.svg" height="38" alt="시연 영상"></picture></a>
<a href="../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/README.md"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2607_1_dark.svg"><img src="../../assets/readme/btn_2607_1_light.svg" height="38" alt="이어서 만든 팔 두 대 조종"></picture></a>
<a href="webcam_piper/README.md"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2607_2_dark.svg"><img src="../../assets/readme/btn_2607_2_light.svg" height="38" alt="코드"></picture></a>
<a href="https://github.com/kakabab12/LAB-1309"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2607_3_dark.svg"><img src="../../assets/readme/btn_2607_3_light.svg" height="38" alt="연구 기록"></picture></a>
</p>

<!-- readme-header:end -->

<div align="center">

[![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)](../../기술_용어집.md#python)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-0097A7?style=flat-square&logo=google&logoColor=white)](../../기술_용어집.md#mediapipe)
[![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white)](../../기술_용어집.md#opencv)

**카메라로 사람 손을 재서, 연구실의 실물 6축 로봇팔 PiPER가 손을 따라 물체를 집게 합니다** · `2026.11` · 학부연구생 (계명대 LAB-1309)

</div>

> [!NOTE]
> 12/1 부터는 두 손으로 팔 두 대를 움직이는 [08. PiPER 로봇팔 2대 조종](../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/)으로 이어서 만들고 있습니다. 12/18 에 돌아온 실물 팔도 08번 프로그램으로 움직였습니다. 이 폴더는 한 대로 조종하던 11월의 기록입니다.

로봇에게 일을 가르치려면 사람이 직접 보여 준 시범 데이터가 필요합니다. 보통은 VR 장비나 똑같은 로봇팔을
하나 더 두고 손으로 움직여서 모읍니다. 이 작업은 **웹캠과 A4 종이 한 장만으로** 그 시범을 모으려고 만들었습니다.
교수님이 제안하신 방향(사람 손 키포인트로 로봇을 가르치는 Point Policy, arXiv 2502.20391)을 따랐습니다.

<p align="center">
<a href="https://www.youtube.com/shorts/RBSCCwu8Yuc"><img src="assets/시연영상.jpg" width="300" alt="연구실에서 웹캠으로 실물 PiPER를 조종하는 시연 영상"></a>
<img src="assets/실물_조종화면.png" width="520" alt="연구실 카메라 두 대로 잰 손과 실물 팔 자세 화면"><br>
<sub>왼쪽: 연구실 시연 영상 (그림을 누르면 유튜브 영상이 열립니다). 오른쪽: 실제 조종 화면입니다. 왼쪽 위는 카메라 1, 아래는 카메라 2가 본 손이고,
맨 오른쪽은 실물 팔(REAL ARM)의 자세입니다. 11/20 주간보고에 쓴 화면입니다.</sub>
</p>

## 규칙은 하나입니다

**사람 쪽 종이의 + 에서 손이 움직인 만큼, 로봇 쪽 종이의 + 에서 집게 끝도 똑같이 움직입니다.**
두 책상에서 각자 + 를 기준으로 같은 자리에 물체를 두면, 사람이 쥐는 자리에 집게도 갑니다.

```mermaid
flowchart LR
    A["웹캠<br/>(노트북 1대 또는 연구실 2대)"] --> B["MediaPipe<br/>손 21점"]
    B --> C["손 위치·방향 풀기<br/>A4 보정 · 두 대면 삼각측량"]
    C --> D["떨림 거르기<br/>1€ 필터 + 멈춤 구역"]
    D -->|"UDP (노트북 → 연구실 PC)"| E["robot_server<br/>종이 + 기준 매핑"]
    E --> F["역기구학<br/>(NumPy)"]
    F --> G["실물 PiPER<br/>CAN (agx-bus)"]
    E --> H["시범 기록<br/>ep_XXX.npz"]
```

## 05번(웹캠 로봇팔)과 달라진 점

[05. 웹캠 로봇팔 원격조종](../05.%20웹캠%20로봇팔%20원격조종/)에서 시작했습니다. 그때는 사람 팔의 관절 각도를 로봇 관절에 그대로 옮겼습니다.
이번에는 물체를 집는 것이 목적이라 방식을 바꿨습니다.

| | 05번 (2026.08) | 07번 (2026.11) |
|---|---|---|
| 로봇 | SO-ARM101 (교육용) | **PiPER (연구실 실물 6축 팔)** |
| 옮기는 것 | 사람 팔 관절 각도 → 로봇 관절 | **손이 움직인 거리 → 집게 끝 위치** (사실상 집게만 물체에 닿으면 됨) |
| 쥐기 | 손끝 사이 거리 | 손 전체로 쥐기 (엄지 ↔ 네 손가락), TAB 으로 엄지·검지로 바꿈 |
| 카메라 | 노트북 1대 | 노트북 1대, 또는 연구실 2대로 삼각측량 |
| 컴퓨터 | 한 대 | 노트북은 손만 재고, 팔은 연구실 PC 가 움직임 |
| 기록 | 없음 | 시범마다 카메라·손·팔 상태 저장 |

## 날짜별로 한 일

| 날짜 | 한 일 |
|---|---|
| 11/15 | PiPER 판 첫 버전. 손 전체로 쥐기, A4 네 모서리와 "손 펴서 올려놓기"로 보정, 가상 팔로 시험 → [일지](연구%20일지/2026-11-15.md) |
| 11/16 | 코드 검토 (첫 장면이 엉뚱할 때 그 값에 묶이던 버그, 손 3D 가 거울상으로 나오는 문제 고침). 노트북에서 Claude 가 따라 할 실행 안내 작성. **실물 팔 첫 시험** |
| 11/17 | 손 모양 바꾸기(TAB), 노트북이 켤 때 새 코드를 스스로 받기, 웹캠 스탠드 3D 프린팅 파일, VR 컨트롤러 조종 시도 (11/18 보류) |
| 11/18 | 실물에서 손 높이가 책상 아래로 튀던 문제를 고침 (손 위치 푸는 방식을 OAT 로). 필터 늦음 70 → 15 ms. **카메라 두 대 삼각측량** |
| 11/19 | 손끝 높이 맞추기(Z), 종이 밖까지 움직이게 작업 범위 넓힘. 웹캠 두 대로 실물 조종 시험 (주간보고) |
| 11/20 | **처음 자세 버튼(B)** 실물 시험 통과, 떨림 거르기, 바탕화면 아이콘 하나로 켜기 → [일지](연구%20일지/2026-11-20.md) |
| 11/23 | 집게가 손바닥 방향을 따라 돌기, B 로 처음 자세에 갈 때 그리퍼 닫기, SPACE 때 팔이 튀지 않게. 실물 B 가 책상에 닿은 일을 보고 목표를 책상 위 3 cm 로 올림 |
| 11/25 | **카메라 높은 기둥 (책상 위 80 cm, ABKO APC930 두 대) 3D 프린팅 파일** → [아래](#카메라-기둥-3d-프린팅) |
| 11/26 | 석사형 VR 조종 방식에 맞춤: 200 Hz 로 팔에 보내기, MIT 모드, 3차 곡선 중간 점, 기록을 연구실 학습 형식(tinybc zarr)으로 바꾸는 변환기 (가상 팔로만 시험) |
| 11/27 | **논문 방식으로 새로 만듦**: 사람이 진짜 물체를 옮기는 영상만으로 로봇 정책을 학습 (Point Policy), placo 역기구학 → [아래](#논문-방식으로-다시-만들기-point-policy-1127) |
| 11/30 | 실물 팔을 다른 연구에 쓰게 되어 **시뮬 팔로 조종하는 프로그램 하나** (물리·집게·손목 카메라), 사람 손 없이 시험하는 가짜 손, 바탕화면 아이콘 → [아래](#실물-팔-없이-시뮬-팔로-확인-1130) |
| 12/11 | Point Policy 를 논문 공식 코드처럼: **손 점 21개 → 9개** (손목·엄지·검지), 집게와 같이 움직이는 로봇 점, 점을 선으로 이은 그림 → [아래](#손-점-9개로-줄이기-1211) |

## 잰 결과

**실물 팔**

| 날짜 | 확인한 것 | 결과 |
|---|---|---|
| 11/16 | 노트북 카메라 손으로 실물 팔 따라가기 80초 (천천히) | 집게 끝이 목표와 0.7 cm, 그리퍼가 28~69 mm 움직임 |
| 11/20 | 처음 자세 B (가짜 손으로 앞 25 cm·책상 위 10 cm 로 옮긴 뒤) | 25.2 cm·10.5 cm 에 도착, B 로 1.75초 만에 돌아와 저장한 자세와 관절 차 0.2° 안 |

**가상 시험** (그린 손과 가상 팔, `test_geometry.py` 24개 모두 통과)

| 확인한 것 | 결과 |
|---|---|
| 역기구학 (종이 전체, 높이 1~15 cm, 집게 돌림 ±60°) | 588곳 모두 5 mm 안 |
| 손 크기 맞추기 (MediaPipe 가 손 크기를 10% 틀리게 알 때) | 0.913 으로 맞춤 (참값 0.909) |
| 손 3D 가 거울상인지 알아채기 (20장 다수결) | 120번 중 119번 맞음 |
| 떨림 거르기 (11/19 → 11/20) | 멈춰 있을 때 흔들림 3.4 → 1.3 mm, 크게 튀는 폭 19.5 → 4.7 mm, 대신 25 ms 늦어짐 |

<p align="center"><img src="webcam_piper/img/원격조종_손전체.gif" width="85%" alt="손 전체로 컵을 쥐어 드는 동안 노트북 화면과 가상 팔"><br>
<sub><b>가상 시험 화면입니다. 실제 촬영이 아닙니다.</b> 왼쪽은 그린 손과 컵으로 돌린 노트북 화면, 오른쪽은 연구실 PC 쪽 가상 PiPER 입니다.
손이 컵을 쥐고 드는 동안 집게 끝이 로봇 종이의 같은 자리에서 같은 줄로 쥡니다.</sub></p>

## 카메라 기둥 (3D 프린팅)

연구실 웹캠 두 대(ABKO APC930)를 책상 위 80 cm 에 두고 55° 아래로 종이를 보게 하는 기둥입니다. 금속 나사 없이 핀으로 끼우고,
카메라는 뒷다리의 삼각대 구멍을 출력한 1/4인치 나사 기둥에 돌려 끼웁니다. 두 대라 같은 것을 두 벌 출력합니다.

<p align="center"><img src="webcam_piper/stand_high/render.png" width="90%" alt="APC930 카메라 높은 기둥 렌더링과 부품"><br>
<sub>왼쪽: 세운 모습 (높이 80 cm, 55° 아래, 기둥에서 종이 + 까지 57.6 cm). 오른쪽: 카메라 하나 몫의 부품 (받침, 막대 4개, 이음촉, 삼각대 머리, 나사 기둥, 핀 8개).</sub></p>

| 파일 | 개수 | 하는 일 |
|---|---|---|
| `1_base_x1.stl` | 1 | 받침대 180 × 180 mm, 귀퉁이 홈에 무게를 넣음 |
| `2_pole_segment_x4.stl` | 4 | 기둥 막대 202 mm |
| `3_coupler_x1.stl` | 1 | 기둥과 머리를 잇는 촉 |
| `4b_head_tripod_55deg_x1.stl` + `4c_tripod_stud_x1.stl` | 1 + 1 | 삼각대 머리(55°)와 출력 나사 기둥 (기본) |
| `4a_head_clip_55deg_x1.stl` | 필요하면 | 집게로 거는 머리 |
| `5_pins_x8.stl` | 1 판 | 이음 핀 |

STL 은 [webcam_piper/stand_high/stl](webcam_piper/stand_high/stl/) 에 출력할 자세로 눕혀 두었습니다. 부품 11가지가 모두 닫힌 모양이고 끼운 상태에서 서로 겹치지 않는 것을 계산으로 확인했습니다.
12/10 부터 출력해 (받침, 기둥, 45° 집게 머리), 12/16 첫 기둥에 웹캠을 달았습니다 ([사진과 결과는 08](../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/#80-cm-스탠드와-화질-20481536-1216)). 두 번째는 그날 출력하고 있었습니다. 자세한 조립과 출력 설정은 [설명서](webcam_piper/stand_high/README.md)에 있습니다. 예전 C920 용 스탠드는 [stand](webcam_piper/stand/README.md) 입니다.

## 논문 방식으로 다시 만들기 (Point Policy, 11/27)

위의 원격조종은 사람이 움직이는 동안 로봇이 따라가며 시범을 모읍니다. 교수님이 알려 주신 논문 Point Policy (뉴욕대, [arXiv 2502.20391](https://arxiv.org/abs/2502.20391))는
**로봇 없이 사람이 진짜 물체를 옮기는 영상만으로** 로봇을 가르칩니다. 그 방식을 PiPER 에 맞춰 따로 만들었습니다 ([point_policy](point_policy/README.md)). 원격조종 코드는 그대로 둡니다.
두 팔 조종(08)이 이 논문과 무엇이 같고 다른지는 [08 의 비교](../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/#논문-point-policy-와-다른-점)에 모았습니다.

<p align="center"><img src="point_policy/img/pp_sim_4k.gif" width="90%" alt="가짜 손 시범으로 배운 정책이 시뮬 PiPER 로 정육면체를 판 위에 놓는 장면"><br>
<sub>각본으로 만든 가짜 손 시범 40개로 배운 정책이, 학습 때 없던 자리의 정육면체를 집어 판 위에 놓습니다 (시뮬레이터, 4K). 진짜 손 시범은 아직 모으지 않았습니다.</sub></p>

```mermaid
flowchart LR
    A["카메라 두 대<br/>사람이 물체를 옮김"] --> B["손 점 (MediaPipe, 12/11 부터 9점)<br/>물체 점 (CoTracker3)"]
    B --> C["삼각측량 → 3D"]
    C --> D["손 → 로봇 점<br/>엄지·검지 가운데 = 집게 끝"]
    D --> E["트랜스포머 정책<br/>앞으로 3초의 점"]
    E --> F["시뮬 PiPER<br/>placo 역기구학"]
```

| 확인한 것 (시뮬, 가짜 손 시범) | 결과 |
|---|---|
| 사람 시범에서 만든 로봇 궤적을 시뮬에서 그대로 재생 | 40개 중 40개 성공 |
| 학습한 정책을 처음 보는 자리 50곳에서 | **47곳 성공 (94%)** |
| placo 역기구학으로 실행 / placo 로 만든 자료로 학습 | 47곳 (94%) / 47곳 (94%) |
| 물체 점까지 영상에서 따라간 것(CoTracker3)으로 학습 | 46곳 (92%), 12/11 에 비교 기준이 16·38 px 어긋나 있던 것을 찾아 다시 재야 함 |
| placo 와 기존 역기구학 비교 (목표 240곳) | 1 cm 넘게 틀린 곳 2 → 0, 한 번 푸는 시간 21 → 1.1 ms |

**아직 하지 않은 것**
- 진짜 손과 카메라로 잰 위치 오차, 손을 움직인 뒤 팔이 따라오기까지의 지연은 측정해 보지 않았습니다. 그린 손 시험의 0.2~0.3 cm 는 MediaPipe 손 모양이 정확할 때 이야기이고, 실제로는 1~4 cm 까지 커질 수 있습니다.
- 실물로 시범을 여러 개 모으는 일, 모은 기록을 연구실 학습 형식(zarr)으로 바꾸는 변환기는 다음 단계입니다.

### 손 점 9개로 줄이기 (12/11)

논문 공식 코드([siddhanthaldar/Point-Policy](https://github.com/siddhanthaldar/Point-Policy))를 읽어 보니 손 점은 MediaPipe 21점 중 손목 1, 엄지 4, 검지 4 만 쓰고, 집게가 닫히면 로봇 점의 손가락 끝 두 점도 안쪽으로 옮겼습니다. 두 가지를 그대로 맞추고, 점을 선으로 이어 그리는 프로그램(`draw_points.py`)을 만들었습니다.

<p align="center"><img src="point_policy/img/점_잇기.png" width="95%" alt="손 점 9개를 선으로 이은 그림, 그 손 자세에서 나온 로봇 점 5개, 같은 자세의 시뮬 PiPER"><br>
<sub>위: 손가락 벌림, 아래: 쥐고 들어 올림. ① 손 점 9개 ② 그 손 자세에서 나온 로봇 점 5개 ③ 같은 자세의 시뮬 PiPER. 손은 시뮬 안에 그린 가짜 손입니다.</sub></p>

| 비교 (가짜 시범 40개로 학습, 처음 보는 자리 50장면 × 학습 두 번) | 결과 |
|---|---|
| 손 방향 오차: 11/27 손바닥 다섯 점 / 손 9점 | 6.7° / **3.1°** |
| 성공: 11/27 방식 / 손 9점 / **손 9점 + 집게와 같이 움직이는 로봇 점 (지금 기본)** | 91 / 91 / **93** (100번 중) |
| 성공: 논문 그림처럼 집게 모양 8점 | 81 (100번 중), 그림만 닮고 성공은 낮아서 기본으로 쓰지 않음 |

손 점을 줄여도 성공은 줄지 않았습니다. 91 과 93 의 차이는 100번 시험의 운 안쪽입니다. 진짜 손 시범으로는 아직 측정해 보지 않았습니다.
움직이는 그림은 [손과 로봇 점](point_policy/img/손_로봇_점.gif), 정책이 낸 앞으로 3초 궤적을 점선으로 그린 [4K 평가 장면](point_policy/img/pp_points_4k.gif) 입니다.
같은 손 9점 방식을 [08. 로봇팔 2대 조종](../08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/#손-점-9개로-1211)에도 넣었습니다.

## 실물 팔 없이 시뮬 팔로 확인 (11/30)

연구실 실물 PiPER 를 석사과정 선배가 다른 연구에 쓰게 되어, 그동안은 MuJoCo 시뮬 PiPER 로 연습하고 시범을 모읍니다.
**프로그램 하나**로 돕니다 (`teleop.py --robot sim`): 카메라 두 대로 사람 손을 재고, 같은 프로그램 안에서 시뮬 팔([sim_arm.py](webcam_piper/sim_arm.py))을 움직이고 기록합니다.
안전장치(손을 놓치면 멈춤, 책상 높이 제한, 처음 자세 B)와 기록 형식은 실물 팔 때와 같은 코드이고, 가상 팔과 달리 중력·부딪힘·집게가 있어 물체를 실제로 집어 옮길 수 있습니다.
연구실 PC 바탕화면 아이콘 하나로 켭니다.

<p align="center"><img src="webcam_piper/img/시뮬_조종_4k.gif" width="90%" alt="시뮬 PiPER 가 정육면체를 집어 판 위에 놓는 장면"><br>
<sub>사람 손 대신 시험용 가짜 손(<code>fake_hand.py</code>, 각본)을 넣어 시뮬 PiPER 를 움직인 기록입니다 (시뮬레이터, 4K). 오른쪽 아래는 그때 기록된 손목 카메라 그림입니다.</sub></p>

| 확인한 것 (모두 시뮬) | 결과 |
|---|---|
| 가짜 손(각본)으로 정육면체를 판 위에 | 모두 성공, 팔이 책상에 닿을 뻔해 멈춘 순간 0 |
| 11/16 에 녹화한 실제 손 80초를 다시 틀기 | 책상에 닿을 뻔한 순간 0, 팔 마디가 가장 낮을 때 책상 위 1.1 cm |
| 시뮬 팔이 목표를 따라가는 정도 (집게 끝) | 가운데값 1.1 mm |
| 실제 카메라 두 대로 켜 보기 | 시뮬 팔·카메라·보정·손 찾기까지 켜짐 |

실물의 마찰·그리퍼 힘·통신 지연은 시뮬로 알 수 없고, 사람이 웹캠으로 직접 시뮬 팔을 조종한 결과는 아직 측정해 보지 않았습니다.

## 안전하게 하려고 넣은 것

- 처음 몇 번은 집게가 손보다 10 cm 위에서, 천천히 따라가게 켭니다.
- 노트북 신호가 0.5초 끊기면 팔이 그 자리에 멈춥니다. 다시 움직이려면 사람이 SPACE 를 눌러야 합니다.
- 팔 둘레를 비우고 전원 스위치 옆에 사람이 선 다음에만 켭니다 (켤 때 안전 안내에 Enter).
- 처음 자세로 돌아가는 길에 팔 마디가 책상 아래로 내려가면 움직이지 않습니다.

## 폴더

```
07. 학부연구생 - 웹캠 PiPER 원격조종
├── README.md            ← 이 글
├── assets/              ← 시연 영상 첫 장면, 실제 조종 화면
├── 연구 일지/            ← 11/15, 11/20 연구 일지
├── webcam_piper/        ← 원격조종 코드와 설명서
│   ├── 사용설명서.md      ← 그림이 있는 자세한 설명서
│   ├── 노트북_실행.md     ← 노트북의 Claude 가 그대로 따라 하는 실행 안내
│   ├── teleop.py         ← 카메라로 손 재기 (노트북 또는 연구실 PC)
│   ├── robot_server.py   ← 손 → 집게 끝 매핑, 역기구학, 실물 팔, 기록 (연구실 PC)
│   ├── sim_arm.py        ← 실물 대신 끼우는 MuJoCo 시뮬 팔 (11/30)
│   ├── fake_hand.py      ← 사람 손 없이 시험하는 가짜 손 (11/30)
│   ├── piper_kin.py      ← PiPER 역기구학 (NumPy 만 씀)
│   ├── stand/            ← C920 웹캠 스탠드 3D 프린팅 파일
│   └── stand_high/       ← APC930 두 대용 80 cm 카메라 기둥 3D 프린팅 파일
└── point_policy/        ← 논문 방식: 사람 손 영상 → 로봇 정책 (11/27, 12/11 손 9점)
    ├── README.md         ← 설명서
    ├── points.py         ← 손 점 → 로봇 점 (12/11 손 9점, 집게와 같이 움직이는 점)
    ├── draw_points.py    ← 점을 선으로 이은 그림 (12/11)
    ├── record.py         ← 카메라 두 대 녹화
    ├── object_points.py  ← 물체 점 따라가기 (CoTracker3)
    ├── train.py          ← 트랜스포머 정책 학습
    ├── sim_eval.py       ← 시뮬 PiPER 평가
    └── placo_ik.py       ← placo 역기구학
```

코드는 연구실 공개 저장소 [LAB-1309 `11_실물_PiPER/webcam_piper`](https://github.com/kakabab12/LAB-1309/tree/main/11_실물_PiPER/webcam_piper)에서
11/30 에 가져온 것입니다 (point_policy 는 [`11_실물_PiPER/point_policy`](https://github.com/kakabab12/LAB-1309/tree/main/11_실물_PiPER/point_policy) 에서 12/11 에). 계속 고치는 중이라 최신 코드와 매일의 연구 일지는 그쪽에 있습니다.
