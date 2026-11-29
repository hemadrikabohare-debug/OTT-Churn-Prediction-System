
import streamlit as st
import pandas as pd

from database.customer_repository import (
    get_active_customers,
    get_customer_features
)

st.set_page_config(
    page_title="Customer Management",
    page_icon="👥",
    layout="wide"
)

st.title("👥 Customer Management")
st.caption("View and manage OTT customer information.")

# Check admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator first.")
    st.stop()

# Load active customers
try:
    customers = get_active_customers()

    if not customers:
        st.info("No active customers found.")
        st.stop()

    customer_df = pd.DataFrame(customers)

    # Customer count
    st.metric("Total Active Customers", len(customer_df))

    st.divider()

    # Search customer
    st.subheader("Search Customers")

    search = st.text_input(
        "Search by Customer ID or Customer Code",
        placeholder="Example: OTT000001"
    )

    filtered_df = customer_df.copy()

    if search.strip():
        filtered_df = filtered_df[
            filtered_df["customer_code"].str.contains(
                search.strip(),
                case=False,
                na=False
            )
            |
            filtered_df["customer_id"].astype(str).str.contains(
                search.strip(),
                na=False
            )
        ]

    st.write("Customer Records")

    st.dataframe(
        filtered_df,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Customer details
    st.subheader("Customer Details")

    customer_options = {
        f'{row["customer_code"]} (ID: {row["customer_id"]})':
        row["customer_id"]
        for _, row in filtered_df.iterrows()
    }

    if customer_options:

        selected_customer = st.selectbox(
            "Select a customer",
            options=list(customer_options.keys())
        )

        customer_id = customer_options[selected_customer]

        if st.button("View Customer Details"):

            features = get_customer_features(customer_id)

            if features:
                st.success("Customer details retrieved successfully.")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Monthly Fee",
                    f'₹{features["monthly_fee"]}'
                )

                col2.metric(
                    "Watch Hours",
                    float(features["watch_hours"])
                )

                col3.metric(
                    "Login Count",
                    features["login_count"]
                )

                st.subheader("Subscription Information")

                st.write(
                    "Subscription Plan:",
                    features["subscription_plan"]
                )

                st.write(
                    "Tenure (Days):",
                    features["tenure_days"]
                )

                st.write(
                    "Auto Renewal:",
                    "Enabled" if features["auto_renewal"] else "Disabled"
                )

                st.subheader("Viewing Activity")

                st.write(
                    "Days Since Last Login:",
                    features["days_since_last_login"]
                )

                st.subheader("Payment Information")

                st.write(
                    "Total Payments:",
                    features["total_payments"]
                )

                st.write(
                    "Failed Payments:",
                    int(features["failed_payments"])
                )

            else:
                st.warning("Customer details not found.")

    else:
        st.info("No customers match your search.")

except Exception as error:
    st.error(f"Unable to load customer data: {error}")
