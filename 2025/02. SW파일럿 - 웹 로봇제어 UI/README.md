<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2502_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2502_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2502_dark.webp">
  <img src="../../assets/readme/2502_light.webp" width="100%" alt="웹으로 움직이는 로봇 관제 화면. 화면을 누르면 그 자리의 좌표를 ROS 로 보냅니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2025년</a> / <b>02 웹 로봇제어 UI</b><br>
이전: <a href="../01.%20캡스톤%20-%20라즈베리파이%20선별시스템/README.md">01 라즈베리파이 선별</a> &nbsp;·&nbsp; 다음: <a href="../03.%20XAMPP%20웹%20자기소개서/README.md">03 XAMPP 웹 자기소개서</a></sub></p>

<!-- readme-header:end -->

<div align="center">

[![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black)](../../기술_용어집.md#javascript)
[![ROS](https://img.shields.io/badge/roslib.js-22314E?style=flat-square&logo=ros&logoColor=white)](../../기술_용어집.md#ros2)
[![HTML5](https://img.shields.io/badge/HTML5_Canvas-E34F26?style=flat-square&logo=html5&logoColor=white)](../../기술_용어집.md#javascript)

**2025 SW 파일럿 과정 산출물**

</div>

브라우저 캔버스에 점을 찍으면 로봇이 그리로 가는 관제 UI입니다. 브라우저와 ROS를
바로 잇는 **roslib(rosbridge)** 를 썼습니다.

```mermaid
flowchart LR
    A["웹 브라우저<br/>캔버스 클릭으로 목표 좌표 지정"]
    A -->|"roslib.js<br/>(WebSocket)"| B["rosbridge_server"]
    B -->|"토픽 발행"| C["ROS 로봇"]
```

<p align="center"><img src="assets/robotui.gif" width="66%" alt="웹 로봇제어 UI 시연"><br>
<sub>캔버스를 누르면 로봇 아이콘이 그 점으로 가고, <b>좌표 전송</b>을 누르면 ROS 좌표로 바꿔
<code>/move_base_simple/goal</code>로 보냅니다. 로봇과 rosbridge 없이 브라우저만 띄워 찍은 것이라
실제로 로봇에 가지는 않습니다(화면의 "전송 완료"는 연결과 상관없이 뜹니다)</sub></p>

## 파일

| 파일 | 설명 |
|---|---|
| `web/robotics.html` | 메인 UI. 캔버스에 이동 경로를 클릭으로 지정하고 좌표 목록을 좌측 패널에 표시합니다. 마우스 위치를 실시간으로 보여주고 SweetAlert2로 알림을 띄웁니다 |
| `web/styles.css` | 스타일시트 |

## 사용 기술

| 분류 | 내용 |
|---|---|
| 로봇 통신 | **roslib.js** (rosbridge WebSocket) — 브라우저가 ROS 토픽을 직접 발행합니다 |
| 프론트 | HTML5 Canvas, JavaScript, SweetAlert2 |

> 본격적인 로봇 프로젝트는
> [2026/02. SW파일럿 — TurtleBot3 자율주행 로봇](../../2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/) 참고.
