#define _CRT_SECURE_NO_WARNINGS
#include <stdio.h>

// 1. 메뉴 출력 함수
void printMenu() {
    printf("\n1) 입고  2) 출고  3) 재고확인  4) 전체재고  0) 종료\n");
    printf("선택: ");
}

// 2. 제품 번호 입력 함수 (1, 2, 3 중 선택)
int inputProduct() {
    int p;
    printf("제품 선택 (1:스킨 2:로션 3:크림): ");
    scanf("%d", &p);
    return p;
}

// 3. 입고 처리 함수
void inStock(int stock[]) {
    int p = inputProduct(); // 제품 번호 받고
    int amount;
    printf("입고 수량: ");
    scanf("%d", &amount);

    stock[p - 1] += amount; // 인덱스 보정(p-1) 후 증가
    printf("입고 완료!\n");
}

// 4. 출고 처리 함수
void outStock(int stock[]) {
    int p = inputProduct();
    int amount;
    printf("출고 수량: ");
    scanf("%d", &amount);

    if (amount <= stock[p - 1]) {
        stock[p - 1] -= amount;
        printf("출고 완료!\n");
    }
    else {
        printf("재고가 부족합니다.\n");
    }
}

// 5. 제품별 재고 출력 함수
void printStock(int stock[]) {
    const char* names[] = { "스킨", "로션", "크림" };
    for (int i = 0; i < 3; i++) {
        printf("%s: %d\n", names[i], stock[i]);
    }
}

// 6. 전체 재고 합계 계산 함수
int getTotalStock(int stock[]) {
    int total = 0;
    for (int i = 0; i < 3; i++) {
        total += stock[i];
    }
    return total;
}

int main() {
    int stock[3] = { 0 };
    int menu;

    while (1) {
        printMenu(); // 메뉴 출력
        scanf("%d", &menu);

        if (menu == 0) break;

        switch (menu) {
        case 1:
            inStock(stock); // 입고
            break;
        case 2:
            outStock(stock); // 출고
            break;
        case 3:
            printStock(stock); // 재고확인
            break;
        case 4:
            printf("전체 재고 수량: %d\n", getTotalStock(stock)); // 전체재고
            break;
        default:
            printf("잘못된 선택입니다.\n");
        }
    }

    printf("프로그램 종료\n");
    return 0;
}