# FinSight — MySQL + Detailed Python Dashboard (Streamlit)

## 1. Install Dependencies
```bash
pip install -r requirements.txt
```

## 2. Configure MySQL
1. Copy `.env.example` to `.env` and fill in your MySQL host, user, password, and database (`finsight_db`).
2. *(Optional)* Run `schema.sql` in MySQL Workbench or CLI to create indexes and the `vw_finsight_company_scorecard` view.
3. Load your cleaned CSV into MySQL:
```bash
python load_to_mysql.py path/to/FinSight_Cleaned_Financial_Data.csv
```

## 3. Run the Detailed Python Web Dashboard
```bash
streamlit run app.py
```
- Connects live to your MySQL table (`finsight_cleaned_financial_data`) with a 1-click **Refresh Live Data** button.
- Includes all 3 FinSight pages (`Financial Overview`, `Revenue & Growth`, `Profitability & Company Benchmarking`) plus a **Detailed Company Deep-Dive** multi-year P&L table.

## 4. Connect Power BI Desktop to the Same MySQL Database
1. In Power BI Desktop: **Home -> Get Data -> MySQL database**.
2. Enter your Server (`localhost:3306` or your cloud MySQL host) and Database (`finsight_db`).
3. Select `finsight_cleaned_financial_data` (or `vw_finsight_company_scorecard`).

## 5. Get a Free Live Public Link (No Microsoft Admin Needed)
1. Host MySQL for free on a cloud MySQL provider (e.g., **Aiven Free MySQL** or **TiDB Cloud Serverless**).
2. Push this folder to a GitHub repo and deploy `app.py` on **Streamlit Community Cloud** (`share.streamlit.io`).
3. Add your `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` under **App Settings -> Secrets**—you'll get an instant public URL!
