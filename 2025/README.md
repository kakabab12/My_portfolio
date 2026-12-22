<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../assets/readme/2025_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../assets/readme/2025_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../assets/readme/2025_dark.svg">
  <img src="../assets/readme/2025_light.svg" width="100%" alt="2025년 작업. 라즈베리파이 선별 시스템, 웹으로 움직이는 로봇, 웹 자기소개서">
</picture></p>

<p align="center"><sub><a href="../README.md">포트폴리오</a> / <b>2025년</b><br>
이전: <a href="../2026/README.md">2026년</a> &nbsp;·&nbsp; 다음: <a href="../2024/README.md">2024년</a></sub></p>

<!-- readme-header:end -->

<div align="center">

라즈베리파이 실전 · 웹 기반 로봇 제어 · 웹 자기소개서

</div>

**모자란 하드웨어에서 AI를 돌리는 일**을 처음 제대로 겪은 해입니다.
그래픽카드 없는 라즈베리파이에서 YOLO를 CPU로 굴려 보고 나서야 최적화가 왜
필요한지 알았습니다. 여기서 겪은 것이 2026년 TensorRT·OpenVINO 작업으로
이어졌습니다.

| # | 프로젝트 | 시기 | 한 줄 설명 | 핵심 기술 |
|:-:|---|:-:|---|---|
| **01** | [**라즈베리파이 선별 시스템**](01.%20캡스톤%20-%20라즈베리파이%20선별시스템/) | `2학기` | **캡스톤 1단계.** 카메라로 상자의 크기와 불량을 판정하면 로봇팔이 나누어 놓습니다 ([시연 영상 4편](01.%20캡스톤%20-%20라즈베리파이%20선별시스템/README.md#시연-영상)) | `YOLOv8-seg` `ONNX` `Flask` `Arduino` |
| **02** | [**SW파일럿 — 웹 로봇제어 UI**](02.%20SW파일럿%20-%20웹%20로봇제어%20UI/) | — | 브라우저 캔버스에 좌표를 찍어 로봇을 이동시키는 관제 UI | `roslib.js` `Canvas` `rosbridge` |
| **03** | [**XAMPP 웹 자기소개서**](03.%20XAMPP%20웹%20자기소개서/) | `07월` | XAMPP(Apache+PHP+MySQL) 기반 웹 자기소개서 | `HTML/CSS` `MySQL` |
| **04** | [**수업 과제**](04.%20수업%20과제/) | `1~2학기` | 항공권 예약 ERD, 개발 계획서, 저장 프로시저, 사진 분류 (시험 정확도 92.19%) | `MySQL` `TensorFlow` |
| **05** | [**수업 정리 노트**](05.%20수업%20정리%20노트/) | `1~2학기` | 네트워크, 데이터베이스, 인공지능 등 일곱 과목을 1주차부터 차례로 정리한 글 93편 | `SQL` `UML` `TCP/IP` |

<table>
<tr>
<td align="center" width="50%"><a href="01.%20캡스톤%20-%20라즈베리파이%20선별시스템/"><img src="../assets/thumbs/rpi_arm.jpg" width="52%" alt="01 라즈베리파이 선별: 로봇팔이 파란 상자를 집은 장면"></a><br><sub>01 라즈베리파이 선별: 로봇팔이 상자를 나누는 장면</sub></td>
<td align="center" width="50%"><a href="02.%20SW파일럿%20-%20웹%20로봇제어%20UI/"><img src="../assets/thumbs/robotui.gif" width="52%" alt="02 웹 로봇제어 UI"></a><br><sub>02 웹 로봇제어 UI</sub></td>
</tr>
</table>

## 01. 캡스톤 - 라즈베리파이 선별시스템 — 캡스톤 1단계

```
[카메라] → YOLOv8-seg (ONNX, CPU) → 마스크 면적(크기) + 사각형 비율(불량)
                                   → 6가지 분류 → 아두이노 SORT:x → 로봇팔이 나누어 놓기
                                   → 웹 대시보드 (스트리밍 + 생산량/불량률 차트)
```

같은 기능을 세 번 다시 만든 것이 그대로 남아 있습니다.

| 파일 | 역할 |
|---|---|
| `app_base.py` | 초기판 — 픽셀을 3D 물리 좌표로 변환해 `MOVE:x,y,z`를 보냅니다 |
| `app_ck.py` | 메인 — 크기·불량으로 6가지로 분류해 `SORT:x`를 보냅니다 |
| **`sucess.py`** | **최종 안정판** — 불량 기준을 조이고 무게중심 계산과 조준 십자선 UI를 더했습니다 |

여기에 **GPU 버전**(젯슨 + FastAPI + TensorRT + Gemini 관제 챗봇)까지 함께 있습니다.

이 프로젝트는 **캡스톤 디자인의 1단계**입니다. 2단계는
[2026/03. 캡스톤 — 스마트팩토리 비전검사](../2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/)로 이어집니다.

## 02. SW파일럿 — 웹 로봇제어 UI

`roslib.js`로 **브라우저에서 ROS 토픽을 직접 발행**하는 구조입니다.
캔버스를 눌러 목표 좌표를 정하면 ROS 좌표로 바꿔 보내고, 보낸 좌표를 왼쪽 목록에 쌓습니다.
