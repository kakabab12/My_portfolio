/* 10000 x 10000 배열의 합. 스레드 수와 읽는 방향을 따로 바꾸어 네 가지로 잰다.
 * 제출본은 1번(한 스레드, 세로)과 4번(열 스레드, 가로)만 비교했다. 2번과 3번은 나중에 더한 것이다.
 * gcc -O0 matrix_sum.c -o matrix_sum -lpthread && ./matrix_sum */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/time.h>

#define SIZE 10000
#define NUM_THREADS 10

int** matrix;
long long total;
int by_row, n_threads;
pthread_mutex_t mutex = PTHREAD_MUTEX_INITIALIZER;

void* worker(void* arg) {
    long id = (long)arg;
    int start = SIZE / n_threads * id, end = SIZE / n_threads * (id + 1);
    long long sum = 0;
    if (by_row) {                                   /* 이어진 주소를 차례로 읽는다 */
        for (int i = start; i < end; i++)
            for (int j = 0; j < SIZE; j++) sum += matrix[i][j];
    } else {                                        /* 한 칸마다 다른 줄로 건너뛴다 */
        for (int j = start; j < end; j++)
            for (int i = 0; i < SIZE; i++) sum += matrix[i][j];
    }
    pthread_mutex_lock(&mutex);                     /* 합칠 때만 잠근다 */
    total += sum;
    pthread_mutex_unlock(&mutex);
    return NULL;
}

double run(int threads, int row) {
    pthread_t t[NUM_THREADS];
    struct timeval s, e;
    n_threads = threads; by_row = row; total = 0;
    gettimeofday(&s, NULL);
    for (long i = 0; i < threads; i++) pthread_create(&t[i], NULL, worker, (void*)i);
    for (int i = 0; i < threads; i++) pthread_join(t[i], NULL);
    gettimeofday(&e, NULL);
    if (total != (long long)SIZE * SIZE) { printf("합이 다르다\n"); exit(1); }
    return (e.tv_sec - s.tv_sec) + (e.tv_usec - s.tv_usec) / 1000000.0;
}

int main() {
    matrix = malloc(SIZE * sizeof(int*));
    for (int i = 0; i < SIZE; i++) {
        matrix[i] = malloc(SIZE * sizeof(int));
        for (int j = 0; j < SIZE; j++) matrix[i][j] = 1;
    }
    const char* name[] = {"1. 스레드 1개, 세로", "2. 스레드 1개, 가로", "3. 스레드 10개, 세로", "4. 스레드 10개, 가로"};
    int cfg[4][2] = {{1, 0}, {1, 1}, {NUM_THREADS, 0}, {NUM_THREADS, 1}};
    double best[4];
    for (int k = 0; k < 4; k++) {                   /* 다섯 번 재서 가장 빠른 값 */
        best[k] = 1e9;
        for (int r = 0; r < 5; r++) { double x = run(cfg[k][0], cfg[k][1]); if (x < best[k]) best[k] = x; }
        printf("%s: %.4f초\n", name[k], best[k]);
    }
    printf("읽는 방향만 바꾼 효과 %.2f배, 스레드만 늘린 효과 %.2f배(세로) %.2f배(가로), 둘 다 %.2f배\n",
           best[0] / best[1], best[0] / best[2], best[1] / best[3], best[0] / best[3]);
    return 0;
}
