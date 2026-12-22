<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2609_2_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2609_2_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2609_2_dark.svg">
  <img src="../../../assets/readme/2609_2_light.svg" width="100%" alt="Mutex 와 RW Lock 비교. 읽기가 많을 때 잠금 방식에 따라 얼마나 빨라지는지 쟀습니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2026년</a> / <a href="../README.md">09 수업 과제</a> / <b>Mutex 와 RW Lock 비교</b><br>
이전: <a href="../01.%20C%20프로그래밍/README.md">C 프로그래밍</a> &nbsp;·&nbsp; 다음: <a href="../03.%20운영체제%20-%20멀티스레드/README.md">멀티스레드로 1억 칸 더하기</a></sub></p>

<!-- readme-header:end -->

읽는 사람이 많고 고치는 사람은 드문 자료(실시간 교통 정보)를 가정하고, 두 가지 잠금의 속도를 잰 과제입니다.

| | Mutex | RW Lock |
|---|---|---|
| 읽기와 읽기 | 한 명씩 | **함께** |
| 읽기와 쓰기 | 한 명씩 | 한쪽만 |
| 쓰기와 쓰기 | 한 명씩 | 한 명씩 |

읽는 스레드 20개가 10만 번씩, 쓰는 스레드 2개가 100번씩 들어갑니다. 코드: [rwlock_compare.c](rwlock_compare.c)

## 결과
| 잰 곳 | Mutex | RW Lock | 차이 |
|---|--:|--:|--:|
| 제출할 때(내 노트북) | 2.87초 | 0.24초 | **11.9배** |
| 2026년 12월에 다시(4코어 i7-7700K, 다른 작업 중) | 2.06초 | 0.36초 | **5.7배** |

같은 코드인데 배수가 다릅니다. RW Lock은 여러 코어가 동시에 읽어서 빨라지므로 **코어 수와 그때 놀고 있는 코어**에 따라 이득이 달라집니다. 그래서 "RW Lock은 12배 빠르다"가 아니라 "이 컴퓨터, 이 비율에서 12배였다"가 맞는 말입니다.

## 언제 쓰면 안 되나
- 잠근 채 하는 일이 아주 짧으면 RW Lock 자체의 비용이 더 커질 수 있습니다. 이 실험은 일부러 500번 헛도는 일을 넣어 길게 만들었습니다.
- 쓰기가 잦으면 Mutex와 다를 것이 없습니다.
- 읽는 쪽이 끊이지 않으면 쓰는 쪽이 계속 밀릴 수 있습니다.

제출한 코드는 화면 사진으로만 남아 있어 보고 다시 입력했고, 되풀이되던 시간 재기 부분을 함수 하나로 묶었습니다.
