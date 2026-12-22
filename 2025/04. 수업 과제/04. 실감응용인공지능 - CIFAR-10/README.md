<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_4_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../../assets/readme/2504_4_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../../assets/readme/2504_4_dark.svg">
  <img src="../../../assets/readme/2504_4_light.svg" width="100%" alt="CIFAR-10 사진 분류. 작은 사진 10종을 나누어 시험 정확도 92.19% 를 얻었습니다">
</picture></p>

<p align="center"><sub><a href="../../../README.md">포트폴리오</a> / <a href="../../README.md">2025년</a> / <a href="../README.md">04 수업 과제</a> / <b>CIFAR-10 사진 분류</b><br>
이전: <a href="../03.%20데이터베이스%20프로그래밍/README.md">데이터베이스 프로그래밍</a></sub></p>

<!-- readme-header:end -->

작은 컬러 사진(32×32)을 비행기, 자동차, 새, 고양이 등 10종으로 나누는 과제입니다. 기본 모델에 기능을 더해 정확도를 올리는 것이 목표였습니다.

| 항목 | 값 |
|---|---|
| 시험 정확도 | **92.19%** (시험 사진 10,000장) |
| 가중치 | 약 1,299만 개 |
| 학습 | 40에포크, 코랩 GPU로 약 28분 |

## 더한 것
| 방법 | 넣은 까닭 |
|---|---|
| 좌우 뒤집기, 10% 옮기기 | 같은 물체가 다른 자리에 있어도 맞히게 |
| 필터 128 → 256 → 512 | 뒤로 갈수록 더 많은 특징을 보게 |
| 배치 정규화, swish | 깊어도 학습이 잘 되게 |
| 드롭아웃 0.2 → 0.4, L2 | 외우는 것을 줄이려고 |
| 라벨 스무딩 0.1 | 지나치게 확신하지 않게 |
| Nadam, 코사인 감소 | 처음에는 크게, 끝에는 작게 움직이게 |

제출할 때 적은 비교에서는 Adam이 89.03%, Nadam이 92.19%였습니다. 한 번씩만 돌린 값이라, 이 차이가 모두 옵티마이저 때문이라고 말하기는 어렵습니다.

## 학습 곡선
![손실과 정확도](학습곡선.png)

훈련 정확도는 98.9%인데 검증 정확도는 92.3%입니다. 7%포인트쯤 외운 셈입니다.

## 다시 보며 찾은 것
- 코사인 감소의 길이를 사진 50,000장 기준(에포크당 97번)으로 잡았는데, 20%를 검증에 떼어 실제로는 79번씩만 배웠습니다. 그래서 학습률이 목표인 1%까지 내려가지 않고 약 9%에서 끝났습니다.
- 정리한 [cifar10_cnn.py](cifar10_cnn.py)는 제출한 노트북에서 제가 짠 모델과 학습 부분만 옮긴 것입니다. 옮긴 뒤 다시 학습시켜 보지는 않았으므로, 위 정확도는 제출한 노트북의 값입니다.
