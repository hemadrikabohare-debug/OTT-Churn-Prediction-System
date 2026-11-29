
import streamlit as st

from database.customer_repository import (
    get_active_customers,
    get_customer_features
)

from database.prediction_repository import (
    save_churn_prediction
)

from ml.predict import predict_customer


st.set_page_config(
    page_title="Churn Prediction",
    page_icon="🤖",
    layout="wide"
)


# Admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()


st.title("🤖 Customer Churn Prediction")

st.write(
    "Select an active OTT customer to calculate "
    "their predicted churn probability."
)

st.divider()


try:

    customers = get_active_customers()

    if not customers:
        st.info("No active customers found.")
        st.stop()

    customer_options = {
        f'{customer["customer_code"]} (ID: {customer["customer_id"]})':
        customer["customer_id"]
        for customer in customers
    }

    selected_customer = st.selectbox(
        "Select Customer",
        options=list(customer_options.keys())
    )

    customer_id = customer_options[selected_customer]

    if st.button(
        "Predict Churn",
        type="primary",
        use_container_width=True
    ):

        st.session_state.pop("latest_prediction", None)

        with st.spinner("Generating churn prediction..."):

            features = get_customer_features(customer_id)

            if not features:
                st.error("Customer features not found.")

            else:

                prediction = predict_customer(features)

                prediction_id = save_churn_prediction(
                    customer_id,
                    prediction
                )

                st.session_state["latest_prediction"] = {
                    "customer_code": selected_customer,
                    "prediction": prediction,
                    "prediction_id": prediction_id,
                    "features": features
                }

                st.success(
                    "Prediction generated and saved successfully!"
                )

    # Display latest prediction
    if "latest_prediction" in st.session_state:
        
        if st.button("Clear Previous Prediction"):
            st.session_state.pop("latest_prediction", None)
            st.rerun()

        result = st.session_state["latest_prediction"]

        prediction = result["prediction"]
        features = result["features"]

        st.divider()

        st.subheader("Prediction Result")

        st.write("Customer:", result["customer_code"])

        col1, col2 = st.columns(2)

        col1.metric(
            "Churn Probability",
            f'{prediction["percentage"]}%'
        )

        col2.metric(
            "Risk Level",
            prediction["risk_level"]
        )

        st.write("Model Used:", prediction["model_name"])

        threshold = prediction.get("classification_threshold", 0.5)

        st.write(
             "Classification Threshold:",
             f"{threshold * 100:.2f}%"
             )

        st.write("Prediction ID:", result["prediction_id"])

        # Risk message
        if prediction["risk_level"] == "HIGH":

            st.error(
                "High-risk customer: Consider reviewing "
                "retention options."
            )

        elif prediction["risk_level"] == "MEDIUM":

            st.warning(
                "Medium-risk customer: Monitor customer activity."
            )

        else:

            st.success(
                "Low-risk customer: Continue regular monitoring."
            )

        # Binary churn classification
        st.subheader("Churn Classification")

        if prediction["predicted_churn"] == 1:

            st.error(
                "The model classifies this customer as likely to churn."
            )

        else:

            st.success(
                "The model classifies this customer as unlikely to churn."
            )

        # Behaviour indicators
        st.divider()

        st.subheader("Customer Behaviour Analysis")

        st.caption(
            "These indicators provide behavioural context for the admin. "
            "They are not exact model feature-attribution explanations."
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Watch Hours",
            f'{features["watch_hours"]}'
        )

        col2.metric(
            "Login Count",
            f'{features["login_count"]}'
        )

        col3.metric(
            "Days Since Last Login",
            f'{features["days_since_last_login"]}'
        )

        col4, col5, col6 = st.columns(3)

        col4.metric(
            "Failed Payments",
            f'{features["failed_payments"]}'
        )

        col5.metric(
            "Total Payments",
            f'{features["total_payments"]}'
        )

        col6.metric(
            "Auto Renewal",
            "Enabled" if features["auto_renewal"] else "Disabled"
        )

        # Behaviour interpretation
        st.subheader("Behavioural Observations")

        observations = []

        if features["watch_hours"] < 10:
            observations.append(
                "Low viewing activity: The customer has relatively "
                "low watch hours."
            )

        if features["days_since_last_login"] > 7:
            observations.append(
                "Inactivity: The customer has not logged in recently."
            )

        if features["login_count"] < 5:
            observations.append(
                "Low engagement: The customer has a low login count."
            )

        if features["failed_payments"] > 0:
            observations.append(
                "Payment issues: One or more payments have failed."
            )

        if not features["auto_renewal"]:
            observations.append(
                "Renewal concern: Automatic renewal is disabled."
            )

        if observations:

            for observation in observations:
                st.warning(observation)

        else:

            st.info(
                "No unusual behaviour was detected using the "
                "current observation rules."
            )

except Exception as error:

    st.error(f"Prediction failed: {error}")
