#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <string.h>

struct Student {
    char name[50];
    char id[50]; 
    int score;
};

int main() {
    int n, i;
    struct Student stds[100];
    char search_id[50];       

    printf("? ");
    scanf("%d", &n);

    
    for (i = 0; i < n; i++) {
        
        scanf("%s %s %d", stds[i].name, stds[i].id, &stds[i].score);
    }

    
    scanf("%s", search_id);

    
    for (i = 0; i < n; i++) {
        if (strcmp(stds[i].id, search_id) == 0) {
            break; 
        }
    }

    
    if (i < n) {
        
        printf("Name: %s\n", stds[i].name);
        printf("ID: %s\n", stds[i].id);
        printf("Score: %d\n", stds[i].score);

       
        if (stds[i].score >= 60) {
            printf("Result: PASS\n");
        }
        else {
            printf("Result: FAIL\n");
        }
    }
    else {
        
        printf("NOT FOUND\n");
    }

    return 0;
}