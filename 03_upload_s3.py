"""
Retail360 - Step 3: Upload to AWS S3
======================================
Uploads raw CSV files and processed Parquet files to AWS S3.
Sets up the folder structure that Athena will query in Step 4.

SETUP (one-time):
1. Go to AWS Console → IAM → Create User → Attach 'AmazonS3FullAccess' policy
2. Create Access Key → download credentials
3. Run in terminal: aws configure
   Enter: Access Key ID, Secret Access Key, Region (ap-south-1 for India), output format (json)
4. Create an S3 bucket in AWS Console — name it 'retail360-yourname'
5. Update BUCKET_NAME below with your bucket name
"""

import os
import boto3
from botocore.exceptions import NoCredentialsError, ClientError

# ── CONFIG ─────────────────────────────────────────────────────────────────
BUCKET_NAME   = "retal360-varon"       # ← Change this to your bucket name
REGION        = "ap-south-1"               # Mumbai region — closest to India
RAW_DATA_DIR  = "data/raw"
PROC_DATA_DIR = "data/processed"


# ── S3 CLIENT ──────────────────────────────────────────────────────────────
def get_s3_client():
    """Create an S3 client using credentials from aws configure."""
    try:
        client = boto3.client("s3", region_name=REGION)
        # Quick check — list buckets to verify credentials work
        client.list_buckets()
        print("AWS credentials verified.")
        return client
    except NoCredentialsError:
        print("ERROR: AWS credentials not found. Run 'aws configure' first.")
        raise


# ── UPLOAD HELPERS ─────────────────────────────────────────────────────────
def upload_file(s3, local_path, s3_key):
    """Upload a single file to S3 and print progress."""
    filename = os.path.basename(local_path)
    size_mb = os.path.getsize(local_path) / (1024 * 1024)
    try:
        s3.upload_file(local_path, BUCKET_NAME, s3_key)
        print(f"  Uploaded: {s3_key} ({size_mb:.1f} MB)")
    except ClientError as e:
        print(f"  ERROR uploading {filename}: {e}")


def upload_raw_csvs(s3):
    """Upload all raw CSVs to s3://bucket/raw/"""
    print("\nUploading raw CSV files...")
    csv_files = [f for f in os.listdir(RAW_DATA_DIR) if f.endswith(".csv")]
    for filename in csv_files:
        local_path = os.path.join(RAW_DATA_DIR, filename)
        s3_key = f"raw/{filename}"
        upload_file(s3, local_path, s3_key)
    print(f"  {len(csv_files)} raw files uploaded to s3://{BUCKET_NAME}/raw/")


def upload_processed_parquet(s3):
    """Upload processed Parquet files to s3://bucket/processed/"""
    print("\nUploading processed Parquet files...")
    parquet_files = [f for f in os.listdir(PROC_DATA_DIR) if f.endswith(".parquet")]
    for filename in parquet_files:
        local_path = os.path.join(PROC_DATA_DIR, filename)
        # Athena needs files in a folder by themselves — one table per prefix
        table_name = filename.replace(".parquet", "")
        s3_key = f"processed/{table_name}/{filename}"
        upload_file(s3, local_path, s3_key)
    print(f"  {len(parquet_files)} Parquet files uploaded to s3://{BUCKET_NAME}/processed/")


def verify_uploads(s3):
    """List all files in the bucket to confirm uploads succeeded."""
    print(f"\nVerifying uploads in s3://{BUCKET_NAME}/")
    response = s3.list_objects_v2(Bucket=BUCKET_NAME)
    if "Contents" in response:
        total_size = 0
        for obj in response["Contents"]:
            size_mb = obj["Size"] / (1024 * 1024)
            total_size += size_mb
            print(f"  {obj['Key']} ({size_mb:.1f} MB)")
        print(f"\n  Total: {len(response['Contents'])} files, {total_size:.1f} MB")
    else:
        print("  Bucket appears empty — check upload logs above.")


def print_athena_setup_instructions():
    """Print the manual steps needed to set up Athena after upload."""
    print(f"""
{'='*60}
NEXT: SET UP AWS ATHENA (one-time, ~5 mins)
{'='*60}
1. Go to AWS Console → Athena
2. Click 'Query editor'
3. Set query result location:
   s3://{BUCKET_NAME}/athena-results/

4. Run this DDL to create the database and table:

   CREATE DATABASE IF NOT EXISTS retail360;

   CREATE EXTERNAL TABLE IF NOT EXISTS retail360.sales (
     order_id          STRING,
     customer_id       STRING,
     order_status      STRING,
     order_year        INT,
     order_month       INT,
     order_quarter     INT,
     delivery_days     INT,
     is_late           BOOLEAN,
     customer_state    STRING,
     customer_city     STRING,
     product_id        STRING,
     price             DOUBLE,
     freight_value     DOUBLE,
     total_item_value  DOUBLE,
     seller_id         STRING,
     category          STRING,
     payment_type      STRING,
     payment_value     DOUBLE,
     installments      INT
   )
   STORED AS PARQUET
   LOCATION 's3://{BUCKET_NAME}/processed/sales_master/';

5. Run a test query:
   SELECT COUNT(*) FROM retail360.sales;

Once Athena is set up, run 04_athena_queries.sql
{'='*60}
""")


# ── MAIN ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("RETAIL360 — Step 3: Upload to AWS S3")
    print("-" * 40)
    print(f"Target bucket: s3://{BUCKET_NAME}/")

    s3 = get_s3_client()
    upload_raw_csvs(s3)
    upload_processed_parquet(s3)
    verify_uploads(s3)
    print_athena_setup_instructions()

    print("Step 3 complete. Set up Athena using the instructions above, then run 04_athena_queries.sql.")
