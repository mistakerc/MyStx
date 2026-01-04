import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
from datetime import datetime

# 頁面設定：適合手機，變成PWA
st.set_page_config(
    page_title="我的投資組合",
    page_icon="📈",
    layout="centered",
    initial_sidebar_state="expanded",
)

# 標題與說明
st.title("📈 我的投資組合追蹤器")
st.markdown("_個人專用 • 手機友好 • 自動更新價格_")

# 初始化投資組合（存在瀏覽器會話中）
if "portfolio" not in st.session_state:
    st.session_state.portfolio = []  # [{"ticker": "AAPL", "shares": 10, "name": "Apple"}]

# 取得最新價格
def get_price(ticker):
    try:
        data = yf.Ticker(ticker).history(period="2d")
        if len(data) >= 2:
            current = data["Close"].iloc[-1]
            previous = data["Close"].iloc[-2]
            change = current - previous
            change_pct = (change / previous) * 100
            return round(current, 2), round(change, 2), round(change_pct, 2)
        elif len(data) == 1:
            current = data["Close"].iloc[-1]
            return round(current, 2), 0, 0
        else:
            return None, None, None
    except:
        return None, None, None

# 側邊欄：新增投資項目
with st.sidebar:
    st.header("➕ 新增投資")
    ticker = st.text_input("代碼（例如：AAPL、2330.TW、BTC-USD）").upper().strip()
    name = st.text_input("名稱（選填，例如：台積電）")
    shares = st.number_input("持有數量（股數/單位）", min_value=0.001, step=0.001, format="%.4f")
    
    if st.button("加入組合") and ticker:
        # 避免重複加入
        if any(item["ticker"] == ticker for item in st.session_state.portfolio):
            st.warning("此代碼已存在！")
        else:
            st.session_state.portfolio.append({
                "ticker": ticker,
                "name": name or ticker,
                "shares": shares
            })
            st.success(f"已加入 {ticker}")
            st.rerun()

# 主畫面：刷新價格按鈕
if st.session_state.portfolio:
    if st.button("🔄 刷新最新價格", type="primary", use_container_width=True):
        with st.spinner("正在更新所有價格..."):
            for item in st.session_state.portfolio:
                price, change, change_pct = get_price(item["ticker"])
                item["price"] = price
                item["change"] = change
                item["change_pct"] = change_pct
                item["value"] = price * item["shares"] if price else 0

# 顯示投資組合
if st.session_state.portfolio:
    df = pd.DataFrame(st.session_state.portfolio)
    
    # 計算價值
    df["目前價格"] = df.apply(lambda row: row.get("price", None), axis=1)
    df["漲跌"] = df.apply(lambda row: row.get("change", 0), axis=1)
    df["漲跌%"] = df.apply(lambda row: row.get("change_pct", 0), axis=1)
    df["總價值"] = df["目前價格"] * df["shares"]
    
    # 格式化顯示
    display_df = df[["name", "ticker", "shares", "目前價格", "漲跌", "漲跌%", "總價值"]].copy()
    display_df.columns = ["項目名稱", "代碼", "持有數量", "目前價格", "漲跌", "漲跌%", "總價值"]
    
    # 顏色標示漲跌
    def color_change(val):
        if isinstance(val, (int, float)):
            if val > 0:
                return "color: #00C853"
            elif val < 0:
                return "color: #D50000"
        return ""
    
    styled_df = display_df.style.format({
        "目前價格": "${:,.2f}",
        "漲跌": "{:+.2f}",
        "漲跌%": "{:+.2f}%",
        "總價值": "${:,.2f}",
        "持有數量": "{:,.4f}"
    }).applymap(color_change, subset=["漲跌", "漲跌%"])
    
    st.dataframe(styled_df, use_container_width=True, hide_index=True)
    
    # 總價值統計
    total_value = df["總價值"].sum()
    col1, col2 = st.columns(2)
    with col1:
        st.metric("總組合價值", f"${total_value:,.2f}")
    with col2:
        st.caption(f"更新時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")

    # 分配圓餅圖
    if total_value > 0:
        fig = px.pie(
            df, 
            values="總價值", 
            names="name", 
            hole=0.4,  # 甜甜圈圖，更美觀
            color_discrete_sequence=px.colors.qualitative.Bold
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(title="組合分配比例", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    # 刪除功能
    st.write("### 刪除項目")
    cols = st.columns(3)
    for i, item in enumerate(st.session_state.portfolio):
        with cols[i % 3]:
            if st.button(f"❌ {item['name']} ({item['ticker']})", key=f"del_{i}", use_container_width=True):
                st.session_state.portfolio.pop(i)
                st.rerun()

else:
    st.info("👆 請從左側選單新增你的第一筆投資項目")
    st.markdown("### 支援類型範例：\n- 美股：AAPL, TSLA\n- 台股：2330.TW, 2317.TW\n- 加密貨幣：BTC-USD, ETH-USD\n- ETF：SPY, QQQ")

# 底部
st.markdown("---")
st.caption("資料來源：Yahoo Finance • 僅供個人參考")