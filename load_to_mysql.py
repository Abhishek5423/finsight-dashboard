"""Load FinSight_Cleaned_Financial_Data.csv into MySQL cleanly."""

import os
import sys
from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "finsight_db")
TABLE_NAME = "finsight_cleaned_financial_data"

# Flexible column mapping so common CSV header variations load smoothly
COLUMN_ALIASES = {
    "company_name": ["company_name", "company", "Company Name"],
    "ticker": ["ticker", "symbol", "Ticker"],
    "business_country": ["business_country", "country", "Country"],
    "fiscal_year": ["fiscal_year", "year", "Year"],
    "fiscal_period": ["fiscal_period", "period", "Fiscal Period"],
    "report_date": ["report_date", "date", "Date", "filing_date"],
    "revenue": ["revenue", "total_revenue", "Revenue", "Total Revenue"],
    "cost_of_revenue": ["cost_of_revenue", "cogs", "Cost of Revenue"],
    "gross_profit": ["gross_profit", "Gross Profit"],
    "operating_expenses": ["operating_expenses", "opex", "Operating Expenses"],
    "operating_income": ["operating_income", "Operating Income"],
    "net_income": ["net_income", "Net Income"],
}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    lower_lookup = {c.strip().lower(): c for c in df.columns}
    for canonical, candidates in COLUMN_ALIASES.items():
        for cand in candidates:
            if cand.lower() in lower_lookup:
                rename_map[lower_lookup[cand.lower()]] = canonical
                break
    df = df.rename(columns=rename_map)

    if "fiscal_year" not in df.columns and "report_date" in df.columns:
        df["fiscal_year"] = pd.to_datetime(df["report_date"], errors="coerce").dt.year

    numeric_cols = [
        "revenue",
        "cost_of_revenue",
        "gross_profit",
        "operating_expenses",
        "operating_income",
        "net_income",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        else:
            df[col] = 0.0

    for col, default in [
        ("company_name", "Unknown"),
        ("ticker", "Unknown"),
        ("business_country", "Unknown"),
        ("fiscal_period", "FY"),
    ]:
        if col not in df.columns:
            df[col] = default
        else:
            df[col] = df[col].fillna(default).astype(str).str.strip()

    if "fiscal_year" in df.columns:
        df["fiscal_year"] = pd.to_numeric(df["fiscal_year"], errors="coerce").fillna(0).astype(int)

    if "report_date" in df.columns:
        df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce").dt.date

    keep_cols = [
        c
        for c in [
            "company_name",
            "ticker",
            "business_country",
            "fiscal_year",
            "fiscal_period",
            "report_date",
            "revenue",
            "cost_of_revenue",
            "gross_profit",
            "operating_expenses",
            "operating_income",
            "net_income",
        ]
        if c in df.columns
    ]
    return df[keep_cols]


def main():
    if len(sys.argv) < 2:
        print("Usage: python load_to_mysql.py <path_to_FinSight_Cleaned_Financial_Data.csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.exists():
        print(f"File not found: {csv_path}")
        sys.exit(1)

    print(f"Reading {csv_path}...")
    raw_df = pd.read_csv(csv_path)
    df = normalize_columns(raw_df)
    print(f"Normalized {len(df):,} rows across {df['company_name'].nunique():,} companies.")

    pwd = quote_plus(MYSQL_PASSWORD)
    root_url = f"mysql+pymysql://{MYSQL_USER}:{pwd}@{MYSQL_HOST}:{MYSQL_PORT}/"
    root_engine = create_engine(root_url)
    with root_engine.begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`"))

    db_url = f"mysql+pymysql://{MYSQL_USER}:{pwd}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
    engine = create_engine(db_url)

    print(f"Writing to MySQL table `{MYSQL_DATABASE}.{TABLE_NAME}`...")
    df.to_sql(TABLE_NAME, con=engine, if_exists="replace", index=False, chunksize=1000)

    with engine.connect() as conn:
        count = conn.execute(text(f"SELECT COUNT(*) FROM `{TABLE_NAME}`")).scalar()
        print(f"Success! Loaded {count:,} rows into `{MYSQL_DATABASE}.{TABLE_NAME}`.")


if __name__ == "__main__":
    main()
