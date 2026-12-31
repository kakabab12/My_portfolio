<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/readme/home_m_dark.webp">
  <source media="(max-width: 600px)" srcset="assets/readme/home_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/home_dark.webp">
  <img src="assets/readme/home_light.webp" width="100%" alt="카메라로 사람을 읽어 기계를 움직입니다. 키오스크 입력 장치, 자율주행 로봇, 비전 검사 설비, 연구실 로봇팔을 만들었습니다">
</picture></p>

<p align="center">
<a href="https://www.youtube.com/shorts/RBSCCwu8Yuc"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn_home_0_dark.svg"><img src="assets/readme/btn_home_0_light.svg" height="38" alt="로봇팔 시연 영상"></picture></a>
<a href="#한눈에-보기"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn_home_1_dark.svg"><img src="assets/readme/btn_home_1_light.svg" height="38" alt="프로젝트 보기"></picture></a>
<a href="https://github.com/kakabab12/LAB-1309"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn_home_2_dark.svg"><img src="assets/readme/btn_home_2_light.svg" height="38" alt="연구 기록 LAB-1309"></picture></a>
<a href="기술_용어집.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn_home_3_dark.svg"><img src="assets/readme/btn_home_3_light.svg" height="38" alt="기술 용어집"></picture></a>
<a href="실행_가이드.md"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/readme/btn_home_4_dark.svg"><img src="assets/readme/btn_home_4_light.svg" height="38" alt="실행 가이드"></picture></a>
</p>

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/readme/stats_home_m_dark.svg">
  <source media="(max-width: 600px)" srcset="assets/readme/stats_home_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme/stats_home_dark.svg">
  <img src="assets/readme/stats_home_light.svg" width="100%" alt="도중에 온 새 명령까지 끝냄 50 / 50 (시뮬 기본 설정, 일 2개, 새 장면), 키오스크 화면 1프레임 10.4 ms (19.8 ms에서 47% 줄임), 실물 로봇팔이 목표를 따라간 오차 0.7 cm (중간값, 80초 시험), 로봇팔 통 적재 3단계 99.0% (시뮬레이션 기본 장면, 논문)">
</picture></p>

<!-- readme-header:end -->

<div align="center">

**이지용** · 계명대학교 컴퓨터공학전공 · yeez0612@naver.com · 010-4803-0454

[분야별로 먼저 볼 것](#분야별로-먼저-볼-것) · [최근 소식](#최근-소식) · [한눈에 보기](#한눈에-보기) · [무엇을 만들었나](#무엇을-만들었나) · [대표 프로젝트](#대표-프로젝트-1-배리어프리-키오스크-입력-장치) · [기술](#기술-스택) · [연락처](#연락처)

</div>

웹캠으로 사람의 손과 얼굴을 읽어 기계를 움직이는 일을 주로 했습니다. 키오스크 입력 장치, 자율주행 로봇, 비전 검사 설비, 연구실 로봇팔 원격조종이 그런 작업입니다. 지금은 계명대 LAB-1309 학부연구생으로 로봇팔에게 일을 가르치는 방법을 연구합니다. 말로 시키는 로봇팔 AI를 시뮬레이션에서 확인했고, 지금은 사람이 맨손으로 일하는 영상을 카메라 한 대로 찍어 로봇을 가르치는 연구를 하고 있습니다.

## 분야별로 먼저 볼 것

시간이 없으시면 찾으시는 분야의 줄만 보셔도 됩니다. 오른쪽은 직접 재거나 돌려서 확인한 것이고, 자세한 조건은 각 쪽에 적었습니다.

| 분야 | 먼저 볼 프로젝트 | 확인한 결과 |
|---|---|---|
| **로봇 소프트웨어** | [말로 시키는 로봇팔 AI](2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/) | 일하는 도중에 새 명령이 와도 50장면 중 50장면에서 둘 다, 일 세 개는 48장면에서 모두 끝냄 (시뮬레이션 기본 설정) |
| | [웹캠으로 실물 로봇팔 조종](<2026/07. 학부연구생 - 웹캠 PiPER 원격조종/>) | 실물 팔이 목표를 따라간 오차 0.7 cm (중간값, 80초) |
| | [TurtleBot3 자율주행](<2026/02. SW파일럿 - TurtleBot3 자율주행 로봇/>) | 지도 위 네 지점을 한 바퀴 도는 시연 (두 구간은 Nav2 자율주행, 두 구간은 손짓과 조이스틱), 네 가지 조종 입력을 노드 하나로 정리 |
| **비전 AI** | [배리어프리 키오스크](<2026/01. 광명테크 인턴 - 배리어프리 키오스크/>) (기업 인턴) | 얼굴과 손을 읽어 커서 조작, 끌 때 떨림 2.05 → 0.78 px |
| | [두 손으로 로봇팔 두 대 조종](<2026/08. 학부연구생 - PiPER 로봇팔 2대 조종/>) | 카메라 두 대에서 손이 잡힌 비율 46 · 62% → 97 · 95% |
| **작은 기기에서 AI 돌리기** | [배리어프리 키오스크](<2026/01. 광명테크 인턴 - 배리어프리 키오스크/>) | 그래픽카드 없이 한 프레임 19.8 → 10.4 ms, 배포 용량 8 → 1.1 GB |
| | [스마트팩토리 비전 검사](<2026/03. 캡스톤 - 스마트팩토리 비전검사/>) · [라즈베리파이 선별](<2025/01. 캡스톤 - 라즈베리파이 선별시스템/>) | 젯슨에서 TensorRT, 라즈베리파이에서 ONNX로 실시간 판정 |
| **모델 학습과 평가** | [통 적재 논문](<2026/03. 캡스톤 - 스마트팩토리 비전검사/README.md#논문-적재-동작을-시뮬레이션으로-다시-평가-대한전자공학회-2026-추계학술대회>) (대한전자공학회 2026 추계) | 시범 데이터를 고쳐 세 단계 연속 성공 28 → 99.0% (시뮬레이션) |

## 최근 소식

| 날짜 | 소식 |
|---|---|
| 2026.12.31 | 사람이 맨손으로 일하는 영상을 카메라 한 대로만 찍어도 로봇을 가르칠 수 있는지 알아보는 [새 연구](https://github.com/kakabab12/LAB-1309/tree/main/1_%EC%97%B0%EA%B5%AC/1_Point_Policy_%EC%B9%B4%EB%A9%94%EB%9D%BC1%EB%8C%80)를 시작했습니다 |
| 2026.12.31 | 논문 Point Policy를 읽고 연구실 세미나에서 발표했습니다 ([슬라이드와 대본](https://github.com/kakabab12/LAB-1309/tree/main/3_%EA%B8%B0%EB%A1%9D/%EB%85%BC%EB%AC%B8%EB%A6%AC%EB%B7%B0)) |
| 2026.12.24 | [말로 시키는 로봇팔 AI](2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/)의 평가를 끝냈습니다. 조건 네 가지의 결과와, 하나씩 빼 보며 [무엇이 성공률을 올렸는지](2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/README.md#무엇이-성공률을-올렸나) 나누어 본 것을 넣었습니다 |
| 2026.12.23 | 연구 [말로 시키는 로봇팔 AI](2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/)의 쪽을 새로 만들었습니다. 처음 보는 장면에서 잰 결과와, 비교 방법이 왜 실패했는지를 넣었습니다 |
| 2026.12.23 | 캡스톤 1단계 [라즈베리파이 선별 시스템](<2025/01. 캡스톤 - 라즈베리파이 선별시스템/README.md#시연-영상>)에 로봇팔이 상자를 나누는 시연 영상 네 편을 넣었습니다 |
| 2026.12.23 | 수업에서 [직접 만든 것](#수업에서-직접-만든-것)을 모으고, 열네 과목을 1주차부터 차례로 정리했습니다 ([2026](<2026/10. 수업 정리 노트/>), [2025](<2025/05. 수업 정리 노트/>), [2024](<2024/04. 수업 정리 노트/>)) |
| 2026.12.22 | [캡스톤](<2026/03. 캡스톤 - 스마트팩토리 비전검사/>)에 실물 사진·영상, 매주 발표 자료, 그때 잰 로봇팔 성공률을 찾아 넣었습니다 |
| 2026.12.18 | [두 손 조종 프로그램](<2026/08. 학부연구생 - PiPER 로봇팔 2대 조종/README.md#실물-로봇팔로-처음-1218>)으로 실물 로봇팔 PiPER 한 대를 처음 움직였습니다 |
| 2026.12.09 | 진짜 두 손으로 시뮬 로봇팔 두 대를 조종해 [큐브 두 개를 옮겼습니다](<2026/08. 학부연구생 - PiPER 로봇팔 2대 조종/README.md#진짜-두-손으로-129>) |
| 2026.11.28 | 대한전자공학회 2026 추계학술대회에서 [논문 포스터](<2026/03. 캡스톤 - 스마트팩토리 비전검사/README.md#논문-적재-동작을-시뮬레이션으로-다시-평가-대한전자공학회-2026-추계학술대회>)를 발표했습니다 |
| 2026.09 | [배리어프리 키오스크](<2026/01. 광명테크 인턴 - 배리어프리 키오스크/README.md#출시-준비--인턴-3개월차-202609>) 출시 점검을 마쳤습니다 |

## 한눈에 보기

<table>
<tr>
<td align="center" valign="top" width="33%">
<a href="2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/"><img src="assets/thumbs/vla_research.png" width="100%" alt="말로 시키는 로봇팔 AI 연구"></a><br>
<b><a href="2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/">말로 시키는 로봇팔 AI 연구</a></b><br>
<sub>일하는 도중 새 명령에도 이어서 · SmolVLA<br><code>2026 학부연구생</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/"><img src="assets/thumbs/piper_pair.png" width="100%" alt="두 손으로 로봇팔 두 대 조종"></a><br>
<b><a href="2026/08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/">두 손으로 로봇팔 두 대 조종</a></b><br>
<sub>왼손은 왼팔, 오른손은 오른팔 · 부딪힘 막기<br><code>2026 학부연구생</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/07.%20학부연구생%20-%20웹캠%20PiPER%20원격조종/"><img src="assets/thumbs/piper_webcam.png" width="100%" alt="웹캠으로 실물 로봇팔 원격조종"></a><br>
<b><a href="2026/07.%20학부연구생%20-%20웹캠%20PiPER%20원격조종/">웹캠으로 실물 로봇팔 원격조종</a></b><br>
<sub>손을 재서 연구실 PiPER가 따라 집음<br><code>2026 학부연구생</code></sub>
</td>
</tr>
<tr>
<td align="center" valign="top" width="33%">
<a href="2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/"><img src="assets/thumbs/kiosk.gif" width="100%" alt="배리어프리 키오스크 입력 장치"></a><br>
<b><a href="2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/">배리어프리 키오스크 입력 장치</a></b><br>
<sub>고개로 커서를 옮기고 입을 벌려 클릭·드래그<br><code>2026 기업 인턴</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/"><img src="assets/thumbs/factory_cell.jpg" width="100%" alt="스마트팩토리 비전 검사"></a><br>
<b><a href="2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/">스마트팩토리 비전 검사</a></b><br>
<sub>카메라 2대로 색과 무게를 읽어 로봇팔이 쌓기<br><code>2026 캡스톤 2단계</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/"><img src="assets/thumbs/turtlebot3.png" width="100%" alt="TurtleBot3 자율주행 로봇"></a><br>
<b><a href="2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/">TurtleBot3 자율주행 로봇</a></b><br>
<sub>SLAM 지도 위 A→B→C→D 순찰 · ROS 2<br><code>2026 팀 프로젝트</code></sub>
</td>
</tr>
<tr>
<td align="center" valign="top" width="33%">
<a href="2026/04.%20메디컬%20머신러닝%20대회/"><img src="assets/thumbs/medical.png" width="100%" alt="수술 위험도 예측 AI"></a><br>
<b><a href="2026/04.%20메디컬%20머신러닝%20대회/">수술 위험도 예측 AI</a></b><br>
<sub>ICU 위험·수술시간 예측과 근거 브리핑<br><code>2026 대회</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/05.%20웹캠%20로봇팔%20원격조종/"><img src="assets/thumbs/arm.png" width="100%" alt="웹캠 하나로 로봇팔 원격조종"></a><br>
<b><a href="2026/05.%20웹캠%20로봇팔%20원격조종/">웹캠 하나로 로봇팔 원격조종</a></b><br>
<sub>팔꿈치 90°면 로봇도 90° (원리 그림)<br><code>2026 개인</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2026/06.%20웹서버%20DB%20연동%20기초/"><img src="assets/thumbs/webdb.gif" width="100%" alt="웹서버 + DB 교재"></a><br>
<b><a href="2026/06.%20웹서버%20DB%20연동%20기초/">웹서버 + DB 교재</a></b><br>
<sub>같은 앱을 서버 3종 × DB 2종으로<br><code>2026 학습·교재</code></sub>
</td>
</tr>
<tr>
<td align="center" valign="top" width="33%">
<a href="2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/"><img src="assets/thumbs/rpi_arm.jpg" width="100%" alt="라즈베리파이 선별 시스템"></a><br>
<b><a href="2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/">라즈베리파이 선별 시스템</a></b><br>
<sub>크기·불량을 판정해 로봇팔이 나누기 · 영상 4편<br><code>2025 캡스톤 1단계</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="2025/02.%20SW파일럿%20-%20웹%20로봇제어%20UI/"><img src="assets/thumbs/robotui.gif" width="100%" alt="웹 로봇제어 UI"></a><br>
<b><a href="2025/02.%20SW파일럿%20-%20웹%20로봇제어%20UI/">웹 로봇제어 UI</a></b><br>
<sub>캔버스를 눌러 ROS 목표 좌표 전송<br><code>2025 SW파일럿</code></sub>
</td>
<td align="center" valign="top" width="33%">
<a href="개인%20프로젝트/고클린%20-%20윈도우%20최적화%20도구/"><img src="assets/thumbs/goclean.gif" width="100%" alt="윈도우 최적화 도구 (고클린)"></a><br>
<b><a href="개인%20프로젝트/고클린%20-%20윈도우%20최적화%20도구/">윈도우 최적화 도구 (고클린)</a></b><br>
<sub>청소·게임모드·진단을 한 화면, exe 배포<br><code>개인 도구</code></sub>
</td>
</tr>
</table>

<sub>그림을 누르면 해당 프로젝트 폴더로 갑니다. 움직이는 그림은 시연 영상을 줄였거나 프로그램을 직접 띄워 찍은 것이고,
장비가 없어 빈칸으로 찍힌 화면은 각 README에 그렇게 적어 두었습니다. 더 앞의 작업은 <a href="2024/">2024년</a>과 <a href="2021/">2021년</a> 폴더에 있습니다.</sub>

## 무엇을 만들었나

<table>
<tr><th width="200">무엇을</th><th>어떤 문제를 풀었나</th><th width="130">언제, 어떤 형태로</th></tr>
<tr><td><b><a href="2026/11.%20학부연구생%20-%20말로%20시키는%20로봇팔%20AI/">말로 시키는 로봇팔 AI 연구</a></b></td><td>카메라 화면과 말로 된 명령을 보고 움직이는 로봇팔 AI(SmolVLA)가 <b>일하는 도중 새 명령을 받아도 처음으로 돌아가지 않고 이어서</b> 하게 만드는 연구입니다. 실물 PiPER를 그대로 옮긴 시뮬레이션의 처음 보는 장면 50개에서 일 두 개를 모두 끝냈습니다. 지시문만 바꾸고 다시 시도하는 방법은 39개였습니다 (기본 설정). 일 세 개, 바뀐 조명, 많은 물체에서도 44~48개로 더 높았습니다. 실물에서는 아직 재지 않았습니다</td><td align="center"><code>2026.09~</code><br><b>학부연구생</b></td></tr>
<tr><td><b><a href="2026/07.%20학부연구생%20-%20웹캠%20PiPER%20원격조종/">웹캠으로 실물 로봇팔 원격조종</a></b></td><td>웹캠으로 사람 손을 재서, <b>연구실 실물 로봇팔 PiPER가 손을 따라 물체를 집게</b> 했습니다. 로봇에게 가르칠 시범 데이터를 VR 장비 없이 모으려는 작업입니다. 카메라 기둥(80 cm) 3D 프린팅 파일과, 사람 손 영상만으로 로봇을 가르치는 논문 방식(Point Policy, 시뮬 PiPER, 12/11 손 점 9개), 실물 팔 대신 끼우는 시뮬 팔(11/30)도 들어 있습니다</td><td align="center"><code>2026.11</code><br><b>학부연구생</b></td></tr>
<tr><td><b><a href="2026/08.%20학부연구생%20-%20PiPER%20로봇팔%202대%20조종/">두 손으로 로봇팔 두 대 조종</a></b></td><td>카메라 두 대로 두 손을 재서 <b>왼손은 왼팔, 오른손은 오른팔을 움직이고</b>, 두 팔이 서로 부딪히지 않게 막습니다. 시뮬 PiPER 두 대에서 물체를 동시에 옮기기, 긴 막대를 같이 들기를 확인했고, 진짜 두 손으로 큐브 두 개를 옮겼습니다. 손이 끊기던 원인을 단계별로 재서 찾아, 손이 잡힌 비율을 46·62%에서 97·95%로 올렸습니다. 12/18 에는 실물 PiPER 한 대로 물건을 원하는 자리에 옮겨 놓았습니다. 실물 두 대를 같이 움직이는 것은 아직 측정해 보지 않았습니다</td><td align="center"><code>2026.12</code><br><b>학부연구생</b></td></tr>
<tr><td><b><a href="2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/">배리어프리 키오스크 입력 장치</a></b></td><td>손을 쓰기 어려운 분이 <b>고개와 입만으로 민원발급기를 조작</b>할 수 있게 했습니다. 웹캠 한 대만 씁니다</td><td align="center"><code>2026.07~09</code><br><b>기업 인턴</b><br><sub>9월은 출시 준비</sub></td></tr>
<tr><td><b><a href="2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/">자율주행 로봇</a></b></td><td>손짓·자이로 장갑으로 로봇을 조종하고, 지도를 만들어 <b>스스로 순찰</b>하게 했습니다. 기계 소리로 고장도 감지합니다</td><td align="center"><code>2026.08</code><br>팀 프로젝트</td></tr>
<tr><td><b><a href="2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/">스마트팩토리 비전 검사</a></b></td><td>카메라 두 대로 박스를 분류하고 무게 숫자를 읽어 <b>로봇팔을 제어</b>합니다. 실물 로봇팔(모방학습 ACT)은 1층 적재를 93번 중 58번 해냈고, 그 뒤 적재 동작을 시뮬레이션으로 다시 평가해 대한전자공학회 2026 추계학술대회 학부생 논문경진대회에 논문을 냈습니다. 시뮬레이션에서 세 단계를 이어서 성공한 비율은 28%에서 99.0%로 올랐습니다 (<a href="2026/03.%20캡스톤%20-%20스마트팩토리%20비전검사/#논문-적재-동작을-시뮬레이션으로-다시-평가-대한전자공학회-2026-추계학술대회">논문·포스터</a>)</td><td align="center"><code>2026 상반기</code><br>캡스톤 2단계</td></tr>
<tr><td><b><a href="2026/04.%20메디컬%20머신러닝%20대회/">수술 위험도 예측 AI</a></b></td><td>수술 <b>전</b> 데이터만으로 중환자실 입원 위험과 수술 시간을 예측하고, <b>왜 그렇게 판단했는지까지</b> 의료진에게 설명합니다</td><td align="center"><code>2026.05</code><br>대회</td></tr>
<tr><td><b><a href="2026/05.%20웹캠%20로봇팔%20원격조종/">웹캠 로봇팔 원격조종</a></b></td><td>센서나 장갑 없이 <b>웹캠만으로</b> 사람 팔을 따라 하는 6축 로봇팔을 만들었습니다</td><td align="center"><code>2026</code><br>개인</td></tr>
<tr><td><b><a href="2026/06.%20웹서버%20DB%20연동%20기초/">웹서버 + DB 교재</a></b></td><td>같은 앱을 <b>서버 3종 × DB 2종</b>으로 만들어 차이를 정리하고, <b>15챕터 교재를 직접 썼습니다</b></td><td align="center"><code>2026</code><br>학습</td></tr>
<tr><td><b><a href="2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/">라즈베리파이 선별 시스템</a></b></td><td>그래픽카드 없는 라즈베리파이에서 상자의 크기와 불량을 판정하고, <b>로봇팔이 크기별 자리에 나누어 놓게</b> 했습니다 (<a href="2025/01.%20캡스톤%20-%20라즈베리파이%20선별시스템/README.md#시연-영상">시연 영상 4편</a>)</td><td align="center"><code>2025 2학기</code><br>캡스톤 1단계</td></tr>
<tr><td><b><a href="개인%20프로젝트/고클린%20-%20윈도우%20최적화%20도구/">윈도우 최적화 도구</a></b></td><td>PC 청소·게임모드·진단을 한 화면에 모아 <b>실행파일로 배포</b>했습니다</td><td align="center">개인 도구</td></tr>
</table>

목록을 늘어놓고 보니 공통점이 하나 보입니다. **전부 성능이 모자란 기계 위에서
돌려야 했습니다.** 민원발급기에는 그래픽카드가 없고, 라즈베리파이는 그보다도
느립니다. 그래서 "돌아가게 만드는 일"보다 **"이 하드웨어에서 돌아가게 만드는 일"**
에 훨씬 오래 매달렸습니다.

## 수업에서 직접 만든 것

| 무엇 | 무엇을 알아냈나 | 과목 |
|---|---|---|
| [**멀티스레드로 1억 칸 더하기**](<2026/09. 수업 과제/03. 운영체제 - 멀티스레드/>) | 스레드 열 개로 21배 빨라진 결과를 다시 나누어 재니, 스레드의 효과는 2~3배이고 나머지는 **메모리를 읽는 방향** 덕분이었습니다 | 운영체제 |
| [**Mutex와 RW Lock 비교**](<2026/09. 수업 과제/02. 운영체제 - RW Lock/>) | 같은 코드가 노트북에서는 11.9배, 다른 PC에서는 5.7배 빨랐습니다. 배수는 컴퓨터와 함께 적어야 합니다 | 운영체제 |
| [**CIFAR-10 사진 분류**](<2025/04. 수업 과제/04. 실감응용인공지능 - CIFAR-10/>) | 합성곱 신경망으로 사진 10종을 나누어 시험 정확도 <b>92.19%</b>를 얻었습니다 | 실감응용인공지능 |
| [**항공권 예약 ERD**](<2025/04. 수업 과제/01. 데이터베이스 - 항공권 예약 ERD/>) | 그린 설계를 다시 보며, 매일 뜨는 노선을 담지 못하는 약점을 찾았습니다 | 데이터베이스 |
| [**순서도로 만든 프로그램**](<2024/03. 수업 과제/01. 소프트웨어 사고 - 순서도/>) | 입력에서 버블 정렬까지 석 달 동안 64개를 만들었고, 다시 열어 오류 여섯 가지를 찾아 고치는 방법을 적었습니다 | SW와 논리적 사고 |

과목마다 배운 것은 해마다 따로 모은 수업 정리 노트에 있습니다 ([2026](<2026/10. 수업 정리 노트/>), [2025](<2025/05. 수업 정리 노트/>), [2024](<2024/04. 수업 정리 노트/>)). 과제는 직접 한 것이고, 글과 코드를 다듬는 데 AI 도구의 도움을 받았습니다. 주차별 정리 글은 AI 도구의 도움을 받아 다시 쓴 것입니다.

## 일하면서 지킨 것

**막히면 방법을 바꿉니다.** 전시를 며칠 앞두고 카메라 포트가 고장 났을 때는
설계를 통째로 갈아엎고 다른 구성으로 다시 만들어서 일정을 맞췄습니다.

**남이 볼 수 있게 남깁니다.** 개발일지를 42편 썼고 오류 모음도 따로
정리했습니다. 잘된 것만 적으면 나중에 쓸모가 없어서, 실패한 시도와 되돌린
결정도 같이 적었습니다.

## AI 도구와 일하는 방식

2026년 9월부터 연구에 AI 코딩 도구(Claude Code)를 꾸준히 씁니다. 숨기지 않고, 무엇을 맡기고 무엇을 맡기지 않는지 정해 두었습니다.

| 같이 하는 것 | 맡기지 않는 것 |
|---|---|
| 세부 방법 짜기와 코드 작성, 며칠씩 이어지는 학습과 평가, 표와 그림, 일지 정리 | 연구 주제와 지켜야 할 조건 정하기, 실물 로봇팔을 움직이는 일, 비밀번호와 인증 |

도구가 틀린 적도 있습니다. 기다리는 명령이 엉뚱한 프로그램에 걸려 9시간을 그냥 보낸 뒤로는 원인을 기록에서 찾아 규칙으로 남기고,
도구가 매번 그 규칙을 읽게 했습니다. 재지 않은 효과는 가능성으로만 적습니다.

## 기억에 남는 판단

**성능보다 라이선스를 택했습니다.** 쓰던 라이브러리가 AGPL이었습니다. 그대로
두면 회사 제품 소스까지 공개해야 할 수 있어서, 아쉬웠지만 안전한 쪽으로 전부
바꿨습니다.

**감으로 고치다 멈추고 도구를 만들었습니다.** 커서가 휘는 문제를 어림값으로 두 번
손봤는데 오히려 나빠졌습니다. 세 번째에는 추측을 접고 곡률을 측정하는 도구부터
만들었고, 거기서 진짜 원인이 나왔습니다.

## 저장소 구조

연도별로 나눴습니다. 위에서부터 최신 작업입니다.

```
My_portfolio
├── 2026/                    ← 최신 · 비중이 가장 큰 작업들
│   ├── 01. 광명테크 인턴 - 배리어프리 키오스크   기업 인턴
│   ├── 02. SW파일럿 - TurtleBot3 자율주행 로봇     팀 프로젝트
│   ├── 03. 캡스톤 - 스마트팩토리 비전검사          캡스톤
│   ├── 04. 메디컬 머신러닝 대회                    대회
│   ├── 05. 웹캠 로봇팔 원격조종                    개인
│   ├── 06. 웹서버 DB 연동 기초                     학습교재 집필
│   ├── 07. 학부연구생 - 웹캠 PiPER 원격조종         학부연구생
│   ├── 08. 학부연구생 - PiPER 로봇팔 2대 조종       학부연구생
│   ├── 09. 수업 과제                              C, 운영체제
│   ├── 10. 수업 정리 노트                         세 과목 38편, 주차별
│   └── 11. 학부연구생 - 말로 시키는 로봇팔 AI       학부연구생, 2026.09~12 연구
├── 2025/
│   ├── 01. 캡스톤 - 라즈베리파이 선별시스템
│   ├── 02. SW파일럿 - 웹 로봇제어 UI
│   ├── 03. XAMPP 웹 자기소개서
│   ├── 04. 수업 과제                              ERD, SQL, 사진 분류
│   └── 05. 수업 정리 노트                         일곱 과목 93편, 주차별
├── 2024/
│   ├── 01. 임베디드 리눅스 - 배달감지 카메라
│   ├── 02. ASP + DB 연동
│   ├── 03. 수업 과제                              순서도, ERD, 기획서
│   └── 04. 수업 정리 노트                         네 과목 22편, 주차별
├── 2021/
│   └── 01. Express 블로그 - 게시판      ← 가장 오래된 작업
└── 개인 프로젝트/            ← 시기를 특정하기 어려운 것들
    ├── 고클린 - 윈도우 최적화 도구
    └── [외부코드] 마인크래프트 falling-pickaxe
```

학부연구생으로 하는 연구의 일지·결과·주간보고는 따로 [**LAB-1309**](https://github.com/kakabab12/LAB-1309) 저장소에 모아 두었습니다.

## 프로젝트 타임라인

```mermaid
gantt
    title 프로젝트 진행 흐름
    dateFormat YYYY-MM
    axisFormat %Y-%m

    section 2021
    Express 블로그 (게시판)            :2021-06, 1M

    section 2024
    임베디드 리눅스 (배달감지 카메라)   :2024-09, 4M
    ASP + DB 연동                      :2024-09, 4M

    section 2025
    SW파일럿 (웹 로봇제어 UI)          :2025-03, 6M
    XAMPP 웹 자기소개서                 :2025-07, 1M
    캡스톤 1단계 (라즈베리파이)          :2025-09, 4M

    section 2026
    캡스톤 2단계 (젯슨·TensorRT)        :2026-03, 4M
    메디컬 머신러닝 대회                :2026-05, 1M
    광명테크 인턴 (배리어프리 키오스크) :crit, 2026-07, 3M
    SW파일럿 (TurtleBot3 자율주행)     :2026-08, 1M
    헤드트래커 출시 준비 (인턴 3개월차) :2026-09, 1M
    학부연구생 (로봇팔 AI 작업 전환 연구) :2026-09, 4M
    학부연구생 (웹캠 PiPER 원격조종)   :crit, 2026-11, 1M
    학부연구생 (PiPER 로봇팔 2대 조종)  :crit, 2026-12, 1M
```

## 기술 스택

배지를 누르면 그 기술을 어디에 왜 썼는지 볼 수 있습니다. 전체 설명은 [기술 용어집](기술_용어집.md)에 있습니다.

<table align="center">
<tr><td align="right"><sub><b>언어</b></sub></td><td><a href="기술_용어집.md#python"><img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white"></a> <a href="기술_용어집.md#cpp"><img alt="C/C++" src="https://img.shields.io/badge/C%2FC%2B%2B-00599C?style=flat-square&logo=cplusplus&logoColor=white"></a> <a href="기술_용어집.md#javascript"><img alt="JavaScript" src="https://img.shields.io/badge/JavaScript-F7DF1E?style=flat-square&logo=javascript&logoColor=black"></a></td></tr>
<tr><td align="right"><sub><b>비전 · AI</b></sub></td><td><a href="기술_용어집.md#opencv"><img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-5C3EE8?style=flat-square&logo=opencv&logoColor=white"></a> <a href="기술_용어집.md#mediapipe"><img alt="MediaPipe" src="https://img.shields.io/badge/MediaPipe-0097A7?style=flat-square&logo=google&logoColor=white"></a> <a href="기술_용어집.md#pytorch"><img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white"></a> <a href="기술_용어집.md#smolvla"><img alt="SmolVLA" src="https://img.shields.io/badge/SmolVLA_·_lerobot-FFD21E?style=flat-square&logo=huggingface&logoColor=black"></a></td></tr>
<tr><td align="right"><sub><b>빠르게 돌리기</b></sub></td><td><a href="기술_용어집.md#tensorrt"><img alt="TensorRT" src="https://img.shields.io/badge/Jetson_·_TensorRT-76B900?style=flat-square&logo=nvidia&logoColor=white"></a> <a href="기술_용어집.md#openvino"><img alt="OpenVINO" src="https://img.shields.io/badge/OpenVINO-0071C5?style=flat-square&logo=intel&logoColor=white"></a> <a href="기술_용어집.md#onnx"><img alt="ONNX" src="https://img.shields.io/badge/ONNX_Runtime-005CED?style=flat-square&logo=onnx&logoColor=white"></a></td></tr>
<tr><td align="right"><sub><b>로봇</b></sub></td><td><a href="기술_용어집.md#ros2"><img alt="ROS 2" src="https://img.shields.io/badge/ROS_2_Humble-22314E?style=flat-square&logo=ros&logoColor=white"></a> <a href="기술_용어집.md#mujoco"><img alt="MuJoCo" src="https://img.shields.io/badge/MuJoCo-4B5563?style=flat-square"></a> <a href="기술_용어집.md#piper"><img alt="AgileX PiPER" src="https://img.shields.io/badge/AgileX_PiPER-2A6F97?style=flat-square"></a> <a href="기술_용어집.md#raspberrypi"><img alt="Raspberry Pi" src="https://img.shields.io/badge/Raspberry_Pi-A22846?style=flat-square&logo=raspberrypi&logoColor=white"></a> <a href="기술_용어집.md#arduino"><img alt="Arduino" src="https://img.shields.io/badge/Arduino_·_ESP32-00979D?style=flat-square&logo=arduino&logoColor=white"></a></td></tr>
<tr><td align="right"><sub><b>웹 · DB</b></sub></td><td><a href="기술_용어집.md#flask"><img alt="Flask" src="https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white"></a> <a href="기술_용어집.md#fastapi"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white"></a> <a href="기술_용어집.md#nodejs"><img alt="Node.js" src="https://img.shields.io/badge/Node.js-339933?style=flat-square&logo=nodedotjs&logoColor=white"></a> <a href="기술_용어집.md#mongodb"><img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-47A248?style=flat-square&logo=mongodb&logoColor=white"></a> <a href="기술_용어집.md#mysql"><img alt="MySQL" src="https://img.shields.io/badge/MySQL-4479A1?style=flat-square&logo=mysql&logoColor=white"></a></td></tr>
</table>

<details>
<summary><b>쓴 도구를 모두 보기</b></summary>

<table>
<tr><td width="20%"><b>언어</b></td><td>

`Python`(주력) · `C/C++`(Arduino·ESP32) · `JavaScript` · `HTML/CSS` · `SQL`

</td></tr>
<tr><td><b>비전 · AI</b></td><td>

`MediaPipe`(Hand/Face/Pose Landmarker) · `YOLOv8` / `YOLOv8-seg` · `OpenCV`
`LightGBM` · `XGBoost` · `SHAP`(설명가능 AI)
[`SmolVLA`](기술_용어집.md#smolvla)(카메라 화면과 지시문으로 로봇을 움직이는 VLA, LoRA 학습)

</td></tr>
<tr><td><b>추론 최적화</b></td><td>

[`PyTorch`](기술_용어집.md#pytorch) · [`ONNX Runtime`](기술_용어집.md#onnx) · [`TensorRT`](기술_용어집.md#tensorrt)(FP16 반정밀도) · [`OpenVINO`](기술_용어집.md#openvino)

학습은 PyTorch로 하고, 배포할 때 ONNX·TensorRT·OpenVINO로 바꿔서 씁니다

</td></tr>
<tr><td><b>로보틱스</b></td><td>

`ROS 2 Humble` · `Nav2` · `SLAM Toolbox` · `TurtleBot3` · `DynamixelSDK` · `lerobot`
[`AgileX PiPER`](기술_용어집.md#piper)(CAN 관절 제어) · [`MuJoCo`](기술_용어집.md#mujoco)(물리 시뮬레이션)

</td></tr>
<tr><td><b>하드웨어</b></td><td>

`Jetson Orin Nano` · `Raspberry Pi` · `Arduino` · `ESP32`(MPU6050) · `OpenCR` · `Intel RealSense`

</td></tr>
<tr><td><b>백엔드 · 웹</b></td><td>

`Flask` · `FastAPI` · `Express`(Node.js) · `ASP` · `MySQL` · `SQLite` · `MongoDB`

</td></tr>
<tr><td><b>기타</b></td><td>

`Git` · `PyInstaller` · 델파이7 연동(stdio 파이프) · `Chart.js`

</td></tr>
</table>

</details>

## 대표 프로젝트 1. 배리어프리 키오스크 입력 장치

> (주)광명테크 인턴 · `2026.07 ~ 09` (3개월, 마지막 달은 출시 준비) · [폴더 바로가기](2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/)

동사무소나 법원에 놓이는 무인 민원발급기를, 손을 쓰기 어려운 사용자도 조작할 수
있게 만드는 입력 장치입니다. **일반 웹캠 한 대만** 쓰고 별도 센서는 달지 않습니다.

```mermaid
flowchart LR
    A["웹캠 1대"] --> B["MediaPipe<br/>Face / Hand Landmarker"]
    B --> C{"조작 방식"}
    C -->|"손을 못 쓰는 사용자"| D["헤드트래커<br/>고개로 커서 · 입 벌려 클릭"]
    C -->|"일반 사용자"| E["손 제스처<br/>손모양 × 쓸기방향 10종"]
    D --> F["얼굴 기준 좌표계<br/>+ 1€ Filter"]
    E --> F
    F --> G["델파이7 키오스크 UI<br/>(stdio 파이프)"]
```

### 수치로 본 결과

| 항목 | 이전 | 이후 | 개선 |
|---|:-:|:-:|:-:|
| 배포 용량 | 8 GB | **1.1 GB** | 86% 감소 |
| 1프레임 렌더링 시간 | 19.8 ms | **10.4 ms** | 47% 단축 |
| 몸이 움직일 때 커서 오차 | 밀려감 | **0 px** | 원리적 해결 |
| 입 벌릴 때 커서 오차 | 밀려남 | **0.00 px** | 해결 |
| 드래그 중 커서 떨림 | 2.05 px | **0.78 px** | 62% 감소 |
| 카메라 고장 시 | 조용히 정지 | **4초 내 자동 복구** | — |
| 오류 40초치 로그량 | 약 1,200줄 | **2줄** | 99% 감소 |
| 렌더 프레임 | 30 fps | **60 fps** | 2배 |

인턴 마지막 달인 9월에는 실제 키오스크에 넣을 수 있게 다듬었습니다 — 카메라를 어떻게 달아도 방향이
맞는 상대 회전 매핑, 광각 렌즈 자가 보정, 시험 961건과 30분 연속 실행까지 통과한 출시 점검.
→ [출시 준비 — 인턴 3개월차](2026/01.%20광명테크%20인턴%20-%20배리어프리%20키오스크/#출시-준비--인턴-3개월차-202609)

<details>
<summary><b>대표 문제 해결 3건 — 펼쳐보기</b></summary>

<br>

### 1. 깊이 센서 없이 "조작하는 사람"만 구별하기

이 키오스크는 동사무소처럼 **줄을 서는 곳**에 놓입니다. 일반 RGB 카메라만 쓰니
거리 정보가 없어서, 뒤나 옆에 선 사람의 손이 같이 잡히고 조작권이 수시로
넘어갔습니다.

센서를 더 달지 않고 소프트웨어만으로 풀어야 했습니다. 앵커 고정, 크기로 거리
추정, 팔 길이 제약을 차례로 시도했고, 마지막에는 **주변 배경을 흐리게 만들어
인식 모델이 다른 사람을 아예 보지 못하게** 하는 데까지 갔습니다. 다섯 단계를
거치면서 접근을 계속 바꿨습니다. 그와 별개로 일반 카메라로 실시간 깊이를
추정하는 사이드 프로젝트(MiDaS)도 만들어, 근본적인 대안이 되는지까지 확인했습니다.

실사용 수준까지 해결했고, 그 과정과 대안을 **회사 보고서로 정리해 제출**했습니다.

### 2. 측정하지 않으면 알 수 없다 — 두 번의 성능 오판

화면이 자꾸 끊겼습니다. *"다른 프로그램이 CPU를 쓸 때만 느려진다"* 는 그럴듯한
가설을 세우고 거기에 맞춰 최적화했는데, **해결되지 않았습니다.**

가설 자체를 의심하고 지연 시간을 항목별로 측정했습니다. 그랬더니
*"다른 스레드가 놀고 있어도 **항상** 15~16 ms가 걸린다"* 는, 처음 생각과 전혀
다른 모양이 나왔습니다. 추적해 보니 **윈도우 기본 타이머의 최소 단위(15.6 ms)가
병목**이었습니다. 대기 방식을 바꿔서 해결했습니다. 같은 방법으로
*"해상도를 낮추면 빨라진다"* 던 이전 결정도 다시 측정했더니 **오히려 손해**였습니다.
줄이는 데 1.24 ms가 들고, 줄여서 버는 시간은 1.10 ms였습니다.

19.8 ms → **10.4 ms**. 그 뒤로는 어떤 최적화든 적용 전후를 반드시 측정합니다.

### 3. 어림값 대신 측정 도구를 만들어 해결

커서가 좌우로 움직일 때 포물선처럼 휘었습니다. 어림값으로 두 번 고쳐 봤는데
**두 번 다 더 나빠졌습니다.**

세 번째에는 추측을 그만두고 곡률을 실제로 측정하는 도구(`measure_arc.py`)를
만들어 **2차 회귀분석**으로 계수를 뽑았습니다. 그 과정에서 **보정식이 화면 끝을
넘어가면 발산하는 진짜 버그**가 나왔습니다. 클램프하기 전 값을 제곱해서 쓰고
있었습니다.

근본 원인을 고치고 **회귀 테스트를 남겨** 같은 버그가 다시 나지 않게 했습니다.
(8월 말 커서 계산을 상대 회전 매핑으로 바꾸면서 이 곡률 보정은 아예 필요 없어졌습니다.)

</details>

<details>
<summary><b>적용 기술의 출처 — 펼쳐보기</b></summary>

<br>

논문과 표준을 인용해서 적용하고, 코드 주석과 문서에 출처를 남겼습니다.

| 기법 | 출처 | 어디에 썼나 |
|---|---|---|
| **1€ Filter** | Casiez, Roussel, Vogel — *ACM CHI 2012* | 커서 떨림 제거 (속도 적응형) |
| **CLAHE** | Zuiderveld — *Graphics Gems IV, 1994* | 저조도 환경 인식률 개선 |
| **ISO 9241-411:2012** | 국제 표준 | 포인팅 장치 처리량 측정 |
| **중앙값 캘리브레이션** | 로버스트 통계 기본 기법 | 눈 깜빡임 등 이상치 제거 |
| **히스테리시스 + 쿨다운** | 제어·신호처리 기본 기법 | 입 벌림·눈 감김 판정 오발 방지 |
| **MiDaS** | Ranftl et al. — Intel ISL | 단안 깊이 추정 (대안 검증용) |

</details>

## 대표 프로젝트 2. TurtleBot3 자율주행 로봇

> SW 파일럿 로보틱스 1팀 · `2026.08` · `Ubuntu 22.04 / ROS 2 Humble / Jetson Orin Nano`
> [폴더 바로가기](2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/)

TurtleBot3를 **네 가지 방식으로 조종**할 수 있게 하고, 지도를 만들어 **스스로
순찰**하게 했습니다. 기계 소리를 듣고 이상이 있으면 LED로 알립니다.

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
    SVM --> LED["OpenCR LED<br/>정상/이상 알림"]
    BOT --> SAFE["안전 로직<br/>장애물 → 정지 → 후진 → 재개"]
```

<p align="center"><img src="2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/assets/patrol_map.png" width="360" alt="SLAM 지도와 순찰 경로"><br>
<sub>SLAM으로 만든 연습장 지도 위에 순찰 코드의 A→B→C→D 좌표를 그린 것</sub></p>

| 기능 | 구현 내용 |
|---|---|
| **손 제스처 조종** | 웹캠 → MediaPipe → 손가락 개수 명령(기본) 또는 D-pad 방향 → `/cmd_vel` 발행 |
| **자이로 장갑** | ESP32 + MPU6050 펌웨어를 직접 작성하고, Wi-Fi로 기울기를 전송합니다 |
| **다중 입력 조정** | 여러 조종 입력 중 하나만 로봇에 전달하는 mux 노드를 설계했습니다 |
| **자율 순찰** | SLAM으로 공장 지도를 만들고 Nav2로 A→B→C→D→A 웨이포인트를 순찰합니다 |
| **안전 로직** | 자율주행 중 장애물을 감지하면 정지 → 후진 → 재개하는 상태 머신 |
| **소리 이상감지** | USB 마이크로 기어박스 소리를 듣고 SVM 모델로 이상을 판정해 LED로 알립니다 |
| **로봇팔 연동** | SO-101 6축 로봇팔을 사람 팔 동작으로 원격조종합니다 |

로봇이 없어도 검증되게 만든 부분이 있습니다. 손 모양 판별, D-pad 매핑, mux 로직,
웨이포인트 도착 판정, LED 상태 머신을 GPIO 접근부와 떼어 놓아서 단위 테스트로
확인합니다.

## 더 보기

<div align="center">

| [**2026년**](2026/) | [**2025년**](2025/) | [**2024년**](2024/) | [**2021년**](2021/) | [**개인 프로젝트**](개인%20프로젝트/) |
|:-:|:-:|:-:|:-:|:-:|
| 학부연구생 · 인턴<br>로보틱스 · 캡스톤 · 대회 | 라즈베리파이 선별<br>웹 로봇제어 · XAMPP | 임베디드 리눅스<br>ASP DB 연동 | Express<br>블로그 | 고클린<br>외부코드 |

</div>

### 저장소 안내

설치하면 다시 생기는 파일(가상환경, `node_modules`, 빌드 산출물, 내려받은 모델
가중치)은 넣지 않았습니다. 용량만 커지고 기기마다 어차피 새로 만들어야 하기
때문입니다. 각 프로젝트의 `requirements.txt`로 복원됩니다. 무엇이 빠져 있고
어떻게 되살리는지는 **[실행 가이드](실행_가이드.md)** 에 표로 정리해 뒀습니다.

ROS 2 표준 패키지(`turtlebot3`, `DynamixelSDK` 등)와 `lerobot`은 ROBOTIS와
HuggingFace의 공식 오픈소스입니다. 실행에 필요해서 같이 보관한 것이고, 제가
직접 쓴 부분은 각 폴더 README에 따로 표시해 뒀습니다.

## 연락처

<table>
<tr><td><b>이름</b></td><td>이지용 (Jiyong Lee) · 계명대학교 컴퓨터공학전공</td></tr>
<tr><td><b>이메일</b></td><td><a href="mailto:yeez0612@naver.com">yeez0612@naver.com</a></td></tr>
<tr><td><b>전화</b></td><td>010-4803-0454</td></tr>
<tr><td><b>GitHub</b></td><td><a href="https://github.com/kakabab12">@kakabab12</a> · 연구 기록 <a href="https://github.com/kakabab12/LAB-1309">LAB-1309</a></td></tr>
</table>
