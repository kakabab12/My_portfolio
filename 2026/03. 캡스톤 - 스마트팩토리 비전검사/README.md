<div align="center">

# 캡스톤 — 스마트팩토리 비전 검사 시스템

[![Jetson](https://img.shields.io/badge/Jetson_Orin_Nano-76B900?style=flat-square&logo=nvidia&logoColor=white)](../../기술_용어집.md#jetson)
[![TensorRT](https://img.shields.io/badge/TensorRT_FP16-76B900?style=flat-square&logo=nvidia&logoColor=white)](../../기술_용어집.md#tensorrt)
[![YOLO](https://img.shields.io/badge/YOLO-00FFFF?style=flat-square&logo=yolo&logoColor=black)](../../기술_용어집.md#yolo)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](../../기술_용어집.md#fastapi)
[![Arduino](https://img.shields.io/badge/Arduino-00979D?style=flat-square&logo=arduino&logoColor=white)](../../기술_용어집.md#arduino)

**캡스톤 디자인 2단계(최종)** · 2026년 1학기 · 3인 팀 · 최종 전시회 출품작

</div>

---

카메라 2대를 동시에 돌려 **박스를 분류**하고 **무게 숫자를 읽습니다.** 결과는
아두이노로 보내 **로봇팔을 움직입니다.**

> ★ **캡스톤 디자인의 2단계이자 최종 결과물**입니다. 1단계는
> [2025년 라즈베리파이 선별 시스템](../../2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/)으로,
> 거기서 확인한 CPU 추론의 한계를 **젯슨나노 + TensorRT**로 넘어섰습니다.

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
실제로는 왼쪽 두 칸에 RealSense와 USB 웹캠 영상이 나오고, 오른쪽에 CPU·메모리·FPS와 탐지 내역이 채워집니다</sub></p>

---

## 이 프로젝트의 핵심 — 하드웨어 고장을 설계 변경으로 극복

원래는 **CSI 카메라(IMX219)** 로 가려고 GStreamer 파이프라인까지 다 짜 뒀습니다.
그런데 전시를 앞두고 **CSI 포트가 물리적으로 고장** 났습니다.

Intel RealSense와 일반 USB 웹캠 조합으로 **구조를 갈아엎었습니다.** FastAPI
멀티스레딩으로 두 카메라의 YOLO 추론을 병렬로 돌리게 다시 짜서 **전시회는
예정대로 마쳤습니다.** 바꾸기 전 CSI 버전 코드도 지우지 않고 같이 뒀습니다.

---

## 논문: 적재 동작을 시뮬레이션으로 다시 평가 (대한전자공학회 2026 추계학술대회)

실제 로봇팔이 파손되어 적재 동작(ACT)의 실측 결과가 남지 않았습니다. 그래서 같은 SO-101 팔, 저울, 통을 MuJoCo 시뮬레이션으로 다시 만들고,
통을 1층 → 옆 → 2층 순서로 쌓는 동작을 모방학습(ACT)으로 가르쳐 다시 평가했습니다.
모델은 그대로 두고 **로봇이 따라 배울 시범(시연, 스크립트로 자동 생성)을 일관되게 만드는 규칙 세 가지**만으로 세 단계 연속 성공률이 **28% → 99.0%** (200회) 가 됐고,
저울로 확인해 다시 하는 단계를 더하면 200/200 이었습니다. 여러 환경(잡동사니, 공장형, 조명 변화, 다른 물체)에서는 88~100% 입니다. 모두 시뮬레이션 결과입니다.

<p align="center"><img src="assets/ACT적재_포스터.png" width="70%" alt="학회 포스터: ACT 모방학습 기반 스마트 팩토리 순차 적재에서 시연 일관성의 영향 분석"></p>

| 파일 | 내용 |
|---|---|
| [논문 PDF](assets/ACT적재_논문_프로시딩.pdf) | ACT 모방학습 기반 스마트 팩토리 순차 적재에서 시연 일관성의 영향 분석 (이지용, 고병철). 학부생 논문경진대회, 프로시딩 3쪽 |
| [포스터 PDF](assets/ACT적재_포스터_90x120cm.pdf) | 90 × 120 cm, 포스터 세션 11/28 |
| [LAB-1309 `08_개인논문_ACT적재`](https://github.com/kakabab12/LAB-1309/tree/main/08_개인논문_ACT적재) | 시뮬레이션·학습·평가 코드, 결과 그림과 GIF, 일지, 발표 대본 |

---

## 파일별 설명

### 메인 서버 (발전 순서)

| 파일 | 설명 |
|---|---|
| **`project/jetson_USB2.py`**, `jetson_USB.py` | ★ **최종 완성본.** 듀얼 카메라 하이브리드 제어 서버. FastAPI 멀티스레딩으로 두 카메라의 YOLO 추론(무게 숫자 / 박스 분류)을 병렬 처리하고 아두이노 시리얼로 보냅니다 |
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

> ⚠ `project/lerobot/`은 HuggingFace의 **lerobot 오픈소스**입니다. 제가 쓴 코드가 아닙니다.
> 파일별 상세 설명 원본은 [`코드설명.md`](코드설명.md) 참고.
