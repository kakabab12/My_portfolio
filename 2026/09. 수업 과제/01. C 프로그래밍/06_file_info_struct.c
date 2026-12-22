#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>
#include <string.h>

struct FileInfo {
    char name[100];
    int size;
};

int main() {
    int n;
    struct FileInfo files[100]; 

    
    int count_img = 0, count_doc = 0, count_aud = 0, count_oth = 0;
    int total_size = 0;

    printf("? ");
    scanf("%d", &n);

    
    for (int i = 0; i < n; i++) {
        
        scanf("%s %d", files[i].name, &files[i].size);

        
        total_size += files[i].size;

        
        char* ext = strrchr(files[i].name, '.');

        if (ext != NULL) {
            ext++; 

            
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
                count_oth++; 
            }
        }
        else {
            count_oth++; 
        }
    }

    
    printf("IMAGE: %d\n", count_img);
    printf("DOCUMENT: %d\n", count_doc);
    printf("AUDIO: %d\n", count_aud);
    printf("OTHER: %d\n", count_oth);
    printf("TOTAL SIZE: %d\n", total_size);

    return 0;
}