
import streamlit as st
import pandas as pd
import plotly.express as px
import os
import joblib

from database.db_connection import get_connection


st.set_page_config(
    page_title="Churn Analytics",
    page_icon="📊",
    layout="wide"
)


# Admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()


st.title("📊 OTT Customer Churn Analytics")

st.write(
    "Analyze customer churn patterns, risk categories, "
    "subscription plans, viewing behaviour, and model performance."
)

st.divider()


# Fetch data from MySQL
def fetch_data(query):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query)
        records = cursor.fetchall()

        return pd.DataFrame(records)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Load saved ML model performance
def load_model_metrics():

    model_path = "models/ott_churn_model.joblib"

    if not os.path.exists(model_path):
        return None

    model_data = joblib.load(model_path)

    return {
        "model_name": model_data["model_name"],
        "threshold": model_data["classification_threshold"],
        "validation_metrics": model_data["validation_metrics"],
        "test_metrics": model_data["metrics"]
    }


try:

    # Load model performance
    model_metrics = load_model_metrics()


    # 1. Churn distribution
    churn_query = """
        SELECT
            subscription_status,
            COUNT(*) AS total_customers
        FROM subscriptions
        GROUP BY subscription_status
    """

    churn_data = fetch_data(churn_query)


    # 2. Latest prediction risk distribution
    risk_query = """
        SELECT
            latest.risk_level,
            COUNT(*) AS total_customers
        FROM churn_predictions latest
        INNER JOIN (
            SELECT
                customer_id,
                MAX(prediction_id) AS latest_prediction_id
            FROM churn_predictions
            GROUP BY customer_id
        ) recent
        ON latest.prediction_id = recent.latest_prediction_id
        GROUP BY latest.risk_level
    """

    risk_data = fetch_data(risk_query)


    # 3. Subscription plan analysis
    plan_query = """
        SELECT
            subscription_plan,
            COUNT(*) AS total_customers,
            SUM(
                CASE
                    WHEN subscription_status = 'CANCELLED'
                    THEN 1 ELSE 0
                END
            ) AS churned_customers
        FROM subscriptions
        GROUP BY subscription_plan
    """

    plan_data = fetch_data(plan_query)

    if not plan_data.empty:
        plan_data["churn_rate"] = (
            plan_data["churned_customers"]
            / plan_data["total_customers"] * 100
        )


    # 4. Customer behaviour analysis
    behaviour_query = """
        SELECT
            s.subscription_status,
            AVG(v.watch_hours) AS avg_watch_hours,
            AVG(v.login_count) AS avg_login_count,
            AVG(v.days_since_last_login) AS avg_inactive_days
        FROM subscriptions s
        INNER JOIN viewing_activity v
            ON s.customer_id = v.customer_id
        INNER JOIN (
            SELECT
                customer_id,
                MAX(activity_date) AS latest_activity
            FROM viewing_activity
            GROUP BY customer_id
        ) recent
            ON v.customer_id = recent.customer_id
            AND v.activity_date = recent.latest_activity
        GROUP BY s.subscription_status
    """

    behaviour_data = fetch_data(behaviour_query)


    # 5. Prediction history
    history_query = """
        SELECT
            DATE(prediction_date) AS prediction_day,
            COUNT(*) AS total_predictions,
            AVG(churn_probability) * 100 AS avg_probability
        FROM churn_predictions
        GROUP BY DATE(prediction_date)
        ORDER BY prediction_day
    """

    history_data = fetch_data(history_query)


    # Dashboard metrics
    total_customers = (
        int(churn_data["total_customers"].sum())
        if not churn_data.empty else 0
    )

    churned_customers = 0

    if not churn_data.empty:

        cancelled = churn_data[
            churn_data["subscription_status"] == "CANCELLED"
        ]

        if not cancelled.empty:
            churned_customers = int(
                cancelled["total_customers"].iloc[0]
            )

    historical_churn_rate = (
        churned_customers / total_customers * 100
        if total_customers > 0 else 0
    )

    total_predictions = (
        int(history_data["total_predictions"].sum())
        if not history_data.empty else 0
    )


    # Display metrics
    st.subheader("Overall Churn Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Customers", total_customers)

    col2.metric("Churned Customers", churned_customers)

    col3.metric(
        "Historical Cancellation Rate",
        f"{historical_churn_rate:.2f}%"
    )

    st.divider()


    # 1. Churn distribution
    st.subheader("1. Customer Churn Distribution")

    if not churn_data.empty:

        fig1 = px.pie(
            churn_data,
            names="subscription_status",
            values="total_customers",
            title="Customers by Subscription Status",
            hole=0.4
        )

        st.plotly_chart(fig1, use_container_width=True)

    else:
        st.info("No subscription data available.")


    st.divider()


    # 2. Risk distribution
    st.subheader("2. Customer Risk Distribution")

    if not risk_data.empty:

        risk_data["percentage"] = (
            risk_data["total_customers"]
            / risk_data["total_customers"].sum() * 100
        )

        fig2 = px.bar(
            risk_data,
            x="risk_level",
            y="total_customers",
            color="risk_level",
            text="total_customers",
            title="Latest Prediction by Risk Category",
            hover_data=["percentage"]
        )

        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(
            risk_data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info(
            "No prediction records found. "
            "Generate predictions first."
        )


    st.divider()


    # 3. Subscription plan analysis
    st.subheader("3. Subscription Plan-wise Churn Analysis")

    if not plan_data.empty:

        fig3 = px.bar(
            plan_data,
            x="subscription_plan",
            y="churn_rate",
            text="churn_rate",
            title="Historical Cancellation Rate by Subscription Plan",
            labels={
                "subscription_plan": "Subscription Plan",
                "churn_rate": "Cancellation Rate (%)"
            }
        )

        fig3.update_traces(
            texttemplate="%{text:.2f}%",
            textposition="outside"
        )

        st.plotly_chart(fig3, use_container_width=True)

        st.dataframe(
            plan_data,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No subscription plan data available.")


    st.divider()


    # 4. Behaviour analysis
    st.subheader("4. Customer Viewing Behaviour Analysis")

    if not behaviour_data.empty:

        st.dataframe(
            behaviour_data,
            use_container_width=True,
            hide_index=True
        )

        fig4 = px.bar(
            behaviour_data,
            x="subscription_status",
            y="avg_watch_hours",
            color="subscription_status",
            title="Average Watch Hours by Subscription Status",
            labels={
                "subscription_status": "Subscription Status",
                "avg_watch_hours": "Average Watch Hours"
            }
        )

        st.plotly_chart(fig4, use_container_width=True)

        fig7 = px.bar(
            behaviour_data,
            x="subscription_status",
            y="avg_login_count",
            color="subscription_status",
            title="Average Login Count by Subscription Status",
            labels={
                "subscription_status": "Subscription Status",
                "avg_login_count": "Average Login Count"
            }
        )

        st.plotly_chart(fig7, use_container_width=True)

        fig8 = px.bar(
            behaviour_data,
            x="subscription_status",
            y="avg_inactive_days",
            color="subscription_status",
            title="Average Inactive Days by Subscription Status",
            labels={
                "subscription_status": "Subscription Status",
                "avg_inactive_days": "Average Inactive Days"
            }
        )

        st.plotly_chart(fig8, use_container_width=True)

    else:
        st.info("No viewing activity data available.")


    st.divider()


    # 5. Prediction history
    st.subheader("5. Churn Prediction History")

    st.metric(
        "Total Predictions Generated",
        total_predictions
    )

    if not history_data.empty:

        fig5 = px.line(
            history_data,
            x="prediction_day",
            y="total_predictions",
            markers=True,
            title="Daily Prediction Activity"
        )

        st.plotly_chart(fig5, use_container_width=True)

        fig6 = px.line(
            history_data,
            x="prediction_day",
            y="avg_probability",
            markers=True,
            title="Average Predicted Churn Probability"
        )

        st.plotly_chart(fig6, use_container_width=True)

    else:
        st.info("No prediction history available.")


    st.divider()


    # 6. Machine Learning Model Performance
    st.subheader("6. Machine Learning Model Performance")

    if model_metrics:

        st.write(
            "Selected Model:",
            model_metrics["model_name"]
        )

        st.metric(
            "Classification Threshold",
            f'{model_metrics["threshold"] * 100:.2f}%'
        )

        test_metrics = model_metrics["test_metrics"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Accuracy",
            f'{test_metrics["Accuracy"] * 100:.2f}%'
        )

        col2.metric(
            "Precision",
            f'{test_metrics["Precision"] * 100:.2f}%'
        )

        col3.metric(
            "Recall",
            f'{test_metrics["Recall"] * 100:.2f}%'
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "F1 Score",
            f'{test_metrics["F1 Score"] * 100:.2f}%'
        )

        col5.metric(
            "ROC-AUC",
            f'{test_metrics["ROC-AUC"]:.4f}'
        )

        col6.metric(
            "PR-AUC",
            f'{test_metrics["PR-AUC"]:.4f}'
        )

        st.caption(
            "These evaluation metrics are calculated using the final "
            "test dataset. They represent the performance of the "
            "selected machine learning model."
        )

    else:

        st.warning(
            "Trained model metrics not found. "
            "Train the model before viewing performance."
        )


    st.divider()

    st.caption(
        "Note: Analytics are based on the available synthetic OTT dataset "
        "and saved model predictions. Risk distribution counts the latest "
        "prediction per customer. Prediction activity represents admin "
        "prediction usage, not actual daily customer churn."
    )


except Exception as error:

    st.error(f"Unable to load churn analytics: {error}")
