"""FinSight Financial Performance Analytics — Live MySQL + Auto Cloud CSV Fallback Dashboard."""

import os
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

st.set_page_config(
    page_title="FinSight | Financial Performance Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# FinSight Executive Navy & Teal Palette (Forced High-Contrast Light Theme)
# ---------------------------------------------------------------------------
NAVY = "#0F2540"
NAVY_SOFT = "#1E3A5F"
TEAL = "#20A39E"
BLUE = "#3B82F6"
AMBER = "#F59E0B"
RED = "#EF4444"
TEXT_DARK = "#0F172A"
TEXT_MUTED = "#475569"
BORDER = "#E2E8F0"
BG_PAGE = "#F4F6F9"

DEFAULT_CSV_PATH = Path(__file__).parent / "FinSight_Cleaned_Financial_Data.csv"

st.markdown(
    f"""
    <style>
        /* Force crisp light canvas & dark text even when macOS/browser is in Dark Mode */
        .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
            background-color: {BG_PAGE} !important;
            color: {TEXT_DARK} !important;
        }}
        .block-container {{
            padding-top: 1.4rem !important;
            padding-bottom: 2rem !important;
        }}
        /* Sidebar */
        [data-testid="stSidebar"] {{
            background-color: #0F2540 !important;
            border-right: 1px solid #1E3A5F;
        }}
        [data-testid="stSidebar"] * {{
            color: #F8FAFC !important;
        }}
        [data-testid="stSidebar"] input {{
            background-color: #1B365D !important;
            color: #FFFFFF !important;
            border: 1px solid #2D4F7C !important;
        }}
        [data-testid="stSidebar"] button {{
            background-color: {TEAL} !important;
            color: #FFFFFF !important;
            border: none !important;
            font-weight: 600 !important;
        }}

        /* Header Banner */
        .finsight-header {{
            background: linear-gradient(90deg, {NAVY} 0%, {NAVY_SOFT} 100%);
            padding: 18px 24px;
            border-radius: 12px;
            border-bottom: 4px solid {TEAL};
            margin-bottom: 18px;
            box-shadow: 0 4px 12px rgba(15, 37, 64, 0.12);
        }}
        .finsight-title {{
            color: #FFFFFF !important;
            font-size: 26px;
            font-weight: 700;
            margin: 0;
            letter-spacing: -0.3px;
        }}
        .finsight-sub {{
            color: #5EEAD4 !important;
            font-size: 13px;
            margin: 3px 0 0 0;
            font-weight: 500;
        }}

        /* Main Area Labels, Headings & Widget Text */
        .main h1, .main h2, .main h3, .main h4,
        [data-testid="stWidgetLabel"] p,
        [data-testid="stMarkdownContainer"] h2,
        [data-testid="stMarkdownContainer"] h3 {{
            color: {NAVY} !important;
            font-weight: 700 !important;
        }}
        [data-testid="stWidgetLabel"] label,
        [data-testid="stWidgetLabel"] p {{
            color: {TEXT_MUTED} !important;
            font-size: 12.5px !important;
            font-weight: 600 !important;
        }}

        /* Multiselect / Selectbox inputs in main area */
        .main [data-baseweb="select"] > div {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-radius: 8px !important;
            color: {TEXT_DARK} !important;
        }}
        .main [data-baseweb="select"] span,
        .main [data-baseweb="select"] input {{
            color: {TEXT_DARK} !important;
        }}
        /* Teal multiselect pills instead of default red */
        [data-baseweb="tag"] {{
            background-color: {TEAL} !important;
            color: #FFFFFF !important;
            border-radius: 6px !important;
        }}
        [data-baseweb="tag"] span {{
            color: #FFFFFF !important;
        }}

        /* KPI Metric Cards */
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-top: 3px solid {TEAL} !important;
            border-radius: 10px !important;
            padding: 14px 16px !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05) !important;
        }}
        div[data-testid="stMetricLabel"] p {{
            color: {TEXT_MUTED} !important;
            font-size: 12.5px !important;
            font-weight: 600 !important;
        }}
        div[data-testid="stMetricValue"] div {{
            color: {NAVY} !important;
            font-size: 26px !important;
            font-weight: 700 !important;
        }}

        /* Chart & Expander Cards */
        [data-testid="stPlotlyChart"] {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-radius: 12px !important;
            padding: 8px !important;
            box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05) !important;
        }}
        [data-testid="stExpander"] {{
            background-color: #FFFFFF !important;
            border: 1px solid {BORDER} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stExpander"] summary p {{
            color: {NAVY} !important;
            font-weight: 600 !important;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def get_cfg(key: str, default: str = "") -> str:
    """Read config from Streamlit Secrets first (Cloud), then env vars (Local)."""
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)


def apply_plotly_theme(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        title=dict(
            text=title,
            font=dict(size=15, color=NAVY, family="Segoe UI, Inter, Arial, sans-serif"),
            x=0.01,
            xanchor="left",
        ),
        font=dict(size=12, color=TEXT_DARK, family="Segoe UI, Inter, Arial, sans-serif"),
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        height=height,
        margin=dict(l=20, r=20, t=55, b=24),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0,
            font=dict(color=TEXT_MUTED, size=11),
        ),
        xaxis=dict(
            tickfont=dict(color=TEXT_MUTED, size=11),
            title_font=dict(color=TEXT_MUTED, size=12),
            gridcolor="#E2E8F0",
            linecolor="#CBD5E1",
        ),
        yaxis=dict(
            tickfont=dict(color=TEXT_MUTED, size=11),
            title_font=dict(color=TEXT_MUTED, size=12),
            gridcolor="#E2E8F0",
            linecolor="#CBD5E1",
        ),
    )
    return fig


def fmt_currency(val: float) -> str:
    abs_v = abs(val)
    sign = "-" if val < 0 else ""
    if abs_v >= 1e12:
        return f"{sign}${abs_v / 1e12:,.2f}T"
    if abs_v >= 1e9:
        return f"{sign}${abs_v / 1e9:,.2f}B"
    if abs_v >= 1e6:
        return f"{sign}${abs_v / 1e6:,.2f}M"
    return f"{sign}${abs_v:,.0f}"


def safe_div(num: float, den: float) -> float:
    return (num / den * 100.0) if den not in (0, None) else 0.0


@st.cache_data(ttl=300)
def load_from_mysql(host: str, port: str, user: str, password: str, database: str, table: str) -> pd.DataFrame:
    pwd = quote_plus(password)
    url = f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{database}"
    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})
    return pd.read_sql(f"SELECT * FROM `{table}`", engine)


@st.cache_data(ttl=600)
def load_local_csv(csv_path: str) -> pd.DataFrame:
    return pd.read_csv(csv_path)


def standardize_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    alias_map = {
        "fiscal_year": ["year", "fiscal_year"],
        "operating_expenses": ["operating_expenses", "operating_expense", "opex", "total_operating_expenses"],
        "cost_of_revenue": ["cost_of_revenue", "cogs", "cost_of_goods_sold"],
    }
    for canonical, candidates in alias_map.items():
        if canonical not in df.columns:
            for c in candidates:
                if c in df.columns:
                    df[canonical] = df[c]
                    break

    for num_col in ["revenue", "cost_of_revenue", "gross_profit", "operating_expenses", "operating_income", "net_income"]:
        if num_col not in df.columns:
            df[num_col] = 0.0
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0.0)

    if df["operating_expenses"].abs().sum() == 0 and df["gross_profit"].abs().sum() > 0:
        df["operating_expenses"] = df["gross_profit"] - df["operating_income"]

    for txt_col, default in [
        ("company_name", "Unknown"),
        ("ticker", "Unknown"),
        ("business_country", "Unknown"),
        ("fiscal_period", "FY"),
    ]:
        if txt_col not in df.columns:
            df[txt_col] = default
        df[txt_col] = df[txt_col].fillna(default).astype(str)

    df["fiscal_year"] = pd.to_numeric(df.get("fiscal_year", 0), errors="coerce").fillna(0).astype(int)
    return df


# ---------------------------------------------------------------------------
# Sidebar: Auto-Detect Live MySQL or Cloud CSV + Page Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🔌 Data Source")
    source_mode = st.radio(
        "Mode",
        ["Auto (MySQL → Cloud CSV)", "Live MySQL Server", "Upload CSV"],
        index=0,
    )

    df = None
    if source_mode == "Upload CSV":
        uploaded = st.file_uploader("Upload FinSight_Cleaned_Financial_Data.csv", type=["csv"])
        if uploaded is not None:
            df = standardize_df(pd.read_csv(uploaded))
            st.success(f"Loaded {len(df):,} rows from uploaded CSV")
    else:
        host = get_cfg("MYSQL_HOST", "127.0.0.1")
        port = get_cfg("MYSQL_PORT", "3306")
        user = get_cfg("MYSQL_USER", "root")
        password = get_cfg("MYSQL_PASSWORD", "")
        database = get_cfg("MYSQL_DATABASE", "finsight_db")
        table = get_cfg("MYSQL_TABLE", "finsight_cleaned_financial_data")

        if source_mode == "Live MySQL Server":
            host = st.text_input("MySQL Host", value=host)
            port = st.text_input("Port", value=port)
            user = st.text_input("User", value=user)
            password = st.text_input("Password", value=password, type="password")
            database = st.text_input("Database", value=database)
            table = st.text_input("Table", value=table)

        if st.button("🔄 Refresh Data", use_container_width=True):
            st.cache_data.clear()

        try:
            df = standardize_df(load_from_mysql(host, port, user, password, database, table))
            st.success(f"Connected: {len(df):,} rows live from MySQL")
        except Exception:
            if source_mode == "Auto (MySQL → Cloud CSV)" and DEFAULT_CSV_PATH.exists():
                df = standardize_df(load_local_csv(str(DEFAULT_CSV_PATH)))
                st.success(f"Cloud Mode: {len(df):,} rows loaded from FinSight CSV")
            else:
                st.warning("MySQL isn't reachable from here. Switch to 'Auto (MySQL → Cloud CSV)' or upload a CSV.")

    st.markdown("---")
    page = st.radio(
        "Dashboard Page",
        ["Financial Overview", "Revenue & Growth", "Profitability & Company Benchmarking"],
        index=0,
    )

# Header Banner
st.markdown(
    f"""
    <div class="finsight-header">
        <p class="finsight-title">FinSight</p>
        <p class="finsight-sub">Financial Performance Analytics &nbsp;|&nbsp; {page}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if df is None or df.empty:
    st.info("Select a data source in the left sidebar to display the dashboard.")
    st.stop()

# ---------------------------------------------------------------------------
# Global Filter Bar
# ---------------------------------------------------------------------------
f1, f2, f3, f4 = st.columns(4)
years = sorted(df["fiscal_year"].dropna().unique().tolist())
periods = sorted(df["fiscal_period"].dropna().unique().tolist())
companies = sorted(df["company_name"].dropna().unique().tolist())
countries = sorted(df["business_country"].dropna().unique().tolist())

with f1:
    sel_years = st.multiselect("Fiscal Year", years, default=years)
with f2:
    sel_periods = st.multiselect("Reporting Period", periods, default=periods)
with f3:
    sel_companies = st.multiselect("Company", companies, default=[])
with f4:
    sel_countries = st.multiselect("Country", countries, default=[])

filtered = df.copy()
if sel_years:
    filtered = filtered[filtered["fiscal_year"].isin(sel_years)]
if sel_periods:
    filtered = filtered[filtered["fiscal_period"].isin(sel_periods)]
if sel_companies:
    filtered = filtered[filtered["company_name"].isin(sel_companies)]
if sel_countries:
    filtered = filtered[filtered["business_country"].isin(sel_countries)]

if filtered.empty:
    st.info("No rows match the selected filters.")
    st.stop()

# Aggregated Metrics
tot_rev = filtered["revenue"].sum()
tot_cogs = filtered["cost_of_revenue"].sum()
tot_gp = filtered["gross_profit"].sum()
tot_opex = filtered["operating_expenses"].sum()
tot_opinc = filtered["operating_income"].sum()
tot_ni = filtered["net_income"].sum()

gp_margin = safe_div(tot_gp, tot_rev)
op_margin = safe_div(tot_opinc, tot_rev)
ni_margin = safe_div(tot_ni, tot_rev)

yearly = (
    filtered.groupby("fiscal_year", as_index=False)[
        ["revenue", "cost_of_revenue", "gross_profit", "operating_expenses", "operating_income", "net_income"]
    ]
    .sum()
    .sort_values("fiscal_year")
)
yearly["gp_margin_pct"] = yearly.apply(lambda r: safe_div(r["gross_profit"], r["revenue"]), axis=1)
yearly["op_margin_pct"] = yearly.apply(lambda r: safe_div(r["operating_income"], r["revenue"]), axis=1)
yearly["ni_margin_pct"] = yearly.apply(lambda r: safe_div(r["net_income"], r["revenue"]), axis=1)
yearly["yoy_rev_growth_pct"] = yearly["revenue"].pct_change() * 100.0
latest_yoy = yearly["yoy_rev_growth_pct"].dropna().iloc[-1] if not yearly["yoy_rev_growth_pct"].dropna().empty else 0.0

# ---------------------------------------------------------------------------
# PAGE 1: Financial Overview
# ---------------------------------------------------------------------------
if page == "Financial Overview":
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Total Revenue", fmt_currency(tot_rev))
    k2.metric("Gross Profit", fmt_currency(tot_gp))
    k3.metric("Operating Income", fmt_currency(tot_opinc))
    k4.metric("Net Income", fmt_currency(tot_ni))
    k5.metric("Gross Margin %", f"{gp_margin:.2f}%")
    k6.metric("Net Margin %", f"{ni_margin:.2f}%")

    c1, c2 = st.columns(2)
    with c1:
        fig_margin = go.Figure()
        fig_margin.add_trace(
            go.Scatter(
                x=yearly["fiscal_year"].astype(str),
                y=yearly["gp_margin_pct"],
                mode="lines+markers+text",
                name="Gross Profit Margin %",
                line=dict(color=NAVY, width=3),
                text=[f"{v:.1f}%" for v in yearly["gp_margin_pct"]],
                textposition="top center",
                textfont=dict(color=NAVY, size=11),
            )
        )
        fig_margin.add_trace(
            go.Scatter(
                x=yearly["fiscal_year"].astype(str),
                y=yearly["ni_margin_pct"],
                mode="lines+markers+text",
                name="Net Profit Margin %",
                line=dict(color=TEAL, width=3),
                text=[f"{v:.1f}%" for v in yearly["ni_margin_pct"]],
                textposition="bottom center",
                textfont=dict(color=TEAL, size=11),
            )
        )
        apply_plotly_theme(fig_margin, "Gross & Net Profit Margin Trend")
        fig_margin.update_yaxes(title_text="Margin (%)")
        st.plotly_chart(fig_margin, use_container_width=True)

    with c2:
        top_op = (
            filtered.groupby("company_name", as_index=False)["operating_income"]
            .sum()
            .sort_values("operating_income", ascending=False)
            .head(12)
            .sort_values("operating_income", ascending=True)
        )
        fig_op = px.bar(
            top_op,
            x="operating_income",
            y="company_name",
            orientation="h",
            color_discrete_sequence=[NAVY],
            text=top_op["operating_income"].apply(fmt_currency),
        )
        fig_op.update_traces(textposition="outside", textfont=dict(color=TEXT_DARK, size=10))
        apply_plotly_theme(fig_op, "Top Companies by Operating Income")
        fig_op.update_xaxes(title_text="")
        fig_op.update_yaxes(title_text="")
        st.plotly_chart(fig_op, use_container_width=True)

    st.subheader("Financial Performance Summary by Year & Period")
    summary = (
        filtered.groupby(["fiscal_year", "fiscal_period"], as_index=False)[
            ["revenue", "gross_profit", "operating_income", "net_income"]
        ]
        .sum()
        .sort_values(["fiscal_year", "fiscal_period"], ascending=[False, True])
    )
    summary["Gross Margin %"] = summary.apply(lambda r: round(safe_div(r["gross_profit"], r["revenue"]), 2), axis=1)
    summary["Net Margin %"] = summary.apply(lambda r: round(safe_div(r["net_income"], r["revenue"]), 2), axis=1)
    st.dataframe(summary, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# PAGE 2: Revenue & Growth
# ---------------------------------------------------------------------------
elif page == "Revenue & Growth":
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Revenue", fmt_currency(tot_rev))
    k2.metric("Cost of Revenue", fmt_currency(tot_cogs))
    k3.metric("Gross Profit", fmt_currency(tot_gp))
    k4.metric("Latest YoY Revenue Growth %", f"{latest_yoy:+.2f}%")

    left, right = st.columns(2)
    with left:
        fig_rev = px.line(
            yearly,
            x=yearly["fiscal_year"].astype(str),
            y="revenue",
            markers=True,
            color_discrete_sequence=[NAVY],
        )
        fig_rev.update_traces(line=dict(width=3))
        apply_plotly_theme(fig_rev, "Total Revenue Trend by Year", height=340)
        fig_rev.update_xaxes(title_text="Fiscal Year")
        fig_rev.update_yaxes(title_text="Revenue ($)")
        st.plotly_chart(fig_rev, use_container_width=True)

        fig_rc = go.Figure()
        fig_rc.add_trace(go.Bar(x=yearly["fiscal_year"].astype(str), y=yearly["revenue"], name="Total Revenue", marker_color=NAVY))
        fig_rc.add_trace(go.Bar(x=yearly["fiscal_year"].astype(str), y=yearly["cost_of_revenue"], name="Cost of Revenue", marker_color=TEAL))
        fig_rc.update_layout(barmode="group")
        apply_plotly_theme(fig_rc, "Total Revenue vs. Cost of Revenue", height=340)
        st.plotly_chart(fig_rc, use_container_width=True)

    with right:
        top_rev = (
            filtered.groupby("company_name", as_index=False)["revenue"]
            .sum()
            .sort_values("revenue", ascending=False)
            .head(20)
            .sort_values("revenue", ascending=True)
        )
        fig_crev = px.bar(
            top_rev,
            x="revenue",
            y="company_name",
            orientation="h",
            color_discrete_sequence=[TEAL],
            text=top_rev["revenue"].apply(fmt_currency),
        )
        fig_crev.update_traces(textposition="outside", textfont=dict(color=TEXT_DARK, size=10))
        apply_plotly_theme(fig_crev, "Top 20 Companies by Total Revenue", height=705)
        fig_crev.update_xaxes(title_text="")
        fig_crev.update_yaxes(title_text="")
        st.plotly_chart(fig_crev, use_container_width=True)

# ---------------------------------------------------------------------------
# PAGE 3: Profitability & Company Benchmarking
# ---------------------------------------------------------------------------
else:
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Operating Income", fmt_currency(tot_opinc))
    k2.metric("Operating Expenses", fmt_currency(tot_opex))
    k3.metric("Net Income", fmt_currency(tot_ni))
    k4.metric("Gross Margin %", f"{gp_margin:.2f}%")
    k5.metric("Operating Margin %", f"{op_margin:.2f}%")
    k6.metric("Net Margin %", f"{ni_margin:.2f}%")

    c1, c2 = st.columns(2)
    with c1:
        fig_prof = go.Figure()
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"].astype(str), y=yearly["gross_profit"], name="Gross Profit", marker_color=NAVY))
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"].astype(str), y=yearly["operating_income"], name="Operating Income", marker_color=TEAL))
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"].astype(str), y=yearly["net_income"], name="Net Income", marker_color=BLUE))
        fig_prof.update_layout(barmode="group")
        apply_plotly_theme(fig_prof, "Profitability Breakdown by Year")
        st.plotly_chart(fig_prof, use_container_width=True)

    scorecard = (
        filtered.groupby(["company_name", "ticker", "business_country"], as_index=False)[
            ["revenue", "cost_of_revenue", "gross_profit", "operating_expenses", "operating_income", "net_income"]
        ]
        .sum()
        .sort_values("revenue", ascending=False)
    )
    scorecard["Gross Margin %"] = scorecard.apply(lambda r: round(safe_div(r["gross_profit"], r["revenue"]), 2), axis=1)
    scorecard["Operating Margin %"] = scorecard.apply(lambda r: round(safe_div(r["operating_income"], r["revenue"]), 2), axis=1)
    scorecard["Net Margin %"] = scorecard.apply(lambda r: round(safe_div(r["net_income"], r["revenue"]), 2), axis=1)
    scorecard["OpEx Ratio %"] = scorecard.apply(lambda r: round(safe_div(r["operating_expenses"], r["revenue"]), 2), axis=1)

    with c2:
        plot_sc = scorecard[(scorecard["Net Margin %"] >= -100) & (scorecard["Net Margin %"] <= 100)]
        fig_sc = px.scatter(
            plot_sc,
            x="revenue",
            y="Net Margin %",
            color="business_country",
            hover_name="company_name",
            hover_data=["ticker", "operating_income", "net_income"],
            color_discrete_sequence=[NAVY, TEAL, BLUE, AMBER, RED],
        )
        apply_plotly_theme(fig_sc, "Revenue vs. Net Profit Margin (-100% to +100%)")
        fig_sc.update_layout(legend=dict(orientation="v", x=1.02, y=1, xanchor="left"))
        st.plotly_chart(fig_sc, use_container_width=True)

    st.subheader("Company Profitability Scorecard")
    st.dataframe(scorecard, use_container_width=True, hide_index=True)

    with st.expander("🔍 Detailed Company Deep-Dive (Multi-Year P&L)"):
        pick_co = st.selectbox("Select a company", scorecard["company_name"].tolist())
        co_df = (
            filtered[filtered["company_name"] == pick_co]
            .groupby(["fiscal_year", "fiscal_period"], as_index=False)[
                ["revenue", "cost_of_revenue", "gross_profit", "operating_expenses", "operating_income", "net_income"]
            ]
            .sum()
            .sort_values(["fiscal_year", "fiscal_period"])
        )
        st.dataframe(co_df, use_container_width=True, hide_index=True)