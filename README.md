# Retail360 — End-to-End Sales Analytics Pipeline

A production-style data analytics pipeline built on the Olist Brazilian E-commerce dataset.  
Covers ingestion, cleaning, cloud storage, SQL analytics, and automated reporting — end to end.

---

## What This Project Does

| Step | Script | What it does |
|------|--------|--------------|
| 1 | `01_ingest.py` | Downloads dataset via Kaggle API, inspects schema |
| 2 | `02_clean_transform.py` | Cleans data, joins 7 tables, loads into SQLite |
| 3 | `03_upload_s3.py` | Uploads raw CSVs + Parquet files to AWS S3 |
| 4 | `04_athena_queries.sql` | 10 business analytics queries on AWS Athena |
| 5 | `05_auto_report.py` | Generates charts + emails an automated HTML report |

---

## Tech Stack

- **Python** — pandas, boto3, matplotlib, seaborn, smtplib
- **SQL** — SQLite (local) + AWS Athena (cloud)
- **AWS** — S3 for storage, Athena for serverless SQL querying
- **Data Format** — Parquet (compressed, columnar — production standard)

---

## Architecture

```
Kaggle Dataset
      │
      ▼
01_ingest.py          → Raw CSVs saved to data/raw/
      │
      ▼
02_clean_transform.py → Cleaned master table → data/processed/sales_master.parquet
                                              → data/retail360.db (SQLite)
      │
      ▼
03_upload_s3.py       → s3://retail360-bucket/raw/
                        s3://retail360-bucket/processed/
      │
      ▼
04_athena_queries.sql → Business insights via SQL on S3 Parquet
      │
      ▼
05_auto_report.py     → Charts + HTML report → emailed automatically
```

---

## Key Business Questions Answered

1. What is the overall revenue, order count, and delivery performance?
2. How has monthly revenue trended over 2016–2018?
3. Which product categories drive the most revenue?
4. Which customer states have the highest order volume and revenue?
5. How does late delivery rate vary by state?
6. What payment methods do customers prefer?
7. Who are the top-performing sellers?
8. How does revenue grow quarter over quarter?
9. Are freight costs disproportionate in certain categories?
10. What is the repeat customer rate?

---

## Dataset

**Olist Brazilian E-commerce Dataset** — [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)  
~100,000 real orders from 2016–2018 across 8 relational tables.

---

## Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/retail360.git
cd retail360

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up Kaggle API
# Download kaggle.json from kaggle.com → Settings → API
# Place at ~/.kaggle/kaggle.json

# 4. Set up AWS credentials
aws configure
# Enter: Access Key, Secret Key, Region (ap-south-1), output (json)

# 5. Update config
# In 03_upload_s3.py → set BUCKET_NAME to your S3 bucket
# In 05_auto_report.py → set EMAIL_CONFIG with your Gmail credentials

# 6. Run the pipeline end to end
python 01_ingest.py
python 02_clean_transform.py
python 03_upload_s3.py
# Set up Athena table using instructions printed by step 3
# Run queries in 04_athena_queries.sql in Athena console
python 05_auto_report.py
```

---

## Sample Insights

- Platform processed **R$ 13.5M+** in revenue across **96,000+ orders**
- **Health & Beauty** and **Watches & Gifts** are top revenue categories
- **SP (São Paulo)** accounts for ~40% of all orders
- Average delivery time: **12 days** | Late delivery rate: **~8%**
- **Credit card** is the dominant payment method (~74% of orders)

---

## Project Structure

```
retail360/
├── 01_ingest.py              # Data ingestion from Kaggle
├── 02_clean_transform.py     # Cleaning, joins, SQLite load
├── 03_upload_s3.py           # AWS S3 upload
├── 04_athena_queries.sql     # Analytics SQL queries
├── 05_auto_report.py         # Automated chart + email report
├── requirements.txt
├── data/
│   ├── raw/                  # Raw CSVs (gitignored)
│   └── processed/            # Parquet files (gitignored)
└── output/
    ├── charts/               # Generated charts
    └── reports/              # HTML reports
```

---

## Author

**Varon Reddy M E** — Data Analyst  
[LinkedIn](https://linkedin.com/in/yourprofile) · [GitHub](https://github.com/yourusername)
