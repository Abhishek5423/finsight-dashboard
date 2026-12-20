-- ============================================================================
-- FinSight Financial Performance Analytics — MySQL Schema & Analytical Views
-- ============================================================================

CREATE DATABASE IF NOT EXISTS finsight_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE finsight_db;

CREATE TABLE IF NOT EXISTS finsight_cleaned_financial_data (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_name VARCHAR(255) NOT NULL,
    ticker VARCHAR(32) DEFAULT 'Unknown',
    business_country VARCHAR(64) DEFAULT 'Unknown',
    fiscal_year INT NOT NULL,
    fiscal_period VARCHAR(32) NOT NULL,
    report_date DATE NULL,
    revenue DECIMAL(20, 2) DEFAULT 0,
    cost_of_revenue DECIMAL(20, 2) DEFAULT 0,
    gross_profit DECIMAL(20, 2) DEFAULT 0,
    operating_expenses DECIMAL(20, 2) DEFAULT 0,
    operating_income DECIMAL(20, 2) DEFAULT 0,
    net_income DECIMAL(20, 2) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_company (company_name),
    INDEX idx_year_period (fiscal_year, fiscal_period),
    INDEX idx_country (business_country)
) ENGINE=InnoDB;

-- Pre-aggregated Executive View (connect Power BI directly to this view or the base table)
CREATE OR REPLACE VIEW vw_finsight_company_scorecard AS
SELECT
    company_name,
    MAX(ticker) AS ticker,
    MAX(business_country) AS business_country,
    fiscal_year,
    fiscal_period,
    SUM(revenue) AS total_revenue,
    SUM(cost_of_revenue) AS cost_of_revenue,
    SUM(gross_profit) AS gross_profit,
    SUM(operating_expenses) AS operating_expenses,
    SUM(operating_income) AS operating_income,
    SUM(net_income) AS net_income,
    CASE WHEN SUM(revenue) <> 0 THEN ROUND(SUM(gross_profit) / SUM(revenue) * 100, 2) ELSE 0 END AS gross_profit_margin_pct,
    CASE WHEN SUM(revenue) <> 0 THEN ROUND(SUM(operating_income) / SUM(revenue) * 100, 2) ELSE 0 END AS operating_margin_pct,
    CASE WHEN SUM(revenue) <> 0 THEN ROUND(SUM(net_income) / SUM(revenue) * 100, 2) ELSE 0 END AS net_profit_margin_pct
FROM finsight_cleaned_financial_data
GROUP BY company_name, fiscal_year, fiscal_period;
