#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>

int main() {
    int pos;
    FILE* fp;
    int ch; 

    
    printf("위치 : ");
    scanf("%d", &pos);

    
    fp = fopen("sample.txt", "r");
    if (fp == NULL) {
        printf("sample.txt 파일을 만들고 실행해주세요!\n");
        return 1;
    }

    
    fseek(fp, pos, SEEK_SET);

    
    ch = fgetc(fp);

    
    printf("문자 : %c\n", ch);

    
    fclose(fp);

    return 0;
}