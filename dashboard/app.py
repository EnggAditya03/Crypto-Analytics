"""
Streamlit Dashboard - Crypto Data Analytics (Interactive Edition)
=================================================================
Live-updating dashboard with fresh API data on every refresh.
"""

import sys, time
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timezone

from scripts.store_data import query_all_data, query_latest_prices, DB_PATH
from scripts.fetch_data import fetch_crypto_data
from scripts.transform_data import transform_crypto_data
from scripts.store_data import store_dataframe, initialize_database

# Page config
st.set_page_config(
    page_title="Crypto Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Premium CSS
# ---------------------------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

.stApp { font-family: 'Inter', sans-serif; }

/* Animated gradient header */
.hero-header {
    text-align: center;
    padding: 30px 0 15px 0;
    animation: fadeIn 0.8s ease-out;
}
@keyframes fadeIn { from { opacity: 0; transform: translateY(-10px); } to { opacity: 1; transform: translateY(0); } }

.hero-header h1 {
    font-size: 2.4rem;
    font-weight: 800;
    background: linear-gradient(135deg, #00d2ff 0%, #7b2ff7 50%, #ff6b6b 100%);
    background-size: 200% 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradientShift 3s ease infinite;
}
@keyframes gradientShift { 0%,100% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } }

.hero-header p { color: #8892b0; font-size: 1rem; }

/* Pulse dot for live indicator */
.live-dot {
    display: inline-block;
    width: 10px; height: 10px;
    background: #00e676;
    border-radius: 50%;
    margin-right: 6px;
    animation: pulse 1.5s infinite;
}
@keyframes pulse { 0%,100% { opacity: 1; box-shadow: 0 0 0 0 rgba(0,230,118,0.7); } 50% { opacity: 0.7; box-shadow: 0 0 0 8px rgba(0,230,118,0); } }

/* KPI cards */
.kpi-card {
    background: linear-gradient(135deg, #0f0f23 0%, #1a1a3e 100%);
    border-radius: 16px;
    padding: 20px;
    border: 1px solid rgba(255,255,255,0.06);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
    transition: transform 0.3s ease, box-shadow 0.3s ease;
    animation: slideUp 0.6s ease-out;
}
.kpi-card:hover { transform: translateY(-4px); box-shadow: 0 12px 40px rgba(123,47,247,0.3); }
@keyframes slideUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }

.kpi-coin { font-size: 0.8rem; color: #8892b0; text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 4px; }
.kpi-price { font-size: 1.8rem; font-weight: 700; color: #ffffff; margin: 4px 0; }
.kpi-change { font-size: 1rem; font-weight: 600; }
.kpi-up { color: #00e676; }
.kpi-down { color: #ff5252; }
.kpi-vol { font-size: 0.75rem; color: #5a6580; margin-top: 6px; }

/* Section headers */
.section-title {
    font-size: 1.3rem;
    font-weight: 600;
    color: #ccd6f6;
    margin: 20px 0 10px 0;
    padding-left: 12px;
    border-left: 3px solid #7b2ff7;
}

/* Ticker tape */
.ticker-wrap {
    width: 100%;
    overflow: hidden;
    background: linear-gradient(90deg, #0a0a1a, #111133, #0a0a1a);
    padding: 10px 0;
    border-radius: 10px;
    margin: 10px 0 20px 0;
}
.ticker {
    display: inline-block;
    white-space: nowrap;
    animation: tickerScroll 20s linear infinite;
}
@keyframes tickerScroll { 0% { transform: translateX(0); } 100% { transform: translateX(-50%); } }
.ticker-item {
    display: inline-block;
    padding: 0 30px;
    font-size: 0.9rem;
    color: #e0e0e0;
    font-weight: 500;
}
.ticker-item .sym { color: #7b2ff7; font-weight: 700; }
.ticker-item .up { color: #00e676; }
.ticker-item .dn { color: #ff5252; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Live data fetch on every load
# ---------------------------------------------------------------------------
def fetch_live_and_store():
    """Fetch fresh data from API and store it — called on each page load."""
    try:
        raw = fetch_crypto_data()
        df = transform_crypto_data(raw)
        initialize_database()
        store_dataframe(df)
        return df, True
    except Exception as e:
        return None, False

# Always fetch fresh data on load
with st.spinner("Fetching live crypto prices..."):
    live_df, fetch_ok = fetch_live_and_store()

# Load all historical data
df_all = query_all_data()
if not df_all.empty:
    df_all["timestamp"] = pd.to_datetime(df_all["timestamp"])

latest = query_latest_prices()
if not latest.empty:
    latest["timestamp"] = pd.to_datetime(latest["timestamp"])

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
status_html = '<span class="live-dot"></span> LIVE' if fetch_ok else '⚠ CACHED'
st.markdown(f"""
<div class="hero-header">
    <h1>Crypto Analytics Dashboard</h1>
    <p>{status_html} &nbsp;|&nbsp; Last updated: {datetime.now().strftime("%H:%M:%S")} &nbsp;|&nbsp; {len(df_all)} records in database</p>
</div>
""", unsafe_allow_html=True)

if df_all.empty:
    st.error("No data available. Check your internet connection and try again.")
    st.stop()

# ---------------------------------------------------------------------------
# Scrolling ticker tape
# ---------------------------------------------------------------------------
if not latest.empty:
    ticker_items = ""
    for _, r in latest.iterrows():
        chg = r.get("pct_change_24h", 0) or 0
        cls = "up" if chg >= 0 else "dn"
        arrow = "▲" if chg >= 0 else "▼"
        ticker_items += f'<span class="ticker-item"><span class="sym">{r["symbol"].upper()}</span> ${r["price_usd"]:,.2f} <span class="{cls}">{arrow} {abs(chg):.2f}%</span></span>'
    st.markdown(f'<div class="ticker-wrap"><div class="ticker">{ticker_items}{ticker_items}</div></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ Controls")

    if st.button("🔄 Refresh Data", use_container_width=True, type="primary"):
        st.rerun()

    auto_refresh = st.toggle("Auto-refresh (60s)", value=False)

    st.markdown("---")
    available_coins = sorted(df_all["coin_id"].unique().tolist())
    selected_coins = st.multiselect("Select Coins", options=available_coins, default=available_coins)

    st.markdown("---")
    chart_theme = st.selectbox("Chart Theme", ["plotly_dark", "plotly", "seaborn", "ggplot2"])

    st.markdown("---")
    st.markdown(f"**Records:** {len(df_all):,}")
    st.markdown(f"**Coins:** {df_all['coin_id'].nunique()}")
    st.markdown(f"**Snapshots:** {df_all['timestamp'].nunique()}")

# Auto-refresh logic
if auto_refresh:
    time.sleep(60)
    st.rerun()

# Filter data
filtered = df_all[df_all["coin_id"].isin(selected_coins)].copy()
latest_f = latest[latest["coin_id"].isin(selected_coins)].copy() if not latest.empty else pd.DataFrame()

# ---------------------------------------------------------------------------
# KPI Cards
# ---------------------------------------------------------------------------
if not latest_f.empty:
    cols = st.columns(min(len(latest_f), 4))
    for i, (_, r) in enumerate(latest_f.head(4).iterrows()):
        chg = r.get("pct_change_24h", 0) or 0
        cls = "kpi-up" if chg >= 0 else "kpi-down"
        arrow = "▲" if chg >= 0 else "▼"
        vol = r.get("total_volume", 0) or 0
        with cols[i]:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-coin">{r['symbol'].upper()} / USD</div>
                <div class="kpi-price">${r['price_usd']:,.2f}</div>
                <div class="kpi-change {cls}">{arrow} {abs(chg):.2f}% (24h)</div>
                <div class="kpi-vol">Vol: ${vol:,.0f}</div>
            </div>
            """, unsafe_allow_html=True)

    # Second row if more than 4 coins
    if len(latest_f) > 4:
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        cols2 = st.columns(min(len(latest_f) - 4, 4))
        for i, (_, r) in enumerate(latest_f.iloc[4:8].iterrows()):
            chg = r.get("pct_change_24h", 0) or 0
            cls = "kpi-up" if chg >= 0 else "kpi-down"
            arrow = "▲" if chg >= 0 else "▼"
            vol = r.get("total_volume", 0) or 0
            with cols2[i]:
                st.markdown(f"""
                <div class="kpi-card">
                    <div class="kpi-coin">{r['symbol'].upper()} / USD</div>
                    <div class="kpi-price">${r['price_usd']:,.2f}</div>
                    <div class="kpi-change {cls}">{arrow} {abs(chg):.2f}% (24h)</div>
                    <div class="kpi-vol">Vol: ${vol:,.0f}</div>
                </div>
                """, unsafe_allow_html=True)

st.markdown("<div style='height:20px'></div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Price Trends
# ---------------------------------------------------------------------------
st.markdown('<div class="section-title">📈 Price Trends Over Time</div>', unsafe_allow_html=True)

if not filtered.empty and filtered["timestamp"].nunique() > 1:
    # Normalize prices to % change from first value for fair comparison
    view_mode = st.radio("View Mode", ["Absolute Price (USD)", "Normalized (% change)"], horizontal=True)

    if view_mode == "Normalized (% change)":
        norm_df = filtered.copy()
        first_prices = norm_df.groupby("coin_id")["price_usd"].transform("first")
        norm_df["pct_from_start"] = ((norm_df["price_usd"] - first_prices) / first_prices) * 100
        fig = px.line(norm_df, x="timestamp", y="pct_from_start", color="name",
                      labels={"pct_from_start": "Change (%)", "timestamp": ""}, template=chart_theme)
    else:
        fig = px.line(filtered, x="timestamp", y="price_usd", color="name",
                      labels={"price_usd": "Price (USD)", "timestamp": ""}, template=chart_theme)

    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter"), hovermode="x unified", height=420,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_traces(line=dict(width=2.5))
    st.plotly_chart(fig, use_container_width=True)
elif not filtered.empty:
    st.info("Run the pipeline a few more times to see trend lines. Only 1 snapshot available so far.")

# ---------------------------------------------------------------------------
# Two-column charts
# ---------------------------------------------------------------------------
col1, col2 = st.columns(2)

with col1:
    st.markdown('<div class="section-title">🏆 Market Cap Ranking</div>', unsafe_allow_html=True)
    if not latest_f.empty and "market_cap" in latest_f.columns:
        mc_df = latest_f.sort_values("market_cap", ascending=True).copy()
        mc_df["market_cap_b"] = mc_df["market_cap"] / 1e9
        fig_mc = px.bar(mc_df, x="market_cap_b", y="name", orientation="h",
                        color="market_cap_b", color_continuous_scale="Plasma",
                        labels={"market_cap_b": "Market Cap ($B)", "name": ""},
                        template=chart_theme)
        fig_mc.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                             font=dict(family="Inter"), showlegend=False,
                             coloraxis_showscale=False, height=380)
        st.plotly_chart(fig_mc, use_container_width=True)

with col2:
    st.markdown('<div class="section-title">📊 24h Price Change</div>', unsafe_allow_html=True)
    if not latest_f.empty and "pct_change_24h" in latest_f.columns:
        chg_df = latest_f.sort_values("pct_change_24h", ascending=True).copy()
        chg_df["color"] = chg_df["pct_change_24h"].apply(lambda x: "#00e676" if x >= 0 else "#ff5252")
        fig_chg = go.Figure(go.Bar(
            x=chg_df["pct_change_24h"], y=chg_df["name"], orientation="h",
            marker_color=chg_df["color"],
            text=chg_df["pct_change_24h"].apply(lambda x: f"{x:+.2f}%"), textposition="outside",
        ))
        fig_chg.update_layout(template=chart_theme, plot_bgcolor="rgba(0,0,0,0)",
                              paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter"),
                              height=380, xaxis_title="Change (%)")
        st.plotly_chart(fig_chg, use_container_width=True)

# ---------------------------------------------------------------------------
# Volume Treemap + Radar
# ---------------------------------------------------------------------------
col3, col4 = st.columns(2)

with col3:
    st.markdown('<div class="section-title">💰 Volume Treemap</div>', unsafe_allow_html=True)
    if not latest_f.empty and "total_volume" in latest_f.columns:
        fig_vol = px.treemap(latest_f, path=["name"], values="total_volume",
                             color="pct_change_24h",
                             color_continuous_scale=["#ff5252", "#333", "#00e676"],
                             color_continuous_midpoint=0, template=chart_theme)
        fig_vol.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                              font=dict(family="Inter"), height=380)
        st.plotly_chart(fig_vol, use_container_width=True)

with col4:
    st.markdown('<div class="section-title">🎯 Multi-Metric Radar</div>', unsafe_allow_html=True)
    if not latest_f.empty:
        # Normalize metrics to 0-100 scale for radar
        radar_df = latest_f[["name", "price_usd", "market_cap", "total_volume", "pct_change_24h"]].copy()
        for c in ["price_usd", "market_cap", "total_volume"]:
            if c in radar_df.columns:
                mx = radar_df[c].max()
                radar_df[c + "_n"] = (radar_df[c] / mx * 100) if mx > 0 else 0

        radar_df["change_n"] = radar_df["pct_change_24h"].clip(-10, 10).apply(lambda x: (x + 10) * 5)
        categories = ["Price", "Market Cap", "Volume", "24h Change"]

        fig_radar = go.Figure()
        radar_colors = [
            ("#66c2a5", "rgba(102,194,165,0.15)"),
            ("#fc8d62", "rgba(252,141,98,0.15)"),
            ("#8da0cb", "rgba(141,160,203,0.15)"),
            ("#e78ac3", "rgba(231,138,195,0.15)"),
            ("#a6d854", "rgba(166,216,84,0.15)"),
        ]
        for i, (_, r) in enumerate(radar_df.head(5).iterrows()):
            vals = [r.get("price_usd_n", 0), r.get("market_cap_n", 0),
                    r.get("total_volume_n", 0), r.get("change_n", 50)]
            line_c, fill_c = radar_colors[i % len(radar_colors)]
            fig_radar.add_trace(go.Scatterpolar(
                r=vals + [vals[0]], theta=categories + [categories[0]],
                fill="toself", name=r["name"], fillcolor=fill_c,
                line=dict(color=line_c, width=2),
            ))
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100], showticklabels=False),
                       bgcolor="rgba(0,0,0,0)"),
            template=chart_theme, plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter"),
            height=380, showlegend=True, legend=dict(font=dict(size=10)),
        )
        st.plotly_chart(fig_radar, use_container_width=True)

# ---------------------------------------------------------------------------
# Dominance Pie + Scatter
# ---------------------------------------------------------------------------
col5, col6 = st.columns(2)

with col5:
    st.markdown('<div class="section-title">🥧 Market Dominance</div>', unsafe_allow_html=True)
    if not latest_f.empty and "market_cap" in latest_f.columns:
        fig_pie = px.pie(latest_f, values="market_cap", names="name",
                         color_discrete_sequence=px.colors.sequential.Plasma_r,
                         template=chart_theme, hole=0.45)
        fig_pie.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                              font=dict(family="Inter"), height=380,
                              legend=dict(font=dict(size=10)))
        fig_pie.update_traces(textinfo="percent+label", textfont_size=11)
        st.plotly_chart(fig_pie, use_container_width=True)

with col6:
    st.markdown('<div class="section-title">🔬 Volume vs Market Cap</div>', unsafe_allow_html=True)
    if not latest_f.empty:
        fig_sc = px.scatter(latest_f, x="market_cap", y="total_volume", size="price_usd",
                            color="pct_change_24h", hover_name="name",
                            color_continuous_scale=["#ff5252", "#888", "#00e676"],
                            color_continuous_midpoint=0, size_max=50,
                            labels={"market_cap": "Market Cap", "total_volume": "24h Volume"},
                            template=chart_theme)
        fig_sc.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                             font=dict(family="Inter"), height=380)
        st.plotly_chart(fig_sc, use_container_width=True)

# ---------------------------------------------------------------------------
# Data Table
# ---------------------------------------------------------------------------
st.markdown('<div class="section-title">📋 Raw Data Explorer</div>', unsafe_allow_html=True)
with st.expander("Show Data Table", expanded=False):
    display_df = filtered.sort_values("timestamp", ascending=False)
    st.dataframe(display_df, use_container_width=True, height=400)

    csv = display_df.to_csv(index=False)
    st.download_button("📥 Download CSV", csv, "crypto_data.csv", "text/csv")

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#5a6580;font-size:0.8rem;padding:10px 0;'>"
    "Built with Streamlit & Plotly | Data from CoinGecko API | Auto-refreshes with live market data"
    "</div>", unsafe_allow_html=True,
)
