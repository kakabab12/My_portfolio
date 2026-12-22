#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>

// 1. 문자열 길이 구하기 함수
int getLength(char str[]) {
    int len = 0;
    while (str[len] != '\0') {
        len++;
    }
    return len;
}

// 2. 대문자를 소문자로 바꾸는 함수
void toLower(char str[]) {
    for (int i = 0; str[i] != '\0'; i++) {
        if (str[i] >= 'A' && str[i] <= 'Z') {
            str[i] += 32;
        }
    }
}

// 3. 알파벳 빈도수를 세는 함수
void countAlphabet(char str[], int count[]) {
    for (int i = 0; str[i] != '\0'; i++) {
        if (str[i] >= 'a' && str[i] <= 'z') {
            count[str[i] - 'a']++;
        }
    }
}

// 4. 결과를 출력하는 함수
void printAlphabetCount(int count[]) {
    for (int i = 0; i < 26; i++) {
        if (count[i] > 0) {
            printf("%c %d\n", i + 'a', count[i]);
        }
    }
}

int main() {
    char str[100];
    int count[26] = { 0 }; // 0으로 초기화 안 하면 쓰레기 값 나옴!
    int len;

    // 입력 받기
    if (scanf("%s", str) != 1) return 0;

    // [함수 호출 세트]
    len = getLength(str);        // 길이 측정
    toLower(str);               // 소문자 변환
    countAlphabet(str, count);   // 빈도 측정
    printAlphabetCount(count);   // 결과 출력

    return 0;
}