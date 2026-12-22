#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>

// 1. 점수 입력 함수
void inputScores(int score[], int size) {
    for (int i = 0; i < size; i++) {
        printf("%d번 학생 점수: ", i + 1);
        scanf("%d", &score[i]);
    }
}

// 2. 총합 계산 함수
int getSum(int score[], int size) {
    int s = 0;
    for (int i = 0; i < size; i++) {
        s += score[i];
    }
    return s;
}

// 3. 평균 계산 함수
double getAverage(int sum, int size) {
    return (double)sum / size;
}

// 4. 최고점 계산 함수
int getMax(int score[], int size) {
    int max = score[0];
    for (int i = 1; i < size; i++) {
        if (score[i] > max) max = score[i];
    }
    return max;
}

// 5. 최저점 계산 함수
int getMin(int score[], int size) {
    int min = score[0];
    for (int i = 1; i < size; i++) {
        if (score[i] < min) min = score[i];
    }
    return min;
}

// 6. 합격자 수 계산 함수
int countPass(int score[], int size) {
    int p = 0;
    for (int i = 0; i < size; i++) {
        if (score[i] >= 60) p++;
    }
    return p;
}

// 7. 결과 출력 함수
void printResult(int sum, double avg, int max, int min, int pass) {
    printf("\n--- 결과 ---\n");
    printf("총점: %d\n", sum);
    printf("평균: %.1f\n", avg);
    printf("최고점: %d\n", max);
    printf("최저점: %d\n", min);
    printf("합격자 수: %d\n", pass);
}

int main() {
    int score[5];
    int size = 5;
    int sum, max, min, pass;
    double avg;

    // 분리된 함수들을 순서대로 호출만 함!
    inputScores(score, size);

    sum = getSum(score, size);
    avg = getAverage(sum, size);
    max = getMax(score, size);
    min = getMin(score, size);
    pass = countPass(score, size);

    printResult(sum, avg, max, min, pass);

    return 0;
}