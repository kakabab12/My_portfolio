<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2505_4_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2505_4_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2505_4_dark.svg">
  <img src="../../../assets/readme/2505_4_light.svg" width="100%" alt="컴퓨터 네트워크. 응용 계층, 전송 계층, 보안">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2025년</a> / <a href="../README.md">05 수업 정리 노트</a> / <b>컴퓨터 네트워크</b><br>
이전: <a href="../소프트웨어공학/README.md">소프트웨어공학</a> &nbsp;·&nbsp; 다음: <a href="../데이터통신/README.md">데이터통신</a></sub></p>

<!-- readme-header:end -->

인터넷이 데이터를 나누어 보내고, 잃어버리면 다시 보내고, 안전하게 지키는 방법을 다루었습니다.

## 같은 내용을 쓴 프로젝트

- [TurtleBot3 자율주행 로봇(2026)](../../../2026/02.%20SW파일럿%20-%20TurtleBot3%20자율주행%20로봇/): 손에 낀 장갑의 기울기를 와이파이 UDP로 1초에 20번 보내 로봇을 움직였습니다
- [웹 로봇제어 UI(2025)](../../../2025/02.%20SW파일럿%20-%20웹%20로봇제어%20UI/): 브라우저에서 웹소켓으로 로봇에 목표 좌표를 보냈습니다

## 주차별 정리

| 주차 | 제목 | 한 줄 요약 | 자료 |
|:-:|---|---|---|
| 1 | [인터넷과 접속망](01주차.%20인터넷과%20접속망.md) | 인터넷은 네트워크들의 네트워크이고, 정해진 약속(프로토콜)대로 말을 주고받습니다. | Chapter 1 Introduction |
| 2 | [네트워크 코어](02주차.%20네트워크%20코어.md) | 중심부의 라우터는 두 가지 일을 합니다. 길을 정하고, 넘깁니다. | Chapter 1 Introduction |
| 3 | [지연, 처리율, 계층](03주차.%20지연,%20처리율,%20계층.md) | 늦어지는 까닭을 네 가지로 나누면, 무엇을 고쳐야 하는지 보입니다. | Chapter 1 Introduction |
| 4 | [응용 계층과 HTTP](04주차.%20응용%20계층과%20HTTP.md) | 응용 프로그램은 소켓이라는 문으로 데이터를 내보내고, 그 뒤의 일은 전송 계층에 맡깁니다. | Chapter 2 Application Layer |
| 5 | [쿠키, 캐시, HTTP/2, 메일](05주차.%20쿠키,%20캐시,%20HTTP%202,%20메일.md) | 기억하지 않는 프로토콜 위에 기억을 얹고, 가까이에 두어 빠르게 합니다. | Chapter 2 Application Layer |
| 6 | [DNS](06주차.%20DNS.md) | 이름을 주소로 바꾸는 전화번호부를 전 세계가 나누어 들고 있습니다. | Chapter 2 Application Layer |
| 7 | [P2P, 영상, 소켓](07주차.%20P2P,%20영상,%20소켓.md) | 받는 사람이 나누어 주기도 하면, 사람이 늘어도 느려지지 않습니다. | Chapter 2 Application Layer |
| 8 | - | 중간고사 주간입니다. | - |
| 9 | [다중화와 UDP](09주차.%20다중화와%20UDP.md) | 네트워크 계층은 집까지, 전송 계층은 집 안의 사람까지 데려다줍니다. | Chapter 3 Transport Layer |
| 10 | [믿을 수 있게 보내기](10주차.%20믿을%20수%20있게%20보내기.md) | 잃어버리고 뒤섞이는 망 위에서 빠짐없이 순서대로 보내는 방법을 한 단계씩 쌓아 갑니다. | Chapter 3 Transport Layer |
| 11 | [TCP](11주차.%20TCP.md) | TCP는 바이트마다 번호를 붙이고, 받는 쪽의 사정에 맞추어 보냅니다. | Chapter 3 Transport Layer |
| 12 | [혼잡 제어와 QUIC](12주차.%20혼잡%20제어와%20QUIC.md) | 흐름 제어는 받는 사람을, 혼잡 제어는 길을 배려하는 것입니다. | Chapter 3 Transport Layer |
| 13 | [암호의 원리](13주차.%20암호의%20원리.md) | 암호는 내용을 감추고, 열쇠를 어떻게 나누느냐가 가장 어려운 문제입니다. | Chapter 8 Security |
| 14 | [인증, 서명, TLS](14주차.%20인증,%20서명,%20TLS.md) | 해시와 서명은 내용이 바뀌지 않았고 누가 보냈는지를 증명합니다. | Chapter 8 Security |
| 15 | [IPsec, 무선 보안, 방화벽](15주차.%20IPsec,%20무선%20보안,%20방화벽.md) | 층마다 지키는 것이 다르고, 마지막에는 문 앞에서 걸러 냅니다. | Chapter 8 Security |

## 알아 둘 점

- 강의 자료에 주차가 적혀 있지 않아 배운 순서대로 나누었습니다. 실제 수업 주차와 다를 수 있습니다.
- 정리 글은 강의 자료를 옮긴 것이 아니라, 다룬 범위만 보고 AI 도구의 도움을 받아 새로 쓴 것입니다. 예제와 그림도 새로 만들었습니다. 수업에서 쓴 책: Kurose, Ross 『Computer Networking: A Top-Down Approach』 8판
- 파이썬과 C 예제는 모두 돌려 보고 적힌 결과와 같은지 확인했습니다.
