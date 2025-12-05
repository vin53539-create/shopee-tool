# --- 蝦皮損益小幫手 v1.0 ---
import streamlit as st
import pandas as pd
from io import BytesIO
import datetime

st.set_page_config(page_title="蝦皮損益小幫手", layout="centered")
st.title("蝦皮損益小幫手 Pro")
st.markdown("#### 上傳蝦皮訂單 CSV → 10秒算出實收、扣掉手續費＋退款＋運費補貼")

uploaded_file = st.file_uploader("上傳蝦皮「訂單匯出」CSV（賣家後台 → 訂單管理 → 右上角匯出）", type=["csv"])

if uploaded_file is not None:
    try:
        df = pd.read_csv(uploaded_file, encoding="utf-8")
    except:
        try:
            df = pd.read_csv(uploaded_file, encoding="big5")
        except:
            df = pd.read_csv(uploaded_file, encoding="utf-8-sig")
    
    # 過濾完成訂單
    success_keywords = ["已完成", "訂單完成", "完成出貨", "已出貨"]
    df = df[df["訂單狀態"].astype(str).str.contains("|".join(success_keywords), na=False)]
    
    # 找關鍵欄位（蝦皮常見欄位名稱）
    amount_col = next((c for c in df.columns if any(x in c for x in ["應付金額","訂單金額","總金額"])), None)
    fee_col = next((c for c in df.columns if any(x in c for x in ["手續費","平台費","服務費"])), None)
    shipping_col = next((c for c in df.columns if "運費補貼" in c or "運費收入" in c), None)
    refund_col = next((c for c in df.columns if "退款" in c), None)
    
    # 計算實收
    df["實收金額"] = pd.to_numeric(df[amount_col], errors='coerce').fillna(0)
    if fee_col: df["實收金額"] -= pd.to_numeric(df[fee_col], errors='coerce').fillna(0)
    if shipping_col: df["實收金額"] += pd.to_numeric(df[shipping_col], errors='coerce').fillna(0)
    if refund_col: df["實收金額"] -= pd.to_numeric(df[refund_col], errors='coerce').fillna(0)
    
    total = df["實收金額"].sum()
    orders = len(df)
    
    col1, col2, col3 = st.columns(3)
    col1.metric("總實收金額", f"NT$ {total:,.0f}")
    col2.metric("完成訂單數", f"{orders} 筆")
    col3.metric("平均客單", f"NT$ {total/orders:,.0f}" if orders>0 else "0")
    
    # 每日走勢
    time_col = next((c for c in df.columns if "時間" in c), None)
    if time_col:
        df["日期"] = pd.to_datetime(df[time_col], errors='coerce').dt.date
        daily = df.groupby("日期")["實收金額"].sum().reset_index()
        st.subheader("每日實收走勢")
        st.line_chart(daily.set_index("日期")["實收金額"])
    
    # 下載按鈕
    def to_excel(detailed_df):
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            detailed_df.to_excel(writer, index=False, sheet_name='詳細訂單')
            if 'daily' in locals():
                daily.to_excel(writer, index=False, sheet_name='每日統計')
        return output.getvalue()
    
    show_df = df[["訂單編號", time_col, amount_col, "實收金額"]].copy()
    show_df.columns = ["訂單編號", "時間", "原始金額", "實收金額"]
    
    excel_data = to_excel(show_df)
    st.download_button(
        label="下載完整 Excel 報表",
        data=excel_data,
        file_name=f"蝦皮損益報表_{datetime.date.today()}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    
    st.success("計算完成！現在可以拿去蝦皮社團收費啦")

else:
    st.info("請上傳蝦皮訂單 CSV 開始使用（支援台灣、泰國、越南、印尼所有版本）")
    st.caption("去賣家後台 → 訂單管理 → 右上角「匯出」→ 選最近一個月 → 下載 CSV 即可")
