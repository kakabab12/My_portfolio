#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <string.h>

int main() {
    int n;
    char files[50][50]; // 조건 1: 파일명을 저장할 2차원 문자열 배열

    // 카운트 변수 초기화
    int count_img = 0;
    int count_doc = 0;
    int count_aud = 0;
    int count_oth = 0;

    // 1. 파일 개수 입력
    printf("? ");
    scanf("%d", &n);

    // 2. 파일명 입력
    for (int i = 0; i < n; i++) {
        scanf("%s", files[i]);
    }

    printf("\n"); // 실행 예시의 공백 줄 맞추기

    // 3. 파일 확장자 검사 및 분류
    for (int i = 0; i < n; i++) {
        // 조건 2: strrchr를 이용해 마지막 '.' 위치 찾기
        char* ext = strrchr(files[i], '.');

        if (ext != NULL) {
            ext++; // '.' 다음 글자(순수 확장자)를 가리키도록 포인터 1칸 이동

            // 조건 3: strcmp를 이용하여 확장자 비교
            if (strcmp(ext, "jpg") == 0 || strcmp(ext, "png") == 0) {
                count_img++;
            }
            else if (strcmp(ext, "txt") == 0 || strcmp(ext, "doc") == 0) {
                count_doc++;
            }
            else if (strcmp(ext, "mp3") == 0 || strcmp(ext, "wav") == 0) {
                count_aud++;
            }
            else {
                count_oth++; // 조건에 없는 확장자
            }
        }
        else {
            // 확장자가 아예 없는 파일명인 경우
            count_oth++;
        }
    }

    // 4. 결과 출력 (조건 4)
    printf("IMAGE: %d\n", count_img);
    printf("DOCUMENT: %d\n", count_doc);
    printf("AUDIO: %d\n", count_aud);
    printf("OTHER: %d\n", count_oth);

    return 0;
}