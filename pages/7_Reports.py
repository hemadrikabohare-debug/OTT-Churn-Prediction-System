
import streamlit as st
import pandas as pd
from database.db_connection import get_connection

st.set_page_config(
    page_title="Reports",
    page_icon="📑",
    layout="wide"
)

# Authentication check
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()


def fetch_report(query):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query)
        rows = cursor.fetchall()

        return pd.DataFrame(rows)

    except Exception as error:
        st.error(f"Unable to load report: {error}")
        return pd.DataFrame()

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def download_csv(dataframe, filename):
    if not dataframe.empty:
        csv = dataframe.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="Download CSV",
            data=csv,
            file_name=filename,
            mime="text/csv"
        )
    else:
        st.info("No data available to download.")


st.title("📑 Reports & Data Export")

st.write(
    "Generate and download customer churn, prediction, "
    "and retention reports."
)

st.divider()

# 1. Customer Churn Report
st.header("1. Customer Churn Report")

churn_query = """
SELECT
    c.customer_code,
    s.subscription_plan,
    s.monthly_fee,
    s.subscription_status,
    s.auto_renewal,
    s.start_date
FROM customers c
JOIN subscriptions s
    ON c.customer_id = s.customer_id
ORDER BY c.customer_id
"""

churn_df = fetch_report(churn_query)

if not churn_df.empty:
    st.metric("Total Customers", len(churn_df))
    st.dataframe(churn_df, use_container_width=True)
    download_csv(churn_df, "customer_churn_report.csv")
else:
    st.info("No customer records found.")

st.divider()

# 2. High-Risk Customer Report
st.header("2. High-Risk Customer Report")

risk_query = """
SELECT
    c.customer_code,
    cp.churn_probability,
    cp.risk_level,
    cp.prediction_date,
    cp.model_version
FROM churn_predictions cp
JOIN customers c
    ON cp.customer_id = c.customer_id
JOIN (
    SELECT customer_id, MAX(prediction_id) AS latest_id
    FROM churn_predictions
    GROUP BY customer_id
) latest
    ON cp.prediction_id = latest.latest_id
WHERE cp.risk_level = 'HIGH'
ORDER BY cp.churn_probability DESC
"""

risk_df = fetch_report(risk_query)

if not risk_df.empty:
    st.metric("High-Risk Customers", len(risk_df))
    st.dataframe(risk_df, use_container_width=True)
    download_csv(risk_df, "high_risk_customers.csv")
else:
    st.info("No customers currently have a latest HIGH-risk prediction.")

st.divider()

# 3. Prediction History Report
st.header("3. Prediction History Report")

prediction_query = """
SELECT
    cp.prediction_id,
    c.customer_code,
    cp.churn_probability,
    cp.risk_level,
    cp.model_version,
    cp.prediction_date
FROM churn_predictions cp
JOIN customers c
    ON cp.customer_id = c.customer_id
ORDER BY cp.prediction_date DESC
"""

prediction_df = fetch_report(prediction_query)

if not prediction_df.empty:
    st.metric("Total Predictions", len(prediction_df))
    st.dataframe(prediction_df, use_container_width=True)
    download_csv(prediction_df, "prediction_history.csv")
else:
    st.info("No prediction records found.")

st.divider()

# 4. Retention Performance Report
st.header("4. Retention Performance Report")

retention_query = """
SELECT
    ra.action_id,
    c.customer_code,
    ra.action_type,
    ra.customer_response,
    ra.final_outcome,
    ra.action_date,
    ra.admin_notes
FROM retention_actions ra
JOIN customers c
    ON ra.customer_id = c.customer_id
ORDER BY ra.action_date DESC
"""

retention_df = fetch_report(retention_query)

if not retention_df.empty:
    st.metric("Total Retention Actions", len(retention_df))
    st.dataframe(retention_df, use_container_width=True)
    download_csv(retention_df, "retention_performance_report.csv")
else:
    st.info("No retention records found.")

st.divider()

st.caption(
    "Note: Reports are generated from the current database records. "
    "Retention outcomes represent recorded results and do not "
    "by themselves establish that a retention action caused renewal."
)
