# load_data_mysql_fixed.py
import os
import re
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import OperationalError

load_dotenv()

DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "rpa_dashboard")

CSV_PATH = "RPA_Bot_Data_Synthetic_800_Rows.csv"  # update if needed

engine_url = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(engine_url, pool_pre_ping=True)

# Explicit mapping from your CSV headers -> DB column names
COLUMN_MAPPING = {
    "Bot Name": "bot_name",
    "Bot Type": "bot_type",
    "Success Rate (%%)": "success_rate",
    "Success Rate (%)": "success_rate",
    "Success Rate": "success_rate",
    "Average Execution Time (s)": "avg_exec_time",
    "Average Execution Time (sec)": "avg_exec_time",
    "Average Execution Time": "avg_exec_time",
    "Last Status": "last_status",
    "Run Count": "run_count",
    "Failure Count": "failure_count",
    "Owner": "owner",
    "Last Run Timestamp": "last_run",
    "Last Run": "last_run",
    "Version": "version",
    "Priority": "priority"
}

REQUIRED_DB_COLS = [
    "bot_name","bot_type","success_rate","avg_exec_time","last_status",
    "run_count","failure_count","owner","last_run","version","priority"
]

def sanitize_header(h):
    """Fallback sanitizer (if header not in mapping) -> snake_case"""
    h2 = re.sub(r"[^0-9a-zA-Z]+", "_", h).lower()
    h2 = re.sub(r"_+", "_", h2).strip("_")
    return h2

def main():
    print("Reading CSV:", CSV_PATH)
    df = pd.read_csv(CSV_PATH)
    print("Original CSV columns:", list(df.columns))

    # 1) Rename using mapping where possible
    rename_dict = {}
    for col in df.columns:
        if col in COLUMN_MAPPING:
            rename_dict[col] = COLUMN_MAPPING[col]
        else:
            # use sanitized name as a gentle fallback (shows suggestions)
            rename_dict[col] = sanitize_header(col)

    df = df.rename(columns=rename_dict)
    print("After rename, columns:", list(df.columns))

    # 2) Print out columns we expect in DB and which are missing
    present = set(df.columns)
    missing = [c for c in REQUIRED_DB_COLS if c not in present]
    if missing:
        print("Warning — missing expected columns (will create them with NULLs):", missing)
        for c in missing:
            df[c] = pd.NA

    # 3) Keep only the DB columns (reorder) - safe for to_sql append
    df = df[[c for c in REQUIRED_DB_COLS if c in df.columns]]

    # 4) Basic cleaning / type conversions
    if "success_rate" in df.columns:
        # remove percent signs and coerce to float
        df["success_rate"] = df["success_rate"].astype(str).str.replace("%", "", regex=False)
        df["success_rate"] = pd.to_numeric(df["success_rate"], errors="coerce")

    if "avg_exec_time" in df.columns:
        df["avg_exec_time"] = pd.to_numeric(df["avg_exec_time"], errors="coerce")

    for intcol in ("run_count", "failure_count"):
        if intcol in df.columns:
            df[intcol] = pd.to_numeric(df[intcol], errors="coerce").astype("Int64")

    if "last_run" in df.columns:
        df["last_run"] = pd.to_datetime(df["last_run"], errors="coerce")

    # 5) Optional: inspect DB columns to verify
    try:
        inspector = inspect(engine)
        db_cols = [c["name"] for c in inspector.get_columns("bot_metrics")]
        print("bot_metrics columns in DB:", db_cols)
    except Exception as e:
        print("Could not inspect DB table (is 'bot_metrics' present?). Error:", e)

    # 6) Write to MySQL
    try:
        df.to_sql("bot_metrics", engine, if_exists="append", index=False, method="multi", chunksize=1000)
        print("✅ Data written to bot_metrics (appended). Rows:", len(df))
    except OperationalError as oe:
        print("OperationalError while writing to DB:", oe)
        raise
    except Exception as e:
        print("Other error while writing to DB:", e)
        raise

if __name__ == "__main__":
    main()
