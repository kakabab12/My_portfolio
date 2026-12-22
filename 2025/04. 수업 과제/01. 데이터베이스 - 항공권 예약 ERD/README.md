<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_1_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2504_1_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_1_dark.svg">
  <img src="../../../assets/readme/2504_1_light.svg" width="100%" alt="항공권 예약 ERD. 회원이 비행기 좌석을 예약하는 상황을 그렸습니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2025년</a> / <a href="../README.md">04 수업 과제</a> / <b>항공권 예약 ERD</b><br>
다음: <a href="../03.%20데이터베이스%20프로그래밍/README.md">데이터베이스 프로그래밍</a></sub></p>

<!-- readme-header:end -->

회원이 비행기의 좌석을 예약하는 상황을 개체와 관계로 그린 과제입니다. 손으로 그린 원본과, 같은 내용을 다시 옮긴 그림입니다.

![손으로 그린 ERD](ERD_손그림.png)

```mermaid
erDiagram
    MEMBER ||--o{ CREDIT_CARD : "가지다"
    MEMBER ||--o| SEAT : "예약하다"
    AIRPLANE ||--|{ SEAT : "존재하다"
    MEMBER { string 회원아이디 PK
             string 비밀번호
             string 성명 }
    CREDIT_CARD { string 신용카드번호 PK
                  date 유효기간 }
    SEAT { string 좌석번호 PK
           string 등급정보 }
    AIRPLANE { string 비행기번호 PK
               date 출발날짜
               time 출발시간 }
```

## 고민한 점
- **신용카드**: 처음에는 회원의 다중값 속성으로 그렸다가, 카드마다 번호와 유효기간이 있어서 회원에 딸린 약한 개체로 바꾸었습니다. 손그림에는 두 방식이 함께 남아 있습니다.
- **좌석**: 좌석번호는 비행기마다 겹칩니다. 그래서 비행기번호와 함께 보아야 하나로 정해집니다. 처음 그림에서는 약한 개체로 그렸는데, 다시 보니 그쪽이 맞습니다.

## 다시 보며 찾은 것
- 예약을 1:1로 두면 한 회원이 좌석을 하나만 잡을 수 있습니다. 가족의 표를 함께 사려면 1:N이어야 합니다.
- 비행기번호 하나에 출발날짜가 하나뿐이라 매일 뜨는 노선을 담지 못합니다. `비행기`와 `운항`을 나누는 편이 좋습니다.
- 예약한 날짜와 결제 상태를 담으려면 `예약`을 관계가 아니라 개체로 만들어야 합니다.
