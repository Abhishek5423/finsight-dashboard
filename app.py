"""FinSight Financial Performance Analytics — Live MySQL + Python Interactive Dashboard."""

import os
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
# FinSight Executive Navy & Teal Styling
# ---------------------------------------------------------------------------
NAVY = "#0F2540"
TEAL = "#20A39E"
BLUE = "#3B82F6"
AMBER = "#F59E0B"
RED = "#EF4444"
SLATE = "#64748B"

st.markdown(
    f"""
    <style>
        .stApp {{ background-color: #F4F6F9; }}
        .finsight-header {{
            background: {NAVY};
            padding: 18px 24px;
            border-radius: 10px;
            border-bottom: 4px solid {TEAL};
            margin-bottom: 18px;
        }}
        .finsight-title {{
            color: #FFFFFF;
            font-size: 26px;
            font-weight: 700;
            margin: 0;
        }}
        .finsight-sub {{
            color: #5EEAD4;
            font-size: 13px;
            margin: 2px 0 0 0;
        }}
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
        }}
        div[data-testid="stMetricLabel"] {{
            color: {SLATE};
            font-weight: 600;
        }}
        div[data-testid="stMetricValue"] {{
            color: {NAVY};
            font-weight: 700;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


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
    engine = create_engine(url, pool_pre_ping=True)
    query = f"SELECT * FROM `{table}`"
    return pd.read_sql(query, engine)


def standardize_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower() for c in df.columns]
    if "year" in df.columns and "fiscal_year" not in df.columns:
        df["fiscal_year"] = df["year"]
    for num_col in ["revenue", "cost_of_revenue", "gross_profit", "operating_expenses", "operating_income", "net_income"]:
        if num_col not in df.columns:
            df[num_col] = 0.0
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce").fillna(0.0)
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
# Sidebar: Data Connection & Navigation
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🔌 Data Connection")
    source_mode = st.radio("Data Source", ["Live MySQL Server", "Upload CSV (Preview)"], index=0)

    df = None
    if source_mode == "Live MySQL Server":
        host = st.text_input("MySQL Host", value=os.getenv("MYSQL_HOST", "localhost"))
        port = st.text_input("Port", value=os.getenv("MYSQL_PORT", "3306"))
        user = st.text_input("User", value=os.getenv("MYSQL_USER", "root"))
        password = st.text_input("Password", value=os.getenv("MYSQL_PASSWORD", ""), type="password")
        database = st.text_input("Database", value=os.getenv("MYSQL_DATABASE", "finsight_db"))
        table = st.text_input("Table", value="finsight_cleaned_financial_data")

        if st.button("🔄 Refresh Live Data", use_container_width=True):
            st.cache_data.clear()

        try:
            df = standardize_df(load_from_mysql(host, port, user, password, database, table))
            st.success(f"Connected: {len(df):,} rows live from MySQL")
        except Exception as exc:
            st.error(f"MySQL connection failed: {exc}")
            st.info("Start MySQL & run `python load_to_mysql.py <your_csv>`, or switch to 'Upload CSV (Preview)' above.")
    else:
        uploaded = st.file_uploader("Upload FinSight_Cleaned_Financial_Data.csv", type=["csv"])
        if uploaded is not None:
            df = standardize_df(pd.read_csv(uploaded))
            st.success(f"Loaded {len(df):,} rows from CSV")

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
    st.warning("Connect your MySQL server in the left sidebar (or upload your CSV) to display the dashboard.")
    st.stop()

# ---------------------------------------------------------------------------
# Global Filter Bar (Synced across all 3 pages)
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

# Core Aggregated Metrics
tot_rev = filtered["revenue"].sum()
tot_cogs = filtered["cost_of_revenue"].sum()
tot_gp = filtered["gross_profit"].sum()
tot_opex = filtered["operating_expenses"].sum()
tot_opinc = filtered["operating_income"].sum()
tot_ni = filtered["net_income"].sum()

gp_margin = safe_div(tot_gp, tot_rev)
op_margin = safe_div(tot_opinc, tot_rev)
ni_margin = safe_div(tot_ni, tot_rev)

# YoY Revenue Growth % (latest selected year vs prior year)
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
    k5.metric("Gross Profit Margin %", f"{gp_margin:.2f}%")
    k6.metric("Net Profit Margin %", f"{ni_margin:.2f}%")

    c1, c2 = st.columns(2)
    with c1:
        fig_margin = go.Figure()
        fig_margin.add_trace(
            go.Scatter(
                x=yearly["fiscal_year"],
                y=yearly["gp_margin_pct"],
                mode="lines+markers+text",
                name="Gross Profit Margin %",
                line=dict(color=NAVY, width=3),
                text=[f"{v:.1f}%" for v in yearly["gp_margin_pct"]],
                textposition="top center",
            )
        )
        fig_margin.add_trace(
            go.Scatter(
                x=yearly["fiscal_year"],
                y=yearly["ni_margin_pct"],
                mode="lines+markers+text",
                name="Net Profit Margin %",
                line=dict(color=TEAL, width=3),
                text=[f"{v:.1f}%" for v in yearly["ni_margin_pct"]],
                textposition="bottom center",
            )
        )
        fig_margin.update_layout(
            title="Gross & Net Profit Margin Trend",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=50, b=20),
            yaxis_title="Margin (%)",
            legend=dict(orientation="h", y=1.08),
        )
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
            title="Top Companies by Operating Income",
            color_discrete_sequence=[NAVY],
            text=top_op["operating_income"].apply(fmt_currency),
        )
        fig_op.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis_title="",
            yaxis_title="",
        )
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
            x="fiscal_year",
            y="revenue",
            markers=True,
            title="Total Revenue Trend by Year",
            color_discrete_sequence=[NAVY],
        )
        fig_rev.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_rev, use_container_width=True)

        fig_rc = go.Figure()
        fig_rc.add_trace(go.Bar(x=yearly["fiscal_year"], y=yearly["revenue"], name="Total Revenue", marker_color=NAVY))
        fig_rc.add_trace(go.Bar(x=yearly["fiscal_year"], y=yearly["cost_of_revenue"], name="Cost of Revenue", marker_color=TEAL))
        fig_rc.update_layout(
            barmode="group",
            title="Total Revenue vs. Cost of Revenue",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=50, b=20),
            legend=dict(orientation="h", y=1.08),
        )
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
            title="Top 20 Companies by Total Revenue",
            color_discrete_sequence=[TEAL],
            text=top_rev["revenue"].apply(fmt_currency),
            height=700,
        )
        fig_crev.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis_title="",
            yaxis_title="",
        )
        st.plotly_chart(fig_crev, use_container_width=True)

# ---------------------------------------------------------------------------
# PAGE 3: Profitability & Company Benchmarking
# ---------------------------------------------------------------------------
else:
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Operating Income", fmt_currency(tot_opinc))
    k2.metric("Operating Expenses", fmt_currency(tot_opex))
    k3.metric("Net Income", fmt_currency(tot_ni))
    k4.metric("Gross Profit Margin %", f"{gp_margin:.2f}%")
    k5.metric("Operating Margin %", f"{op_margin:.2f}%")
    k6.metric("Net Profit Margin %", f"{ni_margin:.2f}%")

    c1, c2 = st.columns(2)
    with c1:
        fig_prof = go.Figure()
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"], y=yearly["gross_profit"], name="Gross Profit", marker_color=NAVY))
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"], y=yearly["operating_income"], name="Operating Income", marker_color=TEAL))
        fig_prof.add_trace(go.Bar(x=yearly["fiscal_year"], y=yearly["net_income"], name="Net Income", marker_color=BLUE))
        fig_prof.update_layout(
            barmode="group",
            title="Profitability Breakdown by Year",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=50, b=20),
            legend=dict(orientation="h", y=1.08),
        )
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
        # Clamp extreme negative outliers for clean scatter readability
        plot_sc = scorecard[(scorecard["Net Margin %"] >= -100) & (scorecard["Net Margin %"] <= 100)]
        fig_sc = px.scatter(
            plot_sc,
            x="revenue",
            y="Net Margin %",
            color="business_country",
            hover_name="company_name",
            hover_data=["ticker", "operating_income", "net_income"],
            title="Revenue vs. Net Profit Margin by Company (-100% to +100%)",
            color_discrete_sequence=[NAVY, TEAL, BLUE, AMBER, RED],
        )
        fig_sc.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_sc, use_container_width=True)

    st.subheader("Company Profitability Scorecard")
    st.dataframe(scorecard, use_container_width=True, hide_index=True)

    # Detailed single-company P&L drill-down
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
