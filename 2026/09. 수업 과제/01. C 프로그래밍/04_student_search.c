#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    int n, i;
    char names[5][20];       // 조건 2: 2차원 문자열 배열
    char score_str[10];      // 조건 3: 점수를 문자열로 받을 배열
    int scores[5];
    char search_name[20];

    // 1. 학생 수 입력
    printf("? ");
    scanf("%d", &n);

    // 조건 1: 최대 5명 예외 처리
    if (n > 5) {
        n = 5;
    }

    // 2. 이름과 점수 입력
    for (i = 0; i < n; i++) {
        scanf("%s %s", names[i], score_str);
        // 조건 3: atoi를 이용해 정수로 변환
        scores[i] = atoi(score_str);
    }

    printf("학생과 점수 입력완료\n\n");

    // 3. 검색할 학생 이름 입력
    printf("원하는 학생 정보는? ");
    scanf("%s", search_name);

    // 4. 학생 검색 (조건 4: strcmp로 비교)
    for (i = 0; i < n; i++) {
        if (strcmp(names[i], search_name) == 0) {
            break;
        }
    }

    // 5. 결과 출력 (조건 5, 조건 6)
    if (i < n) {
        printf("점수: %d\n", scores[i]);
        if (scores[i] >= 60) {
            printf("결과: PASS\n");
        }
        else {
            printf("결과: FAIL\n");
        }
    }
    else {
        printf("NOT FOUND\n");
    }

    return 0;
}