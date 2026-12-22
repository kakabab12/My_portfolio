<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2501_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2501_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2501_dark.webp">
  <img src="../../assets/readme/2501_light.webp" width="100%" alt="라즈베리파이 선별 시스템. 카메라로 크기와 불량을 가려 아두이노 분류기를 움직입니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2025년</a> / <b>01 라즈베리파이 선별</b><br>
다음: <a href="../02.%20SW파일럿%20-%20웹%20로봇제어%20UI/README.md">02 웹 로봇제어 UI</a></sub></p>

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
보내 **분류기를 제어**합니다. 어려웠던 것은 인식 자체가 아니라
**그래픽카드 없는 라즈베리파이에서 YOLOv8-seg를 CPU로 돌리는 일**이었습니다.

> **캡스톤 디자인 프로젝트의 1단계**입니다. 여기서 라즈베리파이의 성능 한계를
> 확인한 것이 다음 학기 [2단계(젯슨나노 + TensorRT)](../../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/)로
> 이어졌습니다. 두 폴더를 함께 보면 **같은 문제를 하드웨어를 바꿔가며 푼 1년치 흐름**이 보입니다.

<p align="center"><img src="assets/walnut_detect.jpg" width="420" alt="YOLOv8 검증 이미지 예측 결과"><br>
<sub>Roboflow 데이터셋으로 학습한 YOLOv8의 검증 이미지 예측 — 견과류를 양품(<code>nuts-good</code>)과
불량 등급(<code>nuts-bad0.25</code> · <code>nuts-bad0.5</code>)으로 나눕니다.
<a href="Classfication_fruit.v1i.yolov8/runs/detect/runs_detect/nuts_detect_train/">학습 결과 전체</a></sub></p>

<p align="center"><img src="assets/dashboard.png" width="640" alt="웹 관제 대시보드"><br>
<sub>웹 관제 대시보드(<code>RPI-Flask-main/index.html</code>)를 라즈베리파이·카메라 없이 브라우저로만 띄운 화면입니다.
실제로는 왼쪽에 카메라 영상이 나오고 CPU·메모리·FPS, 탐지 내역, 생산량·불량률 차트가 채워집니다</sub></p>

```mermaid
flowchart LR
    A["Picamera2<br/>FHD · AF · AWB"] --> B["YOLOv8-seg<br/>ONNX · CPU"]
    B --> C["마스크 면적 → 크기<br/>사각형 비율 → 불량"]
    C --> D["6가지 분류"]
    D --> E["아두이노<br/>SORT:x"]
    D --> F["웹 대시보드<br/>생산량·불량률 차트"]
```

## 버전별 발전 과정

같은 기능을 세 번 고쳐 만든 것이 그대로 남아 있습니다.

| 파일 | 역할 | 특징 |
|---|---|---|
| `app_base.py` | 초기(Base) | 인식된 픽셀을 **3D 물리 좌표로 변환**해 `MOVE:x,y,z`를 보냅니다 |
| `app_ck.py` | 메인 제어 | 마스크 면적(크기)과 사각형 비율(R값)로 **대/중/소 × 정상/불량 6가지**로 나눠 `SORT:x`를 보냅니다 |
| **`sucess.py`** | **최종 안정판** | 불량 판별 기준을 강화하고, 무게중심 계산을 정확히 하고, 타겟 고정 시 **빨간 십자선 UI**를 띄웁니다 |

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
| 마무리 | 학기 종료 | **최종 전시회 출품** |

파일별 상세 설명은 [`RPI-Flask-main/코드설명.md`](RPI-Flask-main/코드설명.md) ·
[`FastAPI_GPU버전-수정본/코드설명.md`](FastAPI_GPU버전-수정본/코드설명.md) 참고.
