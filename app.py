"""
Grok 차트 이미지 → CSV 추출기
Streamlit 앱
"""

import os
import base64
import io
import json
import re
from typing import List, Dict

import pandas as pd
import streamlit as st
from openai import OpenAI
from PIL import Image

# ---------------------------------------------------------------------------
# 샘플 정의
# ---------------------------------------------------------------------------

SAMPLES = [
    {
        "name": "모든 값이 적힌 경우",
        "image": "samples/chart_all_labeled.png",
        "csv": "samples/expected_all_labeled.csv",
        "desc": "막대 위에 모든 숫자가 인쇄되어 있음",
    },
    {
        "name": "일부 값이 빠진 경우",
        "image": "samples/chart_partial_labels.png",
        "csv": "samples/expected_partial_labels.csv",
        "desc": "일부 막대에만 숫자가 있고, 나머지는 빈칸 + '확인 필요'",
    },
    {
        "name": "퍼센트 단위가 있는 경우",
        "image": "samples/chart_percentage.png",
        "csv": "samples/expected_percentage.csv",
        "desc": "값에 % 단위가 함께 인쇄됨",
    },
]

# ---------------------------------------------------------------------------
# Grok Vision 호출
# ---------------------------------------------------------------------------

def image_to_base64(image: Image.Image) -> str:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def extract_with_grok(client: OpenAI, image: Image.Image, model: str = "grok-2-vision-1212") -> Dict:
    b64 = image_to_base64(image)
    prompt = """이 차트 이미지를 분석하세요.
다음 정보를 JSON으로만 출력하세요.

- title: 차트 제목 (없으면 "")
- unit: 전체 단위 (예: 개, %, 없으면 "")
- items: 리스트. 각 항목은
  - name: 항목명 (카테고리)
  - value: 이미지에 인쇄된 숫자 (문자열). 인쇄되지 않았으면 ""
  - unit: 해당 값의 단위 (없으면 전체 unit 사용 또는 "")
  - note: 값이 인쇄되지 않았으면 "확인 필요", 아니면 ""

숫자 라벨이 없는 막대의 값은 절대 추정하지 말고 빈 문자열로 두세요.

형식:
{
  "title": "...",
  "unit": "...",
  "items": [
    {"name": "...", "value": "...", "unit": "...", "note": "..."}
  ]
}
"""
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"},
                        },
                    ],
                }
            ],
            temperature=0.1,
            max_tokens=1000,
        )
        content = resp.choices[0].message.content.strip()
        match = re.search(r"\{.*\}", content, re.DOTALL)
        return json.loads(match.group() if match else content)
    except Exception as e:
        st.error(f"Grok API 오류: {e}")
        return {"title": "", "unit": "", "items": []}


def sample_extract() -> Dict:
    """샘플 모드용 더미 데이터 (실제 추출 아님)"""
    return {
        "title": "(샘플 모드) 차트 제목",
        "unit": "",
        "items": [
            {"name": "항목1", "value": "100", "unit": "", "note": ""},
            {"name": "항목2", "value": "", "unit": "", "note": "확인 필요"},
        ],
    }


def items_to_df(data: Dict) -> pd.DataFrame:
    items = data.get("items", [])
    rows = []
    for it in items:
        rows.append({
            "항목": it.get("name", ""),
            "값": it.get("value", ""),
            "단위": it.get("unit", data.get("unit", "")),
            "비고": it.get("note", ""),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Grok 차트 → CSV", page_icon="📊", layout="wide")

st.title("📊 차트 이미지에서 CSV 만들기")
st.markdown(
    "PNG 차트 이미지를 올리면 Grok이 **제목, 항목명, 인쇄된 숫자와 단위**를 추출합니다. "
    "숫자 라벨이 없는 막대는 빈칸 + **확인 필요**로 표시합니다."
)

with st.sidebar:
    st.header("설정")
    api_key = os.getenv("XAI_API_KEY", "")
    use_sample = st.toggle("샘플 모드 (API 키 불필요)", value=not bool(api_key))
    if not use_sample and not api_key:
        st.warning("XAI_API_KEY가 없습니다.")
        use_sample = True
    model = st.selectbox(
        "Vision 모델",
        ["grok-2-vision-1212", "grok-vision-beta"],
        index=0,
        disabled=use_sample,
    )

    st.divider()
    st.subheader("예시 차트")
    for s in SAMPLES:
        if st.button(s["name"], use_container_width=True):
            st.session_state["sample"] = s

# 입력
uploaded = st.file_uploader("차트 PNG 업로드", type=["png", "jpg", "jpeg"])

image = None
if "sample" in st.session_state:
    sample = st.session_state["sample"]
    image = Image.open(sample["image"])
    st.info(f"예시 로드: {sample['name']} — {sample['desc']}")
elif uploaded:
    image = Image.open(uploaded)

if image:
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("원본 차트")
        st.image(image, use_container_width=True)

    with col2:
        st.subheader("추출 결과")
        if st.button("추출 실행", type="primary"):
            with st.spinner("Grok이 차트를 분석 중..."):
                if use_sample:
                    data = sample_extract()
                    st.caption("샘플 모드 (실제 추출 아님)")
                else:
                    client = OpenAI(api_key=api_key, base_url="https://api.x.ai/v1")
                    data = extract_with_grok(client, image, model)
                st.session_state["extracted"] = data
                st.session_state["title"] = data.get("title", "")

        if "extracted" in st.session_state:
            st.markdown(f"**차트 제목:** {st.session_state.get('title', '')}")
            df = items_to_df(st.session_state["extracted"])
            edited = st.data_editor(df, num_rows="dynamic", use_container_width=True)

            csv_bytes = edited.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "CSV 다운로드",
                csv_bytes,
                file_name="chart_data.csv",
                mime="text/csv",
            )

            # 예시와 비교
            if "sample" in st.session_state:
                exp_df = pd.read_csv(st.session_state["sample"]["csv"])
                st.divider()
                st.subheader("비교용 기대 CSV")
                st.dataframe(exp_df, use_container_width=True)
                st.caption("위 표와 비교하여 정확하게 읽은 셀을 확인하세요.")

else:
    st.info("왼쪽에서 예시 차트를 선택하거나 PNG 파일을 업로드하세요.")

st.divider()
st.caption("Grok for Builders 제출용 · 인쇄되지 않은 숫자는 추정하지 않습니다.")
