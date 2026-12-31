<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2603_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2603_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2603_dark.webp">
  <img src="../../assets/readme/2603_light.webp" width="100%" alt="스마트팩토리 비전 검사. 색을 나누고 무게 숫자를 읽어 로봇팔이 통을 쌓습니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2026년</a> / <b>03 스마트팩토리 비전 검사</b><br>
이전: <a href="../02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/README.md">02 TurtleBot3</a> &nbsp;·&nbsp; 다음: <a href="../04.%20메디컬%20머신러닝%20대회/README.md">04 수술 위험도 예측</a></sub></p>

<!-- readme-header:end -->

<div align="center">

[![Jetson](https://img.shields.io/badge/Jetson_Orin_Nano-76B900?style=flat-square&logo=nvidia&logoColor=white)](../../기술_용어집.md#jetson)
[![TensorRT](https://img.shields.io/badge/TensorRT_FP16-76B900?style=flat-square&logo=nvidia&logoColor=white)](../../기술_용어집.md#tensorrt)
[![YOLO](https://img.shields.io/badge/YOLO-00FFFF?style=flat-square&logo=yolo&logoColor=black)](../../기술_용어집.md#yolo)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](../../기술_용어집.md#fastapi)
[![Arduino](https://img.shields.io/badge/Arduino-00979D?style=flat-square&logo=arduino&logoColor=white)](../../기술_용어집.md#arduino)

**캡스톤 디자인 2단계(최종)** · 2026년 1학기 · 4인 팀 · 최종 전시회 출품작

</div>

카메라 2대를 동시에 돌려 **박스를 분류**하고 **무게 숫자를 읽습니다.** 결과는
아두이노로 보내 **로봇팔을 움직입니다.**

> **캡스톤 디자인의 2단계이자 최종 결과물**입니다. 1단계는
> [2025년 라즈베리파이 선별 시스템](../../2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/)으로,
> 거기서 확인한 CPU 추론의 한계를 **젯슨나노 + TensorRT**로 넘어섰습니다.

<p align="center"><img src="assets/실물_전체구성_0528.jpg" width="100%" alt="완성한 시스템 전체. 왼쪽부터 초록 서보 로봇팔, 색 분류 컨베이어와 통 세 개, 젯슨 오린 나노, 흰색 SO-101 로봇팔, 관제 화면"><br>
<sub>2026년 5월 28일의 전체 구성. 왼쪽부터 서보 로봇팔, 색 분류 컨베이어와 통, 젯슨 오린 나노, SO-101 로봇팔, 관제 화면</sub></p>

```mermaid
flowchart LR
    C1["RealSense"] --> Y["YOLO 병렬 추론<br/>TensorRT FP16<br/>(FastAPI 멀티스레딩)"]
    C2["USB 웹캠"] --> Y
    Y --> A["아두이노<br/>/dev/ttyACM0"]
    A --> R["로봇팔"]
    Y --> W["관제 대시보드<br/>+ Gemini 챗봇"]
```

<p align="center"><img src="assets/dashboard.png" width="720" alt="관제 대시보드"><br>
<sub>관제 대시보드(<code>project/index.html</code>)를 카메라·젯슨 없이 브라우저로만 띄운 화면입니다.
실제로는 왼쪽 두 칸에 RealSense와 USB 웹캠 영상이 나오고, 오른쪽에 CPU·메모리·FPS와 탐지 내역이 채워집니다. 카메라를 연결한 화면은 아래 사진에 있습니다</sub></p>

## 실제로 동작하는 모습

<table>
<tr>
<td width="50%" align="center"><img src="assets/컨베이어_색분류.gif" width="300" alt="컨베이어가 빨간 큐브를 옆으로 밀어내는 모습"><br>
<sub><b>색 분류.</b> 색 센서가 큐브의 색을 읽고, 밀대가 빨간 큐브를 옆으로 밀어냅니다</sub></td>
<td width="50%" align="center"><img src="assets/실물_ACT_1층적재.gif" width="300" alt="SO-101 로봇팔이 저울 위의 파란 통을 집어 책상에 내려놓는 모습"><br>
<sub><b>1층 적재.</b> SO-101 로봇팔이 저울 위의 통을 집어 옆에 내려놓습니다 (모방학습 ACT, 실제 속도)</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/원격조작_리더팔로워.gif" width="400" alt="사람이 리더 팔을 움직이면 팔로워 팔이 따라 움직이며 물건을 옮기는 모습"><br>
<sub><b>원격 조종.</b> 사람이 왼쪽 리더 팔을 움직이면 흰색 팔로워 팔이 따라 움직입니다. 로봇에게 가르칠 시범을 이 방법으로 모았습니다 (1.5배속)</sub></td>
<td align="center"><img src="assets/실물_2층적재.gif" width="300" alt="SO-101 로봇팔이 파란 통을 다른 통 위에 쌓는 모습"><br>
<sub><b>2층 적재.</b> 통 위에 통을 쌓습니다 (1.5배속). 자동 실행인지 원격 조종인지는 기록이 남아 있지 않습니다</sub></td>
</tr>
</table>

| 무게 숫자 인식 | 박스 검출 | 전시회 날 (6월 10일) |
|---|---|---|
| <img src="assets/실물_무게인식_0514.jpg" width="100%" alt="저울의 119 g 숫자를 읽는 관제 화면"> | <img src="assets/실물_박스검출_0528.jpg" width="100%" alt="큰 통과 작은 큐브를 네모로 표시한 검출 화면, 30 FPS"> | <img src="assets/전시회_0610.jpg" width="100%" alt="전시회 책상 위의 저울, 통, SO-101 로봇팔"> |
| 저울 숫자를 카메라로 읽습니다. 118 g 이상이면 로봇팔이 움직입니다 | 큰 통과 작은 큐브를 구분합니다 (화면 표시 30 FPS) | 저울과 적재 위치, SO-101 로봇팔 |

<details>
<summary>첫 구상 스케치와 서보 로봇팔 사진</summary>

| 첫 구상 | 서보 로봇팔 집게 | 서보 로봇팔 배선 |
|---|---|---|
| <img src="assets/첫구상_스케치.png" width="100%" alt="디스펜서, 컨베이어, 카메라가 달린 틀을 그린 스케치"> | <img src="assets/서보팔_집게_0528.jpg" width="100%" alt="파란 큐브를 집은 초록 집게"> | <img src="assets/서보팔_배선_0528.jpg" width="100%" alt="서보 드라이버와 아두이노에 연결한 배선"> |

</details>

### 실물 적재 성공률

SO-101 로봇팔이 ACT 모델로 통을 옮긴 결과입니다.

| 동작 | 조건 | 시도 | 성공 | 성공률 |
|---|---|---:|---:|---:|
| 1층에 놓기 | 원래 환경, 4회차 합계 | 93 | 58 | **62.4%** |
| 1층에 놓기 | 다른 환경 | 32 | 4 | 12.5% |
| 옆에 놓기 | 원래 환경, 2회차 합계 | 50 | 11 | 22.0% |
| 옆에 놓기 | 다른 환경 | 30 | 14 | 46.7% |

남아 있던 요약 표에서 옮긴 값이고, 시도마다의 기록은 남아 있지 않습니다. 2층에 쌓기는 성공률 기록이 없습니다.
환경이 바뀌면 1층 성공률이 크게 떨어졌습니다. 아래 논문에서는 시뮬레이션으로 여러 환경의 성공률을 다시 재었습니다.
회차별 숫자와 영상은 [LAB-1309 `실제시스템_사진영상`](https://github.com/kakabab12/LAB-1309/tree/main/1_연구/4_ACT_적재논문/실제시스템_사진영상)에 있습니다.

## 주간 발표 자료

제안서부터 마지막 발표까지 한 학기 동안의 기록입니다. 팀원 4명이 각자 맡은 부분을 이어서 발표했고, 쪽 제목에 담당자 이름이 있습니다.
제가 발표한 부분은 웹 서버와 관제 화면, 젯슨의 카메라 인식, 모터 제어, 서보 로봇팔입니다. SO-101 로봇팔의 시범 수집과 ACT 학습은 주로 팀원이 맡았습니다.

| 자료 | 만든 날 | 주요 내용 |
|---|---|---|
| [제안서](주간발표/00_제안서.pdf) | 3월 6일 | 지난 학기 결과 요약, 이번 학기 목표, 역할 분담, 일정 |
| [1회](주간발표/주간발표_01.pdf) | 3월 18일 | YOLOv8 라벨링, 관제 화면에 Gemini 추가, MCP와 DB 시험, 로봇팔 부품 출력 |
| [2회](주간발표/주간발표_02.pdf) | 3월 25일 | FastAPI 서버와 Gemini 점검, 인식 모델 학습, 리더 팔과 팔로워 팔 조립 |
| [3회](주간발표/주간발표_03.pdf) | 4월 4일 | 젯슨 오린 나노 설치, 컨베이어 조사와 전체 구상, 로봇팔 메인보드 연결 문제 |
| [4회](주간발표/주간발표_04.pdf) | 4월 10일 | 젯슨으로 옮기기(TensorRT, RealSense), 디스펜서와 컨베이어 부품 출력 |
| [5회](주간발표/주간발표_05.pdf) | 4월 24일 | 뎁스 카메라로 거리 재기, 스테핑 모터 제어, 로봇팔 원격 조종 성공, 컨베이어 조립과 동작 시험 |
| [6회](주간발표/주간발표_06.pdf) | 5월 7일 | 저울 숫자 인식으로 변경, 색 센서 납땜, 컨베이어 벨트 처짐 문제, 시범 수집과 ACT 학습 시작 |
| [7회](주간발표/주간발표_07.pdf) | 5월 17일 | 추론 엔진을 ONNX Runtime으로 변경, 1층·2층·옆 시범 수집과 학습 |
| [8회](주간발표/주간발표_08.pdf) | 5월 23일 | 카메라 추가, 큰 통과 큐브 검출 학습, 실물 ACT 시험 결과와 실패 원인 |
| [9회](주간발표/주간발표_09.pdf) | 5월 30일 | 카메라 2대 관제 화면, TensorRT 복구, SO-101 적재 완성, 전시회 준비 |

만든 날은 파일을 처음 만든 날이고, 발표는 그 뒤에 했습니다. 공개하기 위해 개인정보, API 키, 사람이 나온 부분은 회색으로 가렸고 링크는 뺐습니다.

## 이 프로젝트의 핵심 — 하드웨어 고장을 설계 변경으로 극복

원래는 **CSI 카메라(IMX219)** 로 가려고 GStreamer 파이프라인까지 다 짜 뒀습니다.
그런데 전시를 앞두고 **CSI 포트가 물리적으로 고장** 났습니다.

Intel RealSense와 일반 USB 웹캠 조합으로 **구조를 갈아엎었습니다.** FastAPI
멀티스레딩으로 두 카메라의 YOLO 추론을 병렬로 돌리게 다시 짜서 **전시회는
예정대로 마쳤습니다.** 바꾸기 전 CSI 버전 코드도 지우지 않고 같이 뒀습니다.

## 논문: 적재 동작을 시뮬레이션으로 다시 평가 (대한전자공학회 2026 추계학술대회)

실제 로봇팔이 파손되어 적재 동작(ACT)을 실물로 다시 평가할 수 없었고, 논문을 쓸 때는 위의 성공률 표도 찾지 못한 상태였습니다. 그래서 같은 SO-101 팔, 저울, 통을 MuJoCo 시뮬레이션으로 다시 만들고,
통을 1층 → 옆 → 2층 순서로 쌓는 동작을 모방학습(ACT)으로 가르쳐 다시 평가했습니다.
모델은 그대로 두고 **로봇이 따라 배울 시범(시연, 스크립트로 자동 생성)을 일관되게 만드는 규칙 세 가지**만으로 세 단계 연속 성공률이 **28% → 99.0%** (200회) 가 됐고,
저울로 확인해 다시 하는 단계를 더하면 200/200 이었습니다. 여러 환경(잡동사니, 공장형, 조명 변화, 다른 물체)에서는 88~100% 입니다. 모두 시뮬레이션 결과입니다.

<p align="center"><img src="assets/ACT적재_포스터.png" width="70%" alt="학회 포스터: ACT 모방학습 기반 스마트 팩토리 순차 적재에서 시연 일관성의 영향 분석"></p>

| 파일 | 내용 |
|---|---|
| [논문 PDF](assets/ACT적재_논문_프로시딩.pdf) | ACT 모방학습 기반 스마트 팩토리 순차 적재에서 시연 일관성의 영향 분석 (이지용, 고병철). 학부생 논문경진대회, 프로시딩 3쪽 |
| [포스터 PDF](assets/ACT적재_포스터_90x120cm.pdf) | 90 × 120 cm, 포스터 세션 11/28 |
| [LAB-1309 `1_연구/4_ACT_적재논문`](https://github.com/kakabab12/LAB-1309/tree/main/1_연구/4_ACT_적재논문) | 시뮬레이션·학습·평가 코드, 결과 그림과 GIF, 일지, 발표 대본 |

## 파일별 설명

### 메인 서버 (발전 순서)

| 파일 | 설명 |
|---|---|
| **`project/jetson_USB2.py`**, `jetson_USB.py` | **최종 완성본.** 듀얼 카메라 하이브리드 제어 서버. FastAPI 멀티스레딩으로 두 카메라의 YOLO 추론(무게 숫자 / 박스 분류)을 병렬 처리하고 아두이노 시리얼로 보냅니다 |
| `project/jetson_csi_final.py`, `jetson_main1(9).py` | **Plan A 버전.** 하드웨어 파손 이전의 CSI 카메라 기반 코드. `nvarguscamerasrc` GStreamer 파이프라인으로 하드웨어 인코딩 영상을 가져오는 고성능 지향 설계였습니다 |
| `project/jetson_main1.py` | **초기 프로토타입.** 아두이노 시리얼 통신 규격(`MOVE:RIGHT` 등)을 확립하고 TensorRT 로딩을 최초로 테스트한 뼈대 코드 |

### AI 모델 최적화

| 파일 | 설명 |
|---|---|
| **`project/turnonnx.py`** | PyTorch(`.pt`)를 **TensorRT 엔진(`.engine`)** 으로 변환합니다. `half=True`로 **FP16 반정밀도 연산**을 켜서 추론 속도를 크게 끌어올린 핵심 최적화 코드입니다 |
| `project/box.*` / `number.*` | 박스 분류 / 무게 숫자 인식 모델 (`.pt` → `.onnx` → `.engine`) |

### 디버깅 도구

| 파일 | 설명 |
|---|---|
| `project/cam_check.py` | 듀얼 카메라 멀티스레딩 안정성 테스트. 두 카메라가 충돌 없이 YOLO 루프를 도는지, **프레임 락이 걸리지 않는지** 점검합니다 |
| `project/imx.py` | 단일 카메라 연결 확인용 초경량 스크립트 |

### 프론트엔드

| 파일 | 설명 |
|---|---|
| **`project/index.html`** | 실시간 관제 UI. 듀얼 카메라를 동시에 스트리밍하고 CPU·FPS를 모니터링합니다. **챗봇으로 실시간 현장 데이터를 물어** 공정 상태를 확인할 수 있습니다 |

---

> 주의: `project/lerobot/`은 HuggingFace의 **lerobot 오픈소스**입니다. 제가 쓴 코드가 아닙니다.
> 파일별 상세 설명 원본은 [`코드설명.md`](코드설명.md) 참고.
