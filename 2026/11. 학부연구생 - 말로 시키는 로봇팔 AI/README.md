<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2611_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2611_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2611_dark.webp">
  <img src="../../assets/readme/2611_light.webp" width="100%" alt="말로 시키는 로봇팔 AI. 일하는 도중에 새 명령을 받아도 처음으로 돌아가지 않고 둘 다 끝냅니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2026년</a> / <b>11 말로 시키는 로봇팔 AI</b><br>
이전: <a href="../10.%20수업%20정리%20노트/README.md">10 수업 정리 노트</a></sub></p>

<p align="center">
<a href="#결과"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2611_0_dark.svg"><img src="../../assets/readme/btn_2611_0_light.svg" height="38" alt="결과 보기"></picture></a>
<a href="#재-보고-찾아서-고친-문제"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2611_1_dark.svg"><img src="../../assets/readme/btn_2611_1_light.svg" height="38" alt="찾아서 고친 문제"></picture></a>
<a href="https://github.com/kakabab12/LAB-1309"><picture><source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/btn_2611_2_dark.svg"><img src="../../assets/readme/btn_2611_2_light.svg" height="38" alt="연구 기록 LAB-1309"></picture></a>
</p>

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/stats_11_m_dark.svg">
  <source media="(max-width: 600px)" srcset="../../assets/readme/stats_11_m_light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/stats_11_dark.svg">
  <img src="../../assets/readme/stats_11_light.svg" width="100%" alt="일 두 개를 모두 끝낸 장면 50 / 50 (시뮬 기본 설정, 처음 보는 장면), 지시문만 바꾸고 다시 시도 39 / 50 (같은 장면에서 비교한 방법), 물체를 떨어뜨린 장면 4 / 50 (비교 방법은 27 / 50), 한 장면에 걸린 평균 시간 35초 (비교 방법은 71초)">
</picture></p>

<!-- readme-header:end -->

<div align="center">

[![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)](../../기술_용어집.md#python)
[![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)](../../기술_용어집.md#pytorch)
[![SmolVLA](https://img.shields.io/badge/LeRobot-SmolVLA-FFD21E?style=flat-square&logo=huggingface&logoColor=black)](../../기술_용어집.md#smolvla)
[![MuJoCo](https://img.shields.io/badge/MuJoCo-4B5563?style=flat-square)](../../기술_용어집.md#mujoco)
[![PiPER](https://img.shields.io/badge/AgileX_PiPER-2A6F97?style=flat-square)](../../기술_용어집.md#piper)

**일하는 도중에 새 명령을 받아도, 처음으로 돌아가지 않고 둘 다 끝냅니다** · `2026.09 ~ 지금` · 학부연구생 (계명대 LAB-1309)

[문제](#풀려는-문제) · [결과](#결과) · [방법](#어떻게-풀었나) · [찾아서 고친 문제](#재-보고-찾아서-고친-문제) · [아직 안 된 것](#아직-안-된-것) · [맡은 일과 AI 도구](#제가-정한-것과-ai-도구에-맡긴-것)

</div>

## 풀려는 문제

로봇이 노란 원기둥을 옮기고 있는데 "잠깐, 초록 정육면체부터 옮겨 줘"라는 말을 들었습니다. 사람이라면 들고 있던 것을
옆에 잠깐 내려놓고, 급한 일을 한 다음, 돌아와서 마저 옮깁니다. 로봇팔 AI 는 이것을 잘 못합니다.
새 명령을 그냥 넣어 주면 **손에 든 것을 어떻게 할지** 아무도 정해 주지 않기 때문입니다.

<p align="center"><img src="assets/비교_장면1135.gif" width="100%" alt="같은 장면을 두 방법으로 실행한 비교. 왼쪽은 작업 스택, 오른쪽은 지시문만 바꾸기"><br>
<sub>같은 장면입니다. 왼쪽(이 연구)은 든 것을 빈 자리에 내려놓고 새 일을 한 뒤 돌아옵니다. 오른쪽은 지시문만 바꾼 경우입니다. 시뮬레이션이고 약 2배로 빠르게 재생했습니다.</sub></p>

## 결과

방법을 고칠 때 **한 번도 쓰지 않은 장면 50개**에서 쟀습니다. 물체의 모양과 자리, 마찰, 무게, 모델이 계산하는 시간(0.3~0.6초)이 장면마다 다릅니다.

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/결과_dark.svg">
  <img src="assets/결과_light.svg" width="100%" alt="일 두 개를 모두 끝낸 장면. 작업 스택 50/50, 지시문만 바꾸기에 다시 시도를 더한 방법 39/50, 지시문만 바꾸기 23/50">
</picture></p>

| 같은 50장면에서 | 작업 스택 (이 연구) | 지시문만 바꾸기 + 다시 시도 |
|---|:-:|:-:|
| 일 두 개를 모두 끝냄 | **50 / 50** | 39 / 50 |
| 그 가운데 물체를 쥔 뒤에 새 명령이 온 장면 | **34 / 34** | 24 / 32 |
| 물체를 한 번이라도 떨어뜨린 장면 | **4** | 27 |
| 한 장면에 걸린 시간 (평균) | **35초** | 71초 |

두 방법 모두 다시 시도하는 횟수와 마지막 몇 cm 를 맞추는 보조는 똑같이 주었습니다. 끝났는지를 비교 방법에는 시뮬레이터가 알려 주고, 작업 스택은 카메라로 직접 판단합니다. 쥔 뒤에 명령이 온 장면의 수가 다른 것은, 방법마다 물체를 쥐는 때가 조금씩 다르기 때문입니다.

> [!IMPORTANT]
> 시뮬레이션의 기본 설정, 일 두 개 조건에서 잰 값입니다. 조명과 카메라 자리를 바꾼 장면, 물체가 많은 장면, 일이 세 개인 장면은 지금 재고 있습니다. **실물 로봇팔에서는 아직 측정해 보지 않았습니다.**

### 비교 방법은 왜 실패했나

도중에 지시가 바뀐 46장면에서, 저장해 둔 물체 위치를 다시 읽어 손에 든 것이 어디로 갔는지 확인했습니다.

- 20장면은 새 일을 30초 안에 끝내지 못했고, 그 가운데 **18장면은 앞의 물체를 계속 들고 있었습니다.**
- 20장면 가운데 12장면에서는 앞의 물체를 **새 일의 자리로 가져갔습니다.** 물체와 자리가 섞인 것입니다.

그래서 '내려놓기'를 따로 배운 동작으로 만들고, 새 명령보다 먼저 실행하게 한 것이 이 연구의 핵심입니다.

## 어떻게 풀었나

<p align="center"><img src="assets/실행_순서.png" width="100%" alt="작업 스택 실행 순서: A 를 하는 중, B 가 옴, A 를 내려놓기, B 하기, A 로 돌아가기, 둘 다 끝"></p>

하던 일을 쌓아 두었다가 끝나면 꺼내 이어 갑니다. 프로그래밍의 스택과 같아서 '작업 스택'이라고 부릅니다. 모델이 받는 지시는 언제나 하나라서, 일이 늘어도 모델의 입력은 그대로입니다.

<p align="center"><img src="assets/구성도.png" width="100%" alt="시스템 구성도. 파란 상자가 이 연구에서 더한 부분"><br>
<sub>파란 상자가 이 연구에서 더한 부분입니다.</sub></p>

| 막힌 곳 | 어떻게 풀었나 |
|---|---|
| 든 것을 어디에 내려놓을지 모른다 | 위 카메라 화면을 1 cm 칸 지도로 바꿔, 가깝고 비어 있는 자리를 고릅니다 |
| 내려놓기를 배울 시범이 없다 | 시범을 새로 찍지 않고, 모아 둔 끼어들기 시범 3,429개를 '내려놓기'와 '새 일' 두 구간으로 잘라 썼습니다 |
| 엉뚱한 곳에서 손을 펴거나 오므린다 | 물체나 자리에서 멀면 그 명령을 막습니다 (그리퍼 게이트) |
| 빈손으로 닫거나 제자리에서 맴돈다 | 손의 움직임으로 알아채서, 손을 들고 다시 생각하게 합니다 (감시기) |
| 실물에서는 끝났는지 아무도 알려 주지 않는다 | 놓은 직후 팔을 조금 돌려 비키고 카메라로 직접 확인합니다. 시뮬레이터의 정답은 쓰지 않습니다 |
| 모델이 계산하는 동안 로봇이 멈춘다 | 앞서 예측한 동작을 이어 쓰면서 다음 동작을 계산하게 학습하고 실행합니다 |

모델은 SmolVLA(0.45B)이고, 연구실의 그래픽카드 한 장(GTX 1080 Ti)으로 학습하고 실행했습니다. 로봇은 연구실의 PiPER 를 시뮬레이션으로 옮긴 것입니다.

## 재 보고 찾아서 고친 문제

결과가 이상할 때 넘기지 않고 원인을 끝까지 찾은 기록입니다. 날짜를 누르면 그날 일지로 갑니다.

| 이상했던 점 | 재 보니 | 고친 것 |
|---|---|---|
| 1만 번을 더 배워도 성적이 오르지 않았다 ([10/24](https://github.com/kakabab12/LAB-1309/blob/main/03_일지/2026-10-24.md)) | 낮은 정밀도(bfloat16)의 가중치 위에서 바로 갱신해, 작은 변화가 **반올림으로 지워지고** 있었습니다. 그 부분의 값은 32%만 바뀌어 있었습니다 | 32비트 원본을 따로 두고 거기에 갱신을 쌓습니다. 성적은 34.5%에서 40.5%로 올랐지만 아직 우연일 수 있는 차이여서, 그렇게 적어 두고 다른 원인도 계속 찾았습니다 |
| 일 두 개 성공률이 2/60 으로 너무 낮았다 ([12/22](https://github.com/kakabab12/LAB-1309/blob/main/03_일지/2026-12-22.md)) | 모델이 아니라 **재는 쪽의 오류**였습니다. 보조 부분이 첫 물체를 붙잡고 다음 일로 넘어가지 않았습니다 | 오류를 고치고, 공개해 둔 숫자도 잘못 잰 값이라고 바로잡았습니다 |
| 아무도 건드리지 않은 원기둥이 튀어 나갔다 ([12/22](https://github.com/kakabab12/LAB-1309/blob/main/03_일지/2026-12-22.md)) | 로봇을 빼고 6초를 두어도 39번 중 27번 튕겼습니다. **시뮬레이터의 새 접촉 계산** 때문이었습니다 | 예전 계산으로 바꾸니 480번 중 0번이었습니다 |
| 고쳤다고 적혀 있는데 결과가 그대로였다 ([12/22](https://github.com/kakabab12/LAB-1309/blob/main/03_일지/2026-12-22.md)) | 평가 프로그램이 고친 함수를 **거치지 않고** 있었습니다 | 숫자를 내는 그 프로그램에서 실제 값을 읽고, 다르면 멈추게 했습니다 |

처음에는 로봇이 왜 실패하는지부터 셌습니다. 실패의 80%가 [좁은 곳에서 맴도는 것](https://github.com/kakabab12/LAB-1309/blob/main/03_일지/2026-09-18.md)이었고, 여기서 연구 방향이 정해졌습니다.

## 아직 안 된 것

- 실물 PiPER 에서 이 방법을 돌려 보지 않았습니다. 시뮬레이션에서 재는 것이 끝나면 할 일입니다.
- 장면에 있는 물체와 판의 종류와 색 목록은 미리 알려 줍니다. 처음 보는 물체는 다루지 않습니다.
- 물체가 제자리에 놓였는지만 보고, 누워 있는지 서 있는지는 따지지 않습니다.

## 제가 정한 것과 AI 도구에 맡긴 것

이 연구는 AI 코딩 도구(Claude Code)와 같이 했습니다. 면접에서 가장 먼저 물어보실 것 같아 나누어 적습니다.

| 제가 정한 것 | AI 도구와 같이 한 것 |
|---|---|
| 연구 주제와 조건: 든 것은 가까운 빈 자리에, 처음 자세로는 돌아가지 않기 | 세부 방법을 짜서 코드로 옮기기, 오류 찾기 |
| 재는 기준: 계산하는 동안에도 팔이 멈추지 않는, 실제 로봇과 같은 조건 | 며칠씩 이어지는 학습과 평가 실행 |
| 여러 모양과 여러 개의 물체로 넓히기, 실물 로봇의 가동 범위 지키기 | 표, 그림, 연구 일지 정리 |

재지 않은 것은 되는 것처럼 적지 않습니다. 성공률은 장면 수와 함께, 잘못 잰 값은 지우지 않고 바로잡아 적습니다.

## 더 보기

- 날짜별 연구 일지, 모델별 성적, 주간보고: [LAB-1309](https://github.com/kakabab12/LAB-1309)
- 이 연구를 실물로 옮기려고 만든 원격조종: [07. 웹캠 PiPER](<../07. 학부연구생 - 웹캠 PiPER 원격조종/>), [08. 로봇팔 2대](<../08. 학부연구생 - PiPER 로봇팔 2대 조종/>)
- 앞서 낸 논문(통을 순서대로 쌓기, 대한전자공학회 2026 추계): [03. 캡스톤](<../03. 캡스톤 - 스마트팩토리 비전검사/>)
