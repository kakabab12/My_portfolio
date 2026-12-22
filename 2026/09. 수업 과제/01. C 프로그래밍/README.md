<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2609_1_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2609_1_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2609_1_dark.svg">
  <img src="../../../assets/readme/2609_1_light.svg" width="100%" alt="C 프로그래밍. 함수, 배열, 구조체, 파일 프로그램 아홉 개입니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2026년</a> / <a href="../README.md">09 수업 과제</a> / <b>C 프로그래밍</b><br>
다음: <a href="../02.%20운영체제%20-%20RW%20Lock/README.md">Mutex 와 RW Lock 비교</a></sub></p>

<!-- readme-header:end -->

함수 나누기, 배열과 문자열, 구조체, 파일 순서로 푼 과제입니다. 아홉 개 모두 `gcc -Wall`로 컴파일하고 입력을 넣어 실행해 보았습니다.

| 파일 | 하는 일 | 쓴 것 |
|---|---|---|
| [01_score_functions.c](01_score_functions.c) | 다섯 명의 점수로 총점, 평균, 최고, 최저, 합격자 수 | 일곱 가지 일을 함수 하나씩으로 |
| [02_stock_manager.c](02_stock_manager.c) | 화장품 세 가지의 입고, 출고, 재고 | 배열을 함수에 넘기기, 메뉴 반복 |
| [03_letter_count.c](03_letter_count.c) | 단어에 나온 알파벳의 개수 | `'a'`를 빼서 배열 칸 번호로 |
| [04_student_search.c](04_student_search.c) | 이름으로 점수 찾기 | 2차원 문자 배열, `strcmp`, `atoi` |
| [05_file_type_count.c](05_file_type_count.c) | 파일 이름을 종류별로 세기 | `strrchr`로 마지막 점 찾기 |
| [06_file_info_struct.c](06_file_info_struct.c) | 05에 크기를 더해 구조체로 | `struct` 배열 |
| [07_student_struct.c](07_student_struct.c) | 학번으로 학생 찾기 | 반복문이 끝난 뒤의 `i`로 찾았는지 판단 |
| [08_file_size.c](08_file_size.c) | 파일의 크기 | `fseek`로 끝에 가서 `ftell` |
| [09_read_at_position.c](09_read_at_position.c) | 원하는 위치의 글자 하나 | `fseek`, `fgetc` |

```
$ printf '5\na.jpg b.txt c.mp3 d.tar.gz e\n' | ./05_file_type_count
IMAGE: 1
DOCUMENT: 1
AUDIO: 1
OTHER: 2
```

## 다시 보며 찾은 것
- `scanf("%s", ...)`는 배열보다 긴 글자가 들어오면 넘칩니다. `%49s`처럼 길이를 적어야 합니다.
- 02는 제품 번호에 1~3이 아닌 수를 넣으면 배열 밖을 건드립니다. 범위를 먼저 검사해야 합니다.
- 08은 글자 모드(`"r"`)로 열어서, 윈도우에서는 `"rb"`로 여는 편이 안전합니다.
