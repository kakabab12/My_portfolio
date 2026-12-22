<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2501_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2501_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2501_dark.webp">
  <img src="../../assets/readme/2501_light.webp" width="100%" alt="라즈베리파이 선별 시스템. 카메라로 크기와 불량을 가려 로봇팔이 상자를 나누어 놓습니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2025년</a> / <b>01 라즈베리파이 선별</b><br>
다음: <a href="../02.%20SW파일럿%20-%20웹%20로봇제어%20UI/README.md">02 웹 로봇제어 UI</a></sub></p>

<p align="center">
<a href="https://www.youtube.com/shorts/V4KHITXtLEk"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2501_0_dark.svg"><img src="../../assets/readme/btn_2501_0_light.svg" height="38" alt="시연 영상"></picture></a>
<a href="#시연-영상"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2501_1_dark.svg"><img src="../../assets/readme/btn_2501_1_light.svg" height="38" alt="영상 4편 모두 보기"></picture></a>
<a href="../../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/README.md"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2501_2_dark.svg"><img src="../../assets/readme/btn_2501_2_light.svg" height="38" alt="2단계 (2026)"></picture></a>
</p>

<!-- readme-header:end -->

<div align="center">

[![RaspberryPi](https://img.shields.io/badge/Raspberry_Pi-A22846?style=flat-square&logo=raspberrypi&logoColor=white)](../../기술_용어집.md#raspberrypi)
[![YOLO](https://img.shields.io/badge/YOLOv8--seg-00FFFF?style=flat-square&logo=yolo&logoColor=black)](../../기술_용어집.md#yolo)
[![ONNX](https://img.shields.io/badge/ONNX_Runtime-005CED?style=flat-square&logo=onnx&logoColor=white)](../../기술_용어집.md#onnx)
[![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)](../../기술_용어집.md#flask)
[![Arduino](https://img.shields.io/badge/Arduino-00979D?style=flat-square&logo=arduino&logoColor=white)](../../기술_용어집.md#arduino)

**캡스톤 디자인 1단계** · 2025년 2학기

</div>

카메라로 물체를 인식해 **크기(대/중/소)와 불량 여부를 판정**하고, 결과를 아두이노로
보내 **로봇팔이 상자를 크기별 자리에 놓고 불량은 따로 빼게** 합니다. 어려웠던 것은 인식 자체가 아니라
**그래픽카드 없는 라즈베리파이에서 YOLOv8-seg를 CPU로 돌리는 일**이었습니다.

> **캡스톤 디자인 프로젝트의 1단계**입니다. 여기서 라즈베리파이의 성능 한계를
> 확인한 것이 다음 학기 [2단계(젯슨나노 + TensorRT)](../../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/)로
> 이어졌습니다. 두 폴더를 함께 보면 **같은 문제를 하드웨어를 바꿔가며 푼 1년치 흐름**이 보입니다.

## 시연 영상

<table>
<tr>
<td align="center" valign="top" width="25%">
<a href="https://www.youtube.com/shorts/6utAXOfypw8"><img src="assets/video_link.jpg" width="100%" alt="아두이노 연결 영상의 한 장면"></a><br>
<b><a href="https://www.youtube.com/shorts/6utAXOfypw8">아두이노 연결</a></b><br>
<sub>30초 · 2025.12.01<br>휴대전화로 관제 화면의 버튼을 누르면, 라즈베리파이가 아두이노를 거쳐 로봇팔을 움직입니다</sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://www.youtube.com/shorts/ooY6NyVq6wE"><img src="assets/video_demo1.jpg" width="100%" alt="1차 시연 영상의 한 장면"></a><br>
<b><a href="https://www.youtube.com/shorts/ooY6NyVq6wE">1차 시연</a></b><br>
<sub>37초 · 2025.12.16<br>작은 것, 큰 것, 중간 것을 크기별 자리에 놓고, 구멍 난 큰 상자는 따로 뺍니다</sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://www.youtube.com/shorts/V4KHITXtLEk"><img src="assets/video_demo2.jpg" width="100%" alt="2차 시연 영상의 한 장면"></a><br>
<b><a href="https://www.youtube.com/shorts/V4KHITXtLEk">2차 시연</a></b><br>
<sub>2분 7초 · 2025.12.16<br>불량 셋을 빼고 정상 셋을 제자리에 놓습니다. 여섯 가지 판정이 모두 나옵니다</sub>
</td>
<td align="center" valign="top" width="25%">
<a href="https://www.youtube.com/shorts/Li3NzkSBkE8"><img src="assets/video_bluetooth.jpg" width="100%" alt="블루투스 조종 영상의 한 장면"></a><br>
<b><a href="https://www.youtube.com/shorts/Li3NzkSBkE8">블루투스 조종</a></b><br>
<sub>1분 4초 · 2025.12.16<br>휴대전화 앱의 막대를 밀어 로봇팔을 손으로 직접 움직입니다</sub>
</td>
</tr>
</table>

<sub>그림을 누르면 유튜브에서 영상이 열립니다. 날짜는 유튜브에 올린 날입니다.</sub>

상자를 판 위의 정해진 자리에 놓으면 로봇팔에 달린 카메라가 크기와 불량을 판정하고, 로봇팔이 상자를 집어 옮깁니다.
정상은 판에 적어 둔 대·중·소 자리에, 불량은 오른쪽에 따로 놓습니다.

2차 시연에서 관제 화면에 찍힌 판정과 로봇팔이 한 일은 이렇습니다.

| 순서 | 판정 | 화면의 확신도 | 로봇팔이 놓은 곳 |
|:-:|---|:-:|---|
| 1 | 작은 상자, 불량 | 0.96 | 오른쪽에 따로 |
| 2 | 큰 상자, 불량 | 0.97 | 오른쪽에 따로 |
| 3 | 중간 상자, 불량 | 0.98 | 오른쪽에 따로 |
| 4 | 큰 상자, 정상 | 0.95 | 대 |
| 5 | 중간 상자, 정상 | 0.98 | 중 |
| 6 | 작은 상자, 정상 | 0.78 | 소 |

- 영상에 나온 여섯 번은 모두 맞게 나누었습니다. 여러 번 되풀이한 성공률은 측정해 보지 않았습니다.
- 같은 영상의 관제 화면에는 CPU 사용률이 90%대, 카메라가 초당 11~21장으로 찍혀 있습니다. 라즈베리파이가 거의 한계까지 돌고 있었고, 다음 단계에서 보드를 젯슨으로 바꾼 까닭이 이것입니다.
- 아두이노 코드와 휴대전화 앱은 이 저장소에 없습니다.

## 학습과 관제 화면

<p align="center"><img src="assets/walnut_detect.jpg" width="420" alt="YOLOv8 검증 이미지 예측 결과"><br>
<sub>Roboflow 데이터셋으로 학습한 YOLOv8의 검증 이미지 예측 — 견과류를 양품(<code>nuts-good</code>)과
불량 등급(<code>nuts-bad0.25</code> · <code>nuts-bad0.5</code>)으로 나눕니다.
<a href="Classfication_fruit.v1i.yolov8/runs/detect/runs_detect/nuts_detect_train/">학습 결과 전체</a>.
영상에서 쓴 것은 이 모델이 아니라 상자 여섯 종류를 나누는 <code>RPI-Flask-main/best.onnx</code> 입니다</sub></p>

<p align="center"><img src="assets/dashboard.png" width="640" alt="웹 관제 대시보드"><br>
<sub>웹 관제 대시보드(<code>RPI-Flask-main/index.html</code>)를 라즈베리파이·카메라 없이 브라우저로만 띄운 화면입니다.
실제로는 왼쪽에 카메라 영상이 나오고 CPU·메모리·FPS, 탐지 내역, 생산량·불량률 차트가 채워집니다</sub></p>

```mermaid
flowchart LR
    A["Picamera2<br/>FHD · AF · AWB"] --> B["YOLOv8-seg<br/>ONNX · CPU"]
    B --> C["마스크 면적 → 크기<br/>사각형 비율 → 불량"]
    C --> D["6가지 분류"]
    D --> E["아두이노<br/>SORT:x"]
    E --> G["로봇팔<br/>정상은 대·중·소 자리로<br/>불량은 따로"]
    D --> F["웹 대시보드<br/>생산량·불량률 차트"]
```

## 버전별 발전 과정

같은 기능을 세 번 고쳐 만든 것이 그대로 남아 있습니다.

| 파일 | 역할 | 특징 |
|---|---|---|
| `app_base.py` | 초기(Base) | 인식된 픽셀을 **3D 물리 좌표로 변환**해 `MOVE:x,y,z`를 보냅니다 |
| `app_ck.py` | 메인 제어 | 마스크 면적(크기)과 사각형 비율(R값)로 **대/중/소 × 정상/불량 6가지**로 나눠 `SORT:x`를 보냅니다 |
| **`sucess.py`** | **최종 안정판** | 불량 판별 기준을 강화하고, 무게중심 계산을 정확히 하고, 목표 고정 시 **빨간 십자선 UI**를 띄웁니다 |

## 폴더 구조

| 폴더 | 내용 |
|---|---|
| [**`RPI-Flask-main/`**](RPI-Flask-main/) | **라즈베리파이 본체.** Flask와 YOLOv8-seg(ONNX)를 **CPU로** 돌립니다 |
| [`FastAPI_GPU버전-수정본/`](FastAPI_GPU버전-수정본/) | **GPU 버전.** 젯슨으로 옮겨 FastAPI + TensorRT 가속에 Gemini 관제 챗봇을 더했습니다 |
| [`sub/`](sub/) | 학습 데이터 실험 (1000장 / 1500장 세트) |
| [`Classfication_fruit.v1i.yolov8/`](Classfication_fruit.v1i.yolov8/) | Roboflow 학습용 데이터셋 (YOLOv8 포맷) |

## 주요 파일

| 파일 | 설명 |
|---|---|
| `RPI-Flask-main/camera.py` | 라즈베리파이 전용 카메라 모듈. **Picamera2**로 FHD·오토포커스(AF)·화이트밸런스(AWB)를 하드웨어 레벨에서 초기화합니다 |
| `FastAPI_GPU버전-수정본/camera.py` | **하이브리드 카메라 래퍼.** RealSense 연결을 먼저 시도하고 **실패하면 자동으로 USB 웹캠으로 폴백**하는 고가용성 구조입니다. 백그라운드 스레드로 읽어 서버 부하를 줄입니다 |
| `index.html` | 웹 관제 대시보드 — 실시간 스트리밍, CPU/메모리/FPS, 시스템 제어 버튼, **생산량·불량률 동적 차트(Chart.js)** |
| `prototype.py`, `send_test.py` | 외부 중앙 서버로 탐지 결과를 HTTP POST로 보내는 통신 테스트 |

여기서 부딪힌 **"자원이 모자란 보드에서 AI를 어떻게 돌릴 것인가"** 라는 문제가
[캡스톤 2단계의 TensorRT 최적화](../../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/)와
[광명테크 인턴의 OpenVINO 전환](../../2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/)으로 이어졌습니다.

## 1단계 → 2단계

| | 1단계 (여기, 2025) | [2단계 (2026)](../../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/) |
|---|---|---|
| 보드 | Raspberry Pi (GPU 없음) | Jetson Orin Nano (GPU) |
| 추론 | ONNX Runtime, **CPU** | **TensorRT FP16**, GPU |
| 서버 | Flask | FastAPI (멀티스레딩) |
| 카메라 | 1대 (Picamera2) | **2대 병렬** (RealSense + USB) |
| 판정 | 크기·불량 6분류 | 박스 분류 + **무게 숫자 인식** |
| 로봇팔 | 아두이노로 움직이는 로봇팔 | 모방학습(ACT)으로 가르친 로봇팔 |
| 마무리 | [시연 영상 4편](#시연-영상) | **최종 전시회 출품** |

파일별 상세 설명은 [`RPI-Flask-main/코드설명.md`](RPI-Flask-main/코드설명.md) ·
[`FastAPI_GPU버전-수정본/코드설명.md`](FastAPI_GPU버전-수정본/코드설명.md) 참고.
