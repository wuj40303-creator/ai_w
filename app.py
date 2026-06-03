import base64
import json
import io
import pandas as pd
import streamlit as st
from zhipuai import ZhipuAI

client = ZhipuAI(api_key=st.secrets["ZHIPU_API_KEY"])

def generate_copy(image_bytes):
    img_base64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = """你是专业电商文案写手。请根据这张商品图片生成营销文案。
只返回一个 JSON 对象，不要有任何多余文字，格式如下：
{"标题": "标题", "卖点": ["卖点1", "卖点2", "卖点3"], "小红书文案": "种草文案"}"""
    response = client.chat.completions.create(
        model="glm-4v-flash",
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": img_base64}},
            {"type": "text", "text": prompt}
        ]}]
    )
    raw = response.choices[0].message.content
    cleaned = raw.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(cleaned)
    except Exception:
        return {"标题": "(解析失败)", "卖点": [], "小红书文案": raw}

st.title("🐾 商品文案批量生成器")
st.write("一次上传多张商品图片，批量生成营销文案，可导出 Excel")

uploaded_files = st.file_uploader(
    "上传商品图片（可多选）",
    type=["jpg", "jpeg", "png"],
    accept_multiple_files=True
)

if uploaded_files:
    if st.button("批量生成文案"):
        results = []          # 用来收集所有结果，最后导出 Excel
        progress = st.progress(0)
        for i, file in enumerate(uploaded_files):
            with st.spinner(f"正在处理第 {i+1}/{len(uploaded_files)} 张..."):
                data = generate_copy(file.getvalue())
            st.image(file, width=200)
            st.subheader("📌 " + data["标题"])
            for point in data["卖点"]:
                st.write("- " + point)
            st.write(data["小红书文案"])
            st.divider()
            # 把这条结果收进列表（卖点列表拼成一句话，方便放进表格）
            results.append({
                "标题": data["标题"],
                "卖点": "、".join(data["卖点"]),
                "小红书文案": data["小红书文案"]
            })
            progress.progress((i + 1) / len(uploaded_files))
        st.success("全部生成完成！")

        # 把收集到的结果做成表格，提供下载
        df = pd.DataFrame(results)
        output = io.BytesIO()
        df.to_excel(output, index=False)
        st.download_button(
            "📥 下载 Excel 表格",
            data=output.getvalue(),
            file_name="商品文案.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )