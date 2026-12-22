<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2403_2_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2403_2_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2403_2_dark.svg">
  <img src="../../../assets/readme/2403_2_light.svg" width="100%" alt="관계를 표로 바꾸기. 말로 적힌 상황을 개체, 관계, 표로 옮겼습니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2024년</a> / <a href="../README.md">03 수업 과제</a> / <b>관계를 표로 바꾸기</b><br>
이전: <a href="../01.%20소프트웨어%20사고%20-%20순서도/README.md">순서도로 만든 프로그램</a></sub></p>

<!-- readme-header:end -->

말로 적힌 상황을 개체와 관계로 나누고, Access에서 표와 기본키, 외래키로 만든 과제입니다. 만들었던 세 가지 구조를 그림으로 다시 옮겼습니다.

## 1. 프로젝트와 직원 (1:N)
직원 한 사람이 여러 프로젝트를 맡습니다. N쪽인 프로젝트에 직원ID를 외래키로 둡니다.
```mermaid
erDiagram
    EMPLOYEE ||--o{ PROJECT : "맡는다"
    EMPLOYEE { int 직원ID PK
               string 이름
               string 주소
               date 생년월일 }
    PROJECT { int 프로젝트ID PK
              string 프로젝트이름
              date 시작날짜
              int 직원ID FK }
```

## 2. 의사와 환자 (N:M)
의사 한 명이 여러 환자를 보고, 환자 한 명도 여러 의사를 만납니다. 두 표만으로는 담을 수 없어서 가운데에 진료내역을 둡니다.
```mermaid
erDiagram
    DOCTOR ||--o{ VISIT : "진료한다"
    PATIENT ||--o{ VISIT : "진료받는다"
    DOCTOR { int 의사ID PK
             string 전문분야 }
    PATIENT { int 환자ID PK
              string 환자이름 }
    VISIT { int 환자ID PK, FK
            int 의사ID PK, FK
            date 날짜
            time 시간
            string 결과 }
```
다시 보니 기본키가 (환자ID, 의사ID)뿐이면 같은 의사에게 두 번 진료받은 기록을 담지 못합니다. 날짜와 시간까지 키에 넣거나 진료 번호를 따로 두어야 합니다.

## 3. 부동산 중개
직원은 영업소에 할당되고, 영업소는 부동산을 공시하고, 부동산에는 소유자가 여럿일 수 있습니다. N:M 관계 셋을 각각 표로 풀었습니다.
```mermaid
erDiagram
    STAFF ||--o{ ASSIGN : ""
    OFFICE ||--o{ ASSIGN : ""
    OFFICE ||--o{ LISTING : ""
    PROPERTY ||--o{ LISTING : ""
    PROPERTY ||--o{ OWNERSHIP : ""
    OWNER ||--o{ OWNERSHIP : ""
    STAFF { int 직원ID PK
            string 직원이름 }
    OFFICE { int 영업소번호 PK
             string 위치 }
    PROPERTY { int 부동산ID PK
               string 주소
               string 도시
               string 우편번호 }
    OWNER { int 소유자ID PK
            string 소유자이름 }
    ASSIGN { int 영업소번호 PK, FK
             int 직원ID PK, FK }
    LISTING { int 부동산ID PK, FK
              int 영업소번호 PK, FK }
    OWNERSHIP { int 부동산ID PK, FK
                int 소유자ID PK, FK }
```
제출한 그림에서는 할당의 기본키가 영업소번호뿐이었습니다. 그러면 영업소마다 직원이 한 명밖에 못 들어가므로, 여기에서는 (영업소번호, 직원ID)로 바로잡았습니다.
