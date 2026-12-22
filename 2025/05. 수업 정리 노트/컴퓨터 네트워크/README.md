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

인터넷이 데이터를 나누어 보내고, 잃어버리면 다시 보내는 방법입니다.

| 차례 | 제목 | 한 줄 요약 |
|:-:|---|---|
| 1장 | [인터넷의 구조와 지연](01.%20인터넷의%20구조와%20지연.md) | 인터넷은 네트워크들의 네트워크이고, 데이터는 잘게 나뉜 패킷으로 건너갑니다. |
| 2장 | [응용 계층](02.%20응용%20계층.md) | 응용 프로그램은 소켓이라는 문으로 데이터를 내보내고, 그 뒤의 일은 전송 계층에 맡깁니다. |
| 3장 | [전송 계층과 신뢰성](03.%20전송%20계층과%20신뢰성.md) | 잃어버리고 뒤섞이는 망 위에서 빠짐없이 순서대로 보내는 방법을 한 단계씩 쌓아 갑니다. |
| 4장 | [TCP와 혼잡 제어](04.%20TCP와%20혼잡%20제어.md) | 흐름 제어는 받는 사람을, 혼잡 제어는 길을 배려하는 것입니다. |
| 5장 | [네트워크 보안](05.%20네트워크%20보안.md) | 암호는 내용을 감추고, 해시와 서명은 내용이 바뀌지 않았고 누가 보냈는지를 증명합니다. |

## 알아 둘 점
- 강의 자료에 주차가 적혀 있지 않아, 배운 순서(장)대로 나누었습니다.
- 강의 자료를 옮긴 것이 아니라 다룬 범위만 보고 새로 쓴 글입니다. 예제와 그림도 새로 만들었습니다. 수업에서 쓴 책: Kurose, Ross 『Computer Networking: A Top-Down Approach』 8판
