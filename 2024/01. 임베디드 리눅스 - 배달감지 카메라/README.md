<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2401_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2401_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2401_dark.webp">
  <img src="../../assets/readme/2401_light.webp" width="100%" alt="배달감지 카메라. 현관 앞에 상자가 놓이면 화면에 알려 줍니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2024년</a> / <b>01 배달감지 카메라</b><br>
다음: <a href="../02.%20ASP%20+%20DB%20연동/README.md">02 ASP + DB</a></sub></p>

<!-- readme-header:end -->

> 2024년 2학기 · 임베디드 리눅스 수업 프로젝트

임베디드 리눅스 보드에서 카메라를 다뤄 본 과제입니다. **현관 앞 배달물 감지**와
**바디캠**, 두 가지를 만들었습니다.

<p align="center"><img src="assets/delivery_detect.gif" width="50%" alt="배달감지 카메라 시연"><br>
<sub>상자를 카메라 앞에 두면 화면에 <code>Baedal objective detect!!</code>가 뜹니다(평상시 조도 영상의 일부, 1.5배속)</sub></p>

## 파일

| 파일 | 내용 |
|---|---|
| `20119160 이지용 - 임베디드리눅스 프로젝트.hwpx` | 프로젝트 보고서 |
| `20119160 이지용.pptx` | 발표 자료 |
| [`배달감지 카메라-평상시.mp4`](배달감지%20카메라-평상시.mp4) | 시연 영상 — 평상시 조도 (34초) |
| [`배달 감지 카메라- 어두울때.mp4`](배달%20감지%20카메라-%20어두울때.mp4) | 시연 영상 — 저조도 환경 (16초) |
| [`바디캠.mp4`](바디캠.mp4) | 시연 영상 — 바디캠 동작 (37초) |

어두울 때를 따로 찍어 시연했습니다. 조도에 따라 인식이 얼마나 달라지는지 그때
처음 봤고, 그 경험이 [2026년 광명테크 인턴 프로젝트](../../2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/)에서
CLAHE 저조도 보정을 넣는 것으로 이어졌습니다.
