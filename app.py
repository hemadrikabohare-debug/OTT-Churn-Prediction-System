
import streamlit as st

from utils.auth import verify_admin, record_login
from database.db_connection import get_connection


st.set_page_config(
    page_title="OTT Churn Predictor",
    page_icon="📺",
    layout="wide"
)


# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if "username" not in st.session_state:
    st.session_state.username = ""


# --------------------------------
# DATABASE: DASHBOARD METRICS
# --------------------------------

def get_dashboard_metrics():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT

                (SELECT COUNT(*)
                 FROM customers) AS total_customers,

                (SELECT COUNT(DISTINCT customer_id)
                 FROM subscriptions
                 WHERE subscription_status = 'ACTIVE')
                 AS active_subscribers,

                (SELECT COUNT(*)
                 FROM churn_predictions cp
                 INNER JOIN (
                     SELECT customer_id,
                            MAX(prediction_id) AS latest_prediction_id
                     FROM churn_predictions
                     GROUP BY customer_id
                 ) latest
                 ON cp.prediction_id = latest.latest_prediction_id
                 WHERE cp.risk_level = 'HIGH')
                 AS high_risk_customers,

                (SELECT COUNT(DISTINCT customer_id)
                 FROM subscriptions
                 WHERE subscription_status = 'CANCELLED')
                 AS churned_customers

        """

        cursor.execute(query)
        result = cursor.fetchone()

        total = result["total_customers"]
        churned = result["churned_customers"]

        churn_rate = (
            (churned / total) * 100
            if total > 0 else 0
        )

        return {
            "total_customers": total,
            "active_subscribers": result["active_subscribers"],
            "high_risk_customers": result["high_risk_customers"],
            "churn_rate": churn_rate
        }

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# --------------------------------
# ADMIN LOGIN PAGE
# --------------------------------

def login_page():

    st.title("📺 OTT Churn Prediction System")
    st.subheader("Admin Login")

    with st.form("admin_login"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        submitted = st.form_submit_button(
            "Login",
            use_container_width=True
        )

        if submitted:

            if not username.strip() or not password:
                st.error("Please enter username and password.")

            else:
                try:

                    is_valid = verify_admin(
                        username.strip(),
                        password
                    )

                    if is_valid:

                        record_login(
                            username.strip(),
                            "SUCCESS"
                        )

                        st.session_state.authenticated = True
                        st.session_state.username = username.strip()

                        st.rerun()

                    else:

                        record_login(
                            username.strip(),
                            "FAILED"
                        )

                        st.error("Invalid username or password.")

                except Exception:

                    st.error(
                        "Unable to complete login. "
                        "Please check the database connection."
                    )


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------

def dashboard():

    st.title("📊 OTT Admin Dashboard")

    st.success(
        f"Welcome, {st.session_state.username}!"
    )

    st.write(
        "AI-Based Customer Churn Prediction "
        "and Retention Management System"
    )

    st.divider()

    try:

        metrics = get_dashboard_metrics()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Customers",
            f'{metrics["total_customers"]:,}'
        )

        col2.metric(
            "Active Subscribers",
            f'{metrics["active_subscribers"]:,}'
        )

        col3.metric(
            "High Risk Customers",
            f'{metrics["high_risk_customers"]:,}'
        )

        col4.metric(
            "Historical Churn Rate",
            f'{metrics["churn_rate"]:.2f}%'
        )

        st.caption(
            "High-risk customers are counted using their latest saved "
            "churn prediction. Historical churn rate is calculated "
            "from customers with CANCELLED subscriptions."
        )

    except Exception as error:

        st.error(f"Unable to load dashboard data: {error}")

    st.divider()

    if st.button("Logout"):

        st.session_state.authenticated = False
        st.session_state.username = ""

        st.rerun()


# --------------------------------
# APPLICATION ROUTING
# --------------------------------

if st.session_state.authenticated:

    dashboard()

else:

    login_page()
