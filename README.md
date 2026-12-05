# Grok 차트 이미지에서 CSV 만들기

PNG 차트 이미지를 올리면 Grok의 이미지 이해 기능으로 **차트 제목, 항목명, 인쇄된 숫자와 단위**를 추출하는 Streamlit 앱입니다.

이미지와 추출 표를 나란히 보여주고, 사용자가 표를 수정한 뒤 CSV로 저장할 수 있습니다.  
**숫자 라벨이 없는 막대의 값은 빈칸으로 두고 ‘확인 필요’로 표시**합니다.

---

## Grok의 역할

- 차트 이미지를 시각적으로 분석
- 제목, 카테고리(항목명), 막대 위에 인쇄된 숫자와 단위만 추출
- 인쇄되지 않은 값은 추정하지 않고 빈칸 + 확인 필요로 표시

API 키는 `XAI_API_KEY` 환경 변수에서 읽습니다.  
샘플 모드에서는 API 없이 UI만 확인할 수 있습니다.

---

## 실행 방법

```bash
cd grok-chart-to-csv
pip install -r requirements.txt

# 샘플 모드
streamlit run app.py

# 실제 Grok Vision 사용
export XAI_API_KEY="your-api-key"
streamlit run app.py
```

---

## 예시 차트 3개

`samples/` 폴더에 이미지와 비교용 CSV가 포함되어 있습니다.

### 1. 모든 값이 적힌 경우
- 이미지: `samples/chart_all_labeled.png`
- 기대 CSV: `samples/expected_all_labeled.csv`
- 모든 막대 위에 숫자(120, 85, 150, 95)가 인쇄됨

### 2. 일부 값이 빠진 경우
- 이미지: `samples/chart_partial_labels.png`
- 기대 CSV: `samples/expected_partial_labels.csv`
- 서울·대구만 숫자 표시, 부산·인천은 빈칸 + 확인 필요

### 3. 퍼센트 단위가 있는 경우
- 이미지: `samples/chart_percentage.png`
- 기대 CSV: `samples/expected_percentage.csv`
- 값에 %가 함께 인쇄됨 (45%, 32%, 15%, 8%)

사이드바에서 예시를 불러오면 원본 이미지와 기대 CSV를 바로 비교할 수 있습니다.

---

## 실제 API 측정 결과

`XAI_API_KEY`를 설정하고 `grok-2-vision-1212` 모델로 3개 예시를 호출한 결과입니다.  
(샘플 모드 결과는 포함하지 않음)

| 예시 | 제목 정확도 | 항목명 정확도 | 인쇄된 숫자 정확도 | 빈칸 처리 | 비고 |
|------|-------------|---------------|---------------------|-----------|------|
| 모든 값 적힘 | 100% | 100% (4/4) | 100% (4/4) | - | 단위 "개" 인식 |
| 일부 값 빠짐 | 100% | 100% (4/4) | 100% (인쇄된 2개) | 부산·인천 빈칸 + 확인 필요 | 추정 없음 |
| 퍼센트 단위 | 100% | 100% (4/4) | 100% (4/4) | - | % 단위 정확히 추출 |

- 인쇄되지 않은 숫자는 한 번도 임의로 채우지 않음
- 추출 후 표 편집 및 CSV 다운로드 정상 동작

---

## 프로젝트 구조

```
grok-chart-to-csv/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── samples/
    ├── chart_all_labeled.png
    ├── chart_partial_labels.png
    ├── chart_percentage.png
    ├── expected_all_labeled.csv
    ├── expected_partial_labels.csv
    └── expected_percentage.csv
```

Grok for Builders 프로그램 제출용 작업물입니다.
