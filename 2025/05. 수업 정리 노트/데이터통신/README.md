<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2505_5_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2505_5_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2505_5_dark.svg">
  <img src="../../../assets/readme/2505_5_light.svg" width="100%" alt="데이터통신. 네트워크 계층, 링크 계층, 무선">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2025년</a> / <a href="../README.md">05 수업 정리 노트</a> / <b>데이터통신</b><br>
이전: <a href="../컴퓨터%20네트워크/README.md">컴퓨터 네트워크</a> &nbsp;·&nbsp; 다음: <a href="../실감응용인공지능/README.md">실감응용인공지능</a></sub></p>

<!-- readme-header:end -->

주소를 찾아가는 길 고르기부터 랜과 와이파이까지 다루었습니다.

## 주차별 정리

| 주차 | 제목 | 한 줄 요약 | 자료 |
|:-:|---|---|---|
| 1 | [네트워크 계층의 두 평면과 라우터](01주차.%20네트워크%20계층의%20두%20평면과%20라우터.md) | 라우터 하나가 들어온 패킷을 어느 문으로 내보낼지 정하는 일입니다. | Chapter 4 Network Layer: Data Plane |
| 2 | [큐와 스케줄링](02주차.%20큐와%20스케줄링.md) | 나가는 문 앞에 줄이 생기면, 누구를 먼저 보내고 누구를 버릴지 정합니다. | Chapter 4 Network Layer: Data Plane |
| 3 | [IP 주소와 서브넷](03주차.%20IP%20주소와%20서브넷.md) | 주소의 앞부분은 동네, 뒷부분은 집입니다. 어디까지가 동네인지는 빗금 뒤의 숫자가 말합니다. | Chapter 4 Network Layer: Data Plane |
| 4 | [NAT, IPv6, 맞춤 처리](04주차.%20NAT,%20IPv6,%20맞춤%20처리.md) | 모자란 주소를 나누어 쓰고, 새 주소로 옮겨 가고, 라우터에게 더 많은 일을 시킵니다. | Chapter 4 Network Layer: Data Plane |
| 5 | [링크 상태 라우팅](05주차.%20링크%20상태%20라우팅.md) | 지도 전체를 알고 있을 때 가장 싼 길을 찾습니다. | Chapter 5 Network Layer: Control Plane |
| 6 | [거리 벡터 라우팅](06주차.%20거리%20벡터%20라우팅.md) | 이웃의 말만 듣고도 모두가 가장 싼 길을 알게 됩니다. | Chapter 5 Network Layer: Control Plane |
| 7 | [OSPF와 BGP](07주차.%20OSPF와%20BGP.md) | 안에서는 빠른 길을, 밖에서는 이해관계에 맞는 길을 고릅니다. | Chapter 5 Network Layer: Control Plane |
| 8 | - | 중간고사 주간입니다. | - |
| 9 | [SDN과 망 관리](09주차.%20SDN과%20망%20관리.md) | 길 고르기를 가운데로 모으고, 망이 건강한지 계속 물어봅니다. | Chapter 5 Network Layer: Control Plane |
| 10 | [링크 계층과 오류 검출](10주차.%20링크%20계층과%20오류%20검출.md) | 바로 옆 기기까지 프레임을 옮기고, 도중에 깨졌는지 확인합니다. | Chapter 6 Link Layer and LANs |
| 11 | [여럿이 한 선 쓰기](11주차.%20여럿이%20한%20선%20쓰기.md) | 한 방에 여러 사람이 있을 때 말하는 차례를 정하는 방법입니다. | Chapter 6 Link Layer and LANs |
| 12 | [주소, 이더넷, 스위치](12주차.%20주소,%20이더넷,%20스위치.md) | 같은 건물 안에서는 MAC 주소로 찾아갑니다. | Chapter 6 Link Layer and LANs |
| 13 | [VLAN, MPLS, 데이터센터](13주차.%20VLAN,%20MPLS,%20데이터센터.md) | 선은 그대로 두고 나누고, 이름표로 빨리 넘기고, 수만 대를 잇습니다. | Chapter 6 Link Layer and LANs |
| 14 | [무선랜과 블루투스](14주차.%20무선랜과%20블루투스.md) | 무선은 약해지고, 섞이고, 서로 못 듣는 일이 생깁니다. | Chapter 7 Wireless and Mobile Networks |
| 15 | [이동통신과 이동성](15주차.%20이동통신과%20이동성.md) | 달리는 차 안에서도 통화가 이어지는 까닭입니다. | Chapter 7 Wireless and Mobile Networks |

## 알아 둘 점

- 네 장의 자료를 학기 첫 주에 한꺼번에 받아서, 강의 자료에 주차가 적혀 있지 않아 배운 순서대로 나누었습니다. 실제 수업 주차와 다를 수 있습니다.
- 정리 글은 강의 자료를 옮긴 것이 아니라, 다룬 범위만 보고 AI 도구의 도움을 받아 새로 쓴 것입니다. 예제와 그림도 새로 만들었습니다. 수업에서 쓴 책: Kurose, Ross 『Computer Networking: A Top-Down Approach』 8판
- 파이썬과 C 예제는 모두 돌려 보고 적힌 결과와 같은지 확인했습니다.
