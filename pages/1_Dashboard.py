
import streamlit as st
import pandas as pd
import plotly.express as px

from database.db_connection import get_connection


st.set_page_config(
    page_title="OTT Admin Dashboard",
    page_icon="📊",
    layout="wide"
)


# Admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()


# Dashboard title
st.title("📊 OTT Admin Dashboard")

st.write(
    f"Welcome, {st.session_state.get('username', 'Admin')}!"
)

st.subheader(
    "AI-Based Customer Churn Prediction and Retention Management System"
)

st.divider()


# Fetch dashboard metrics
def get_dashboard_metrics():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Total customers
        cursor.execute("""
            SELECT COUNT(*) AS total_customers
            FROM customers
        """)
        total_customers = cursor.fetchone()["total_customers"]

        # Active subscribers
        cursor.execute("""
            SELECT COUNT(DISTINCT customer_id) AS active_subscribers
            FROM subscriptions
            WHERE subscription_status = 'ACTIVE'
        """)
        active_subscribers = cursor.fetchone()["active_subscribers"]

        # Churned customers
        cursor.execute("""
            SELECT COUNT(DISTINCT customer_id) AS churned_customers
            FROM subscriptions
            WHERE subscription_status = 'CANCELLED'
        """)
        churned_customers = cursor.fetchone()["churned_customers"]

        # Latest HIGH-risk predictions per customer
        cursor.execute("""
            SELECT COUNT(*) AS high_risk_customers
            FROM churn_predictions cp
            INNER JOIN (
                SELECT customer_id, MAX(prediction_id) AS latest_prediction_id
                FROM churn_predictions
                GROUP BY customer_id
            ) latest
            ON cp.prediction_id = latest.latest_prediction_id
            WHERE cp.risk_level = 'HIGH'
        """)
        high_risk_customers = cursor.fetchone()["high_risk_customers"]

        # Average probability from latest predictions
        cursor.execute("""
            SELECT AVG(cp.churn_probability) AS avg_probability
            FROM churn_predictions cp
            INNER JOIN (
                SELECT customer_id, MAX(prediction_id) AS latest_prediction_id
                FROM churn_predictions
                GROUP BY customer_id
            ) latest
            ON cp.prediction_id = latest.latest_prediction_id
        """)
        avg_probability = cursor.fetchone()["avg_probability"]

        historical_churn_rate = (
            churned_customers / total_customers * 100
            if total_customers > 0 else 0
        )

        return {
            "total_customers": total_customers,
            "active_subscribers": active_subscribers,
            "churned_customers": churned_customers,
            "high_risk_customers": high_risk_customers,
            "historical_churn_rate": historical_churn_rate,
            "avg_probability": (
                float(avg_probability) * 100
                if avg_probability is not None else 0
            )
        }

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Fetch subscription chart data
def get_subscription_data():

    query = """
        SELECT
            subscription_status,
            COUNT(DISTINCT customer_id) AS total_customers
        FROM subscriptions
        GROUP BY subscription_status
    """

    connection = get_connection()

    try:
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# Fetch latest customer risk data
def get_risk_data():

    query = """
        SELECT
            cp.risk_level,
            COUNT(*) AS total_customers
        FROM churn_predictions cp
        INNER JOIN (
            SELECT
                customer_id,
                MAX(prediction_id) AS latest_prediction_id
            FROM churn_predictions
            GROUP BY customer_id
        ) latest
        ON cp.prediction_id = latest.latest_prediction_id
        GROUP BY cp.risk_level
    """

    connection = get_connection()

    try:
        return pd.read_sql(query, connection)
    finally:
        connection.close()


# Load and display dashboard
try:

    metrics = get_dashboard_metrics()

    # Overall Business Overview
    st.subheader("Overall Business Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Customers",
        f'{metrics["total_customers"]:,}'
    )

    col2.metric(
        "Active Subscribers",
        f'{metrics["active_subscribers"]:,}'
    )

    col3.metric(
        "Churned Customers",
        f'{metrics["churned_customers"]:,}'
    )

    col4, col5, col6 = st.columns(3)

    col4.metric(
        "High-Risk Customers",
        f'{metrics["high_risk_customers"]:,}'
    )

    col5.metric(
        "Historical Churn Rate",
        f'{metrics["historical_churn_rate"]:.2f}%'
    )

    col6.metric(
        "Average Predicted Churn Probability",
        f'{metrics["avg_probability"]:.2f}%'
    )

    st.divider()

    # Subscription Overview
    st.subheader("Subscription Overview")

    status_data = get_subscription_data()

    if not status_data.empty:

        fig = px.pie(
            status_data,
            names="subscription_status",
            values="total_customers",
            hole=0.45,
            title="Customer Subscription Status",
            color="subscription_status",
            color_discrete_map={
                "ACTIVE": "#2E8B57",
                "CANCELLED": "#DC4C4C",
                "EXPIRED": "#F0A202",
                "PAUSED": "#808080"
            }
        )

        fig.update_traces(
            textposition="inside",
            textinfo="label+percent+value"
        )

        fig.update_layout(
            legend_title_text="Subscription Status",
            margin=dict(t=60, b=20, l=20, r=20)
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:
        st.info("No subscription records available.")

    st.divider()

    # Latest Customer Risk Overview
    st.subheader("Latest Customer Risk Overview")

    risk_data = get_risk_data()

    if not risk_data.empty:

        # Include all three categories even if their count is zero
        all_risks = pd.DataFrame({
            "risk_level": ["LOW", "MEDIUM", "HIGH"]
        })

        risk_data = all_risks.merge(
            risk_data,
            on="risk_level",
            how="left"
        )

        risk_data["total_customers"] = (
            risk_data["total_customers"]
            .fillna(0)
            .astype(int)
        )

        fig2 = px.bar(
            risk_data,
            x="risk_level",
            y="total_customers",
            color="risk_level",
            text="total_customers",
            title="Latest Prediction by Risk Category",
            color_discrete_map={
                "LOW": "#2E8B57",
                "MEDIUM": "#F0A202",
                "HIGH": "#DC4C4C"
            },
            category_orders={
                "risk_level": ["LOW", "MEDIUM", "HIGH"]
            }
        )

        fig2.update_traces(
            textposition="outside"
        )

        fig2.update_layout(
            xaxis_title="Risk Category",
            yaxis_title="Number of Customers",
            showlegend=False,
            yaxis=dict(
                rangemode="tozero"
            ),
            margin=dict(t=60, b=20, l=20, r=20)
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        st.caption(
            "Risk distribution is calculated using each customer's "
            "latest saved prediction."
        )

    else:
        st.info(
            "No predictions available. Generate customer predictions "
            "to view the risk distribution."
        )

    st.divider()

    st.caption(
        "Dashboard statistics are calculated from the available "
        "synthetic OTT customer dataset and saved predictions. "
        "Historical churn rate represents cancelled customers divided "
        "by total customers."
    )

except Exception as error:

    st.error(f"Unable to load dashboard: {error}")
