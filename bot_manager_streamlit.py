# bot_manager_streamlit.py
import os
from dotenv import load_dotenv
import pandas as pd
from sqlalchemy import create_engine
import streamlit as st

# Load environment variables (MySQL credentials)
load_dotenv()

DB_USER = os.getenv("DB_USER")
DB_PASS = os.getenv("DB_PASS")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "Btech_Project")

engine_url = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(engine_url, pool_pre_ping=True)

# --- Streamlit app ---
st.set_page_config(page_title="RPA Bot Manager", layout="wide")
st.title("🤖 Intelligent RPA Bot Manager Dashboard")

@st.cache_data
def get_data():
    query = "SELECT * FROM bot_metrics ORDER BY last_run DESC LIMIT 1000;"
    df = pd.read_sql(query, engine)

    # Format columns nicely for display
    rename_cols = {
        "bot_name": "Bot Name",
        "bot_type": "Bot Type",
        "success_rate": "Success Rate (%)",
        "avg_exec_time": "Average Execution Time (s)",
        "last_status": "Last Status",
        "run_count": "Run Count",
        "failure_count": "Failure Count",
        "owner": "Owner",
        "last_run": "Last Run",
        "version": "Version",
        "priority": "Priority",
    }
    df = df.rename(columns=rename_cols)
    return df

# Load data
df = get_data()

# Sidebar filters
st.sidebar.header("Filters")

owners = ["All"] + sorted(df["Owner"].dropna().unique().tolist())
selected_owner = st.sidebar.selectbox("Owner", owners)

statuses = ["All"] + sorted(df["Last Status"].dropna().unique().tolist())
selected_status = st.sidebar.selectbox("Last Status", statuses)

# Apply filters
filtered_df = df.copy()
if selected_owner != "All":
    filtered_df = filtered_df[filtered_df["Owner"] == selected_owner]
if selected_status != "All":
    filtered_df = filtered_df[filtered_df["Last Status"] == selected_status]

st.write("### Filtered Bots")
st.dataframe(filtered_df, use_container_width=True)

# Key metrics summary
st.write("### 📊 Summary Statistics")
col1, col2, col3 = st.columns(3)
col1.metric("Average Success Rate", f"{filtered_df['Success Rate (%)'].mean():.2f} %")
col2.metric("Total Runs", int(filtered_df["Run Count"].sum()))
col3.metric("Total Failures", int(filtered_df["Failure Count"].sum()))

# Simulate bot run
st.write("### ⚙️ Actions")
selected_bot = st.selectbox("Select a bot to simulate run", filtered_df["Bot Name"].unique())

if st.button("Simulate Run"):
    st.success(f"✅ Simulated bot run for: {selected_bot}")
