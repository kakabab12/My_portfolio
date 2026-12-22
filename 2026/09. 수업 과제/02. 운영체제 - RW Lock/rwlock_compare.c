/* 읽는 스레드 20개, 쓰는 스레드 2개일 때 Mutex 와 RW Lock 의 실행 시간을 비교한다.
 * gcc rwlock_compare.c -o rwlock_compare -lpthread && ./rwlock_compare */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/time.h>
#include <unistd.h>

#define NUM_READERS 20
#define NUM_WRITERS 2
#define READ_COUNT 100000
#define WRITE_COUNT 100

int traffic_data = 0;
pthread_mutex_t mutex;
pthread_rwlock_t rwlock;

/* 잠근 채로 조금 일하는 것을 흉내 낸다 */
void burn_cpu() { volatile int i; for (i = 0; i < 500; i++); }

void* mutex_reader(void* arg) {
    for (int i = 0; i < READ_COUNT; i++) {
        pthread_mutex_lock(&mutex);
        int data = traffic_data; (void)data; burn_cpu();
        pthread_mutex_unlock(&mutex);
    }
    return NULL;
}

void* mutex_writer(void* arg) {
    for (int i = 0; i < WRITE_COUNT; i++) {
        pthread_mutex_lock(&mutex);
        traffic_data++; burn_cpu();
        pthread_mutex_unlock(&mutex);
        usleep(10);
    }
    return NULL;
}

void* rwlock_reader(void* arg) {
    for (int i = 0; i < READ_COUNT; i++) {
        pthread_rwlock_rdlock(&rwlock);      /* 읽는 스레드끼리는 함께 들어간다 */
        int data = traffic_data; (void)data; burn_cpu();
        pthread_rwlock_unlock(&rwlock);
    }
    return NULL;
}

void* rwlock_writer(void* arg) {
    for (int i = 0; i < WRITE_COUNT; i++) {
        pthread_rwlock_wrlock(&rwlock);      /* 쓰는 동안은 아무도 들어오지 못한다 */
        traffic_data++; burn_cpu();
        pthread_rwlock_unlock(&rwlock);
        usleep(10);
    }
    return NULL;
}

/* 스레드를 모두 만들고 끝날 때까지 걸린 시간(초) */
double run(void* (*reader)(void*), void* (*writer)(void*)) {
    pthread_t readers[NUM_READERS], writers[NUM_WRITERS];
    struct timeval start, end;
    traffic_data = 0;
    gettimeofday(&start, NULL);
    for (int i = 0; i < NUM_READERS; i++) pthread_create(&readers[i], NULL, reader, NULL);
    for (int i = 0; i < NUM_WRITERS; i++) pthread_create(&writers[i], NULL, writer, NULL);
    for (int i = 0; i < NUM_READERS; i++) pthread_join(readers[i], NULL);
    for (int i = 0; i < NUM_WRITERS; i++) pthread_join(writers[i], NULL);
    gettimeofday(&end, NULL);
    return (end.tv_sec - start.tv_sec) + (end.tv_usec - start.tv_usec) / 1000000.0;
}

int main() {
    pthread_mutex_init(&mutex, NULL);
    pthread_rwlock_init(&rwlock, NULL);
    double m = run(mutex_reader, mutex_writer);
    printf("[Mutex]   %f 초\n", m);
    double r = run(rwlock_reader, rwlock_writer);
    printf("[RW Lock] %f 초\n", r);
    printf("=> %.2f 배\n", m / r);
    return 0;
}
