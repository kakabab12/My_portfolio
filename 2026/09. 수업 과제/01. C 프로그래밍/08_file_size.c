#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>

int main() {
    char filename[100];
    FILE* fp;
    long size; 

    
    printf("파일 이름 : ");
    scanf("%s", filename);

    
    fp = fopen(filename, "r");
    if (fp == NULL) {
        printf("해당 파일을 찾을 수 없습니다!\n");
        return 1;
    }

   
    fseek(fp, 0, SEEK_END);

    
    size = ftell(fp);

    
    printf("파일 크기 : %ldbytes\n", size);

    
    fclose(fp);

    return 0;
}