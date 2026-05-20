import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# 页面配置
st.set_page_config(
    page_title="A/H/美股自选股行情 Dashboard",
    page_icon="📈",
    layout="wide"
)

# 标题
st.title("📈 A/H/美股自选股行情 Dashboard")

# 侧边栏 - 自选股管理
st.sidebar.header("⚙️ 设置")

# 默认自选股列表 (示例)
default_stocks = {
    "A股": ["600519.SS", "000858.SZ", "300750.SZ"],  # 贵州茅台, 五粮液, 宁德时代
    "港股": ["0700.HK", "9988.HK", "3690.HK"],       # 腾讯, 阿里, 美团
    "美股": ["AAPL", "GOOGL", "MSFT", "TSLA", "NVDA"]  # 苹果, 谷歌, 微软, 特斯拉, 英伟达
}

# 从 session state 获取或初始化自选股
if 'watchlist' not in st.session_state:
    st.session_state.watchlist = default_stocks.copy()

# 侧边栏 - 添加股票
st.sidebar.subheader("➕ 添加股票")
market_type = st.sidebar.selectbox("选择市场", ["A股", "港股", "美股"])
new_stock = st.sidebar.text_input(f"输入{market_type}股票代码")

if st.sidebar.button("添加"):
    if new_stock:
        if market_type not in st.session_state.watchlist:
            st.session_state.watchlist[market_type] = []
        if new_stock not in st.session_state.watchlist[market_type]:
            st.session_state.watchlist[market_type].append(new_stock)
            st.sidebar.success(f"已添加 {new_stock}")
        else:
            st.sidebar.warning("该股票已在列表中")

# 侧边栏 - 删除股票
st.sidebar.subheader("🗑️ 删除股票")
stocks_to_remove = []
for market, stocks in st.session_state.watchlist.items():
    for stock in stocks:
        if st.sidebar.checkbox(f"{stock} ({market})", key=f"remove_{stock}"):
            stocks_to_remove.append((market, stock))

if st.sidebar.button("删除选中"):
    for market, stock in stocks_to_remove:
        if stock in st.session_state.watchlist.get(market, []):
            st.session_state.watchlist[market].remove(stock)
            if not st.session_state.watchlist[market]:
                del st.session_state.watchlist[market]
    st.rerun()

# 侧边栏 - 重置
if st.sidebar.button("🔄 重置为默认"):
    st.session_state.watchlist = default_stocks.copy()
    st.rerun()

# 获取股票数据函数
@st.cache_data(ttl=60)
def get_stock_data(ticker, period="1d", interval="1m"):
    """获取股票行情数据"""
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period=period, interval=interval)
        info = stock.info
        
        if hist.empty:
            return None, None
        
        current_price = hist['Close'].iloc[-1]
        prev_close = hist['Open'].iloc[0] if len(hist) > 1 else hist['Close'].iloc[0]
        change = current_price - prev_close
        change_pct = (change / prev_close) * 100
        
        return hist, {
            'symbol': ticker,
            'current_price': current_price,
            'change': change,
            'change_pct': change_pct,
            'high': hist['High'].max(),
            'low': hist['Low'].min(),
            'volume': hist['Volume'].sum(),
            'name': info.get('shortName', info.get('longName', ticker))
        }
    except Exception as e:
        return None, None

# 刷新按钮
col1, col2 = st.columns([4, 1])
with col1:
    st.subheader("实时行情")
with col2:
    if st.button("🔄 刷新数据"):
        st.rerun()

# 获取所有股票数据
all_stocks_data = []
for market, stocks in st.session_state.watchlist.items():
    for stock in stocks:
        hist, data = get_stock_data(stock)
        if data:
            data['market'] = market
            all_stocks_data.append(data)

# 显示概览卡片
if all_stocks_data:
    st.markdown("---")
    
    # 按市场分组显示
    for market in ["A股", "港股", "美股"]:
        market_stocks = [s for s in all_stocks_data if s['market'] == market]
        
        if market_stocks:
            st.subheader(f"{market}行情")
            
            # 创建列来显示股票卡片
            cols = st.columns(min(len(market_stocks), 4))
            
            for idx, stock in enumerate(market_stocks):
                with cols[idx % len(cols)]:
                    # 确定涨跌颜色
                    if stock['change'] >= 0:
                        color = "green"
                        arrow = "📈"
                    else:
                        color = "red"
                        arrow = "📉"
                    
                    # 显示股票卡片
                    st.metric(
                        label=f"{arrow} {stock['symbol']}",
                        value=f"{stock['current_price']:.2f}",
                        delta=f"{stock['change_pct']:.2f}%"
                    )
                    
                    # 显示股票名称
                    if stock.get('name'):
                        st.caption(stock['name'])
    
    # 详细数据表格
    st.markdown("---")
    st.subheader("📊 详细数据")
    
    df = pd.DataFrame(all_stocks_data)
    
    # 格式化显示
    display_df = df[['market', 'symbol', 'current_price', 'change', 'change_pct', 'high', 'low', 'volume']].copy()
    display_df.columns = ['市场', '代码', '当前价', '涨跌额', '涨跌幅%', '最高价', '最低价', '成交量']
    
    # 格式化数字
    display_df['当前价'] = display_df['当前价'].apply(lambda x: f"{x:.2f}")
    display_df['涨跌额'] = display_df['涨跌额'].apply(lambda x: f"{x:+.2f}")
    display_df['涨跌幅%'] = display_df['涨跌幅%'].apply(lambda x: f"{x:+.2f}%")
    display_df['最高价'] = display_df['最高价'].apply(lambda x: f"{x:.2f}")
    display_df['最低价'] = display_df['最低价'].apply(lambda x: f"{x:.2f}")
    display_df['成交量'] = display_df['成交量'].apply(lambda x: f"{x:,.0f}")
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    # K线图
    st.markdown("---")
    st.subheader("📈 K线图")
    
    selected_stock = st.selectbox(
        "选择股票查看K线",
        options=[f"{s['symbol']} ({s['market']})" for s in all_stocks_data],
        format_func=lambda x: x
    )
    
    if selected_stock:
        symbol = selected_stock.split()[0]
        hist, _ = get_stock_data(symbol, period="5d", interval="1h")
        
        if hist is not None and not hist.empty:
            # 创建K线图
            fig = go.Figure(data=[go.Candlestick(
                x=hist.index,
                open=hist['Open'],
                high=hist['High'],
                low=hist['Low'],
                close=hist['Close'],
                name=symbol
            )])
            
            fig.update_layout(
                title=f"{symbol} K线图",
                yaxis_title='价格',
                xaxis_title='时间',
                template='plotly_dark',
                height=600
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("无法获取K线数据")
    
    # 涨跌幅排行
    st.markdown("---")
    st.subheader("🏆 涨跌幅排行")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📈 涨幅榜")
        gainers = df.nlargest(5, 'change_pct')[['symbol', 'change_pct', 'current_price']]
        gainers.columns = ['代码', '涨跌幅%', '当前价']
        gainers['涨跌幅%'] = gainers['涨跌幅%'].apply(lambda x: f"+{x:.2f}%")
        gainers['当前价'] = gainers['当前价'].apply(lambda x: f"{x:.2f}")
        st.dataframe(gainers, hide_index=True, use_container_width=True)
    
    with col2:
        st.markdown("#### 📉 跌幅榜")
        losers = df.nsmallest(5, 'change_pct')[['symbol', 'change_pct', 'current_price']]
        losers.columns = ['代码', '涨跌幅%', '当前价']
        losers['涨跌幅%'] = losers['涨跌幅%'].apply(lambda x: f"{x:.2f}%")
        losers['当前价'] = losers['当前价'].apply(lambda x: f"{x:.2f}")
        st.dataframe(losers, hide_index=True, use_container_width=True)

else:
    st.warning("暂无股票数据，请在侧边栏添加股票代码")

# 页脚
st.markdown("---")
st.caption("数据来源：Yahoo Finance | 最后更新：" + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
st.caption("⚠️ 免责声明：本Dashboard仅供学习参考，不构成投资建议")
