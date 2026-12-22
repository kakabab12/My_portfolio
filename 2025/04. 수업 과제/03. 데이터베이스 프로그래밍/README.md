<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_3_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2504_3_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_3_dark.svg">
  <img src="../../../assets/readme/2504_3_light.svg" width="100%" alt="데이터베이스 프로그래밍. 저장 프로시저로 규칙을 지키고 파이썬에서 불러 씁니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2025년</a> / <a href="../README.md">04 수업 과제</a> / <b>데이터베이스 프로그래밍</b><br>
이전: <a href="../01.%20데이터베이스%20-%20항공권%20예약%20ERD/README.md">항공권 예약 ERD</a> &nbsp;·&nbsp; 다음: <a href="../04.%20실감응용인공지능%20-%20CIFAR-10/README.md">CIFAR-10 사진 분류</a></sub></p>

<!-- readme-header:end -->

MySQL 안에서 규칙을 지키게 하는 연습과, 파이썬에서 불러 쓰는 연습입니다.

| 파일 | 내용 |
|---|---|
| [01_clean_then_constrain.sql](01_clean_then_constrain.sql) | 번호가 겹치고, 값이 음수이고, 없는 손님을 가리키는 자료를 고친 다음 제약조건을 겁니다 |
| [02_review.sql](02_review.sql) | 점수를 등급으로 바꾸는 함수, 네 가지를 검사하고 넣는 프로시저, 고치기 전 값을 이력에 남기는 프로시저 |
| [03_survey.sql](03_survey.sql) | 같은 사람이 같은 문항에 하루 한 번만 답하게 하는 프로시저 |
| [04_score_manager.py](04_score_manager.py) | 학생 점수를 저장, 삭제, 조회하는 메뉴 프로그램 |
| [05_review_report.py](05_review_report.py) | 리뷰가 없는 상품까지 평균과 등급을 보여 주는 보고서 |

## 배운 점
- **자료를 먼저 고치고 제약을 겁니다.** 순서를 바꾸면 `ALTER TABLE`이 실패합니다.
- **부모부터 지웁니다.** 없는 손님의 주문을 지운 다음에야 그 주문의 상품도 걸러집니다.
- **값은 `%s` 자리에 따로 넘깁니다.** 문자열로 이어 붙이면 SQL 주입에 뚫립니다.
- `JOIN`이면 리뷰가 없는 상품이 사라지므로 `LEFT JOIN`을 씁니다.

## 알아 둘 점
- 제출한 과제를 정리한 것입니다. 표본 자료는 새로 만들었고, 비밀번호는 환경 변수로 받게 바꾸었습니다.
- 정리한 뒤 `01`의 자료 고치기와 `04`의 저장·삭제·조회는 SQLite로 옮겨 확인했습니다. 저장 프로시저는 MySQL에서만 돌아서, 정리한 뒤 다시 실행해 보지 않았습니다.
- 같은 사람이 동시에 두 번 누르면 `SELECT`로 확인하는 방식은 둘 다 통과할 수 있습니다. 실제 서비스라면 `UNIQUE (question_id, user_name, answered_at)`도 함께 겁니다.
