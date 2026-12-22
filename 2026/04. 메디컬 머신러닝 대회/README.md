<!-- readme-header:start (assets/readme/build.py 가 만듦) -->

<p align="center"><picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="../../assets/readme/2604_m_dark.webp">
  <source media="(max-width: 600px)" srcset="../../assets/readme/2604_m_light.webp">
  <source media="(prefers-color-scheme: dark)" srcset="../../assets/readme/2604_dark.webp">
  <img src="../../assets/readme/2604_light.webp" width="100%" alt="수술 위험도와 수술 시간 예측. 수술 전 데이터로 예측하고 그렇게 판단한 근거까지 보여 줍니다">
</picture></p>

<p align="center"><sub><a href="../../README.md">포트폴리오</a> / <a href="../README.md">2026년</a> / <b>04 수술 위험도 예측</b><br>
이전: <a href="../03.%20캡스톤%20-%20스마트팩토리%20비전검사/README.md">03 스마트팩토리 비전 검사</a> &nbsp;·&nbsp; 다음: <a href="../05.%20웹캠%20로봇팔%20원격조종/README.md">05 웹캠 로봇팔</a></sub></p>

<!-- readme-header:end -->

<div align="center">

[![LightGBM](https://img.shields.io/badge/LightGBM-9ACD32?style=flat-square)](../../기술_용어집.md#lightgbm)
[![XGBoost](https://img.shields.io/badge/XGBoost-EB0C0C?style=flat-square)](../../기술_용어집.md#xgboost)
[![SHAP](https://img.shields.io/badge/SHAP_XAI-0088CC?style=flat-square)](../../기술_용어집.md#shap)
[![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)](../../기술_용어집.md#flask)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)](../../기술_용어집.md#lightgbm)

**머신러닝 대회** · `2026.05` · 데이터셋: **INSPIRE** (공개 수술기간 의료 데이터)

</div>

수술 기록·진단·검사·활력징후 데이터를 합쳐 **두 가지를 함께 예측**하고,
**왜 그렇게 판단했는지 의료진에게 설명**까지 하는 시스템입니다.

| 예측 대상 | 문제 유형 | 모델 |
|---|:-:|---|
| **ICU 입원 위험도** | 분류 | LightGBM → **XGBoost로 교체(하이브리드)** |
| **수술 소요시간** | 회귀 | LightGBM |

```mermaid
flowchart TD
    D["원본 CSV 4종<br/>operations · diagnosis · labs · ward_vitals"]
    D --> P["병합 + 전처리<br/>수술 전 시점만 사용"]
    P --> M["LightGBM / XGBoost 학습"]
    M --> S["SHAP 설명<br/>변수 중요도 + 환자별 폭포수"]
    M --> F["Flask API<br/>+ 임상 보정"]
    S --> U["의료진 대시보드"]
    F --> U
```

<p align="center"><img src="assets/dashboard_result.png" width="640" alt="의료진 대시보드 예측 결과"><br>
<sub>서버(<code>server.py</code>)를 실제로 띄우고 <b>가상 환자</b>(72세 남성, ASA 3등급, 계획 수술, 심혈관·내분비 질환,
일반외과, 전신마취)를 넣은 결과입니다 — 실제 환자가 아닙니다. ICU 위험도 게이지, 최단·중간·최장 수술시간,
결정 요인, 종합 소견이 한 화면에 나옵니다. 입력부터 결과까지의 흐름은 <a href="assets/dashboard_predict.gif">GIF</a></sub></p>

<p align="center"><img src="assets/shap_classification.png" width="460" alt="ICU 입원 위험도 모델의 SHAP 변수 중요도"><br>
<sub>ICU 입원 위험도 모델의 SHAP 요약 — 점 하나가 환자 한 명이고, 오른쪽으로 갈수록 위험을 높인 변수입니다.
<code>test.py</code>가 만든 그림(<a href="AI/shap_classification.png">원본</a>)에서 한글이 깨진 제목만 잘라냈습니다</sub></p>

## 가장 신경 쓴 세 가지

**① 데이터 누수 차단** — 의료 예측에서 제일 흔한 실수가 **미래 정보를 학습에 섞는
것**입니다. `cutoff_time`을 걸어 **수술 전 시점 데이터만** 쓰게 했습니다. 그래야
진짜 수술 전에 쓸 수 있는 모델이 됩니다.

**② 설명가능 AI(XAI)** — 의료진 입장에서 "AI가 그렇다는데요"로는 쓸 수가 없습니다.
SHAP으로 **전체 변수 중요도**와 **환자별 폭포수 차트**("이 환자는 왜 오래 걸리나")를
따로 그렸습니다.

**③ 임상 보정** — AI가 내놓은 단순 확률값에 **ASA 등급·응급 여부·혈액검사 수치** 등
의료 지식을 더해 위험도를 보정하는 로직을 서버에 넣었습니다.

## 파일별 설명

### 학습 및 평가

| 파일 | 설명 |
|---|---|
| **`train.py`** | 메인 학습 파이프라인. 원본을 병합·전처리한 뒤 LightGBM 분류·회귀 모델을 함께 학습시켜 `.pkl`로 저장합니다 |
| `test.py` | 평가와 **SHAP 변수 중요도 추출**. 분류·회귀 각각의 Summary Plot을 만듭니다 |
| `model_cls.pkl` / `model_reg.pkl` | 학습된 분류 / 회귀 모델 |
| `encoders.pkl`, `features.pkl`, `medians.pkl` | 전처리 인코더·특성 정의·결측치 대체값 |
| `generate_lookup.py`, `icd10_pcs_lookup.pkl` | ICD-10 / PCS 의료 코드 매핑 |

### 시각화

| 파일 | 설명 |
|---|---|
| `visualize_metrics.py` | AUROC·Accuracy·Precision·F1 막대그래프. **OS를 확인해 한글 폰트 깨짐을 막습니다** |
| `visualize_regression.py` | 특정 환자 맞춤형 **SHAP 폭포수 차트**. 고령·ASA 4등급 같은 가상 환자의 결정 요인을 분석합니다 |

### 서빙

| 파일 | 설명 |
|---|---|
| `server.py` | LightGBM 기반 Flask API에 **임상 보정 로직**을 붙였습니다 |
| `serverbro.py` | 업그레이드판. 수술시간은 LightGBM, **ICU 위험도는 XGBoost**로 교체한 하이브리드 구성입니다 |
| **`index.html`** | 의료진 대시보드. 이미지 없이 **CSS/SVG만으로 원형 게이지와 애니메이션**을 구현했습니다. 위험도뿐 아니라 **최단·최장 수술시간, 결정적 요인, 종합 임상 소견**까지 브리핑합니다 |
| `old/` | 대시보드 이전 버전들 (디자인 발전 과정) |

---

> 주의: `AI/inspire-a-publicly-available-research-dataset-.../`는 원본 공개 데이터셋이며,
> 해당 폴더의 `LICENSE.txt` 조건을 따릅니다.
> 파일별 상세 설명 원본은 [`AI  폴더 코드 설명.md`](AI%20%20폴더%20코드%20설명.md) 참고.
