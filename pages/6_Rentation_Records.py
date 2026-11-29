
import streamlit as st
import pandas as pd

from database.db_connection import get_connection


st.set_page_config(
    page_title="Retention Records",
    page_icon="🎯",
    layout="wide"
)


# Admin authentication
if not st.session_state.get("authenticated", False):
    st.warning("Please log in as an administrator.")
    st.stop()


st.title("🎯 Customer Retention Management")

st.write(
    "Record retention activities and monitor customer responses "
    "and subscription outcomes."
)

st.divider()


# Fetch data from MySQL
def fetch_data(query, params=None):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(query, params or ())
        records = cursor.fetchall()

        return pd.DataFrame(records)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Save retention action
def save_retention_action(
    customer_id,
    prediction_id,
    action_type,
    admin_notes
):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO retention_actions
            (
                customer_id,
                prediction_id,
                action_type,
                admin_notes
            )
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (
                customer_id,
                prediction_id,
                action_type,
                admin_notes
            )
        )

        connection.commit()

    except Exception:
        if connection:
            connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# Update retention outcome
def update_retention_action(
    action_id,
    customer_response,
    final_outcome
):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            UPDATE retention_actions
            SET
                customer_response = %s,
                final_outcome = %s
            WHERE action_id = %s
        """

        cursor.execute(
            query,
            (
                customer_response,
                final_outcome,
                action_id
            )
        )

        connection.commit()

        return cursor.rowcount

    except Exception:
        if connection:
            connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


try:

    # Get latest prediction for each customer
    customer_query = """
        SELECT
            c.customer_id,
            c.customer_code,
            cp.prediction_id,
            cp.churn_probability,
            cp.risk_level,
            cp.prediction_date
        FROM customers c

        INNER JOIN churn_predictions cp
            ON c.customer_id = cp.customer_id

        INNER JOIN (
            SELECT
                customer_id,
                MAX(prediction_id) AS latest_prediction_id
            FROM churn_predictions
            GROUP BY customer_id
        ) latest
            ON cp.prediction_id = latest.latest_prediction_id

        WHERE cp.risk_level IN ('HIGH', 'MEDIUM')

        ORDER BY cp.churn_probability DESC
    """

    high_risk_customers = fetch_data(customer_query)


    # Summary metrics
    summary_query = """
        SELECT
            COUNT(*) AS total_actions,

            SUM(
                CASE
                    WHEN final_outcome = 'RENEWED'
                    THEN 1 ELSE 0
                END
            ) AS renewed,

            SUM(
                CASE
                    WHEN final_outcome = 'CANCELLED'
                    THEN 1 ELSE 0
                END
            ) AS cancelled,

            SUM(
                CASE
                    WHEN final_outcome = 'PENDING'
                    THEN 1 ELSE 0
                END
            ) AS pending

        FROM retention_actions
    """

    summary = fetch_data(summary_query)

    total_actions = int(summary.iloc[0]["total_actions"] or 0)
    renewed = int(summary.iloc[0]["renewed"] or 0)
    cancelled = int(summary.iloc[0]["cancelled"] or 0)
    pending = int(summary.iloc[0]["pending"] or 0)


    st.subheader("Retention Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Actions", total_actions)
    col2.metric("Renewed", renewed)
    col3.metric("Cancelled", cancelled)
    col4.metric("Pending", pending)

    st.divider()


    # Create retention action
    st.subheader("1. Record Retention Action")

    if high_risk_customers.empty:

        st.info(
            "No customers with HIGH or MEDIUM risk predictions found. "
            "Generate predictions first."
        )

    else:

        customer_options = {
            (
                f"{row['customer_code']} | "
                f"Risk: {row['risk_level']} | "
                f"Probability: {float(row['churn_probability']) * 100:.2f}%"
            ): row
            for _, row in high_risk_customers.iterrows()
        }

        with st.form("retention_form"):

            selected_label = st.selectbox(
             "Select Customer for Retention",
                options=list(customer_options.keys())
            )

            selected_customer = customer_options[selected_label]

            action_type = st.selectbox(
                "Retention Action",
                [
                    "Discount Offer",
                    "Renewal Reminder",
                    "Customer Support Call",
                    "Subscription Upgrade Offer",
                    "Personalized Content Recommendation",
                    "Other"
                ]
            )

            admin_notes = st.text_area(
                "Admin Notes",
                placeholder="Enter details about the retention action..."
            )

            submitted = st.form_submit_button(
                "Save Retention Action",
                use_container_width=True
            )

            if submitted:

                try:

                    save_retention_action(
                        int(selected_customer["customer_id"]),
                        int(selected_customer["prediction_id"]),
                        action_type,
                        admin_notes
                    )

                    st.success(
                        "Retention action saved successfully!"
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Unable to save retention action: {error}"
                    )


    st.divider()


    # Update customer response and outcome
    st.subheader("2. Update Retention Outcome")

    pending_query = """
        SELECT
            ra.action_id,
            c.customer_code,
            ra.action_type,
            ra.customer_response,
            ra.final_outcome
        FROM retention_actions ra

        INNER JOIN customers c
            ON ra.customer_id = c.customer_id

        ORDER BY ra.action_id DESC
    """

    retention_records = fetch_data(pending_query)

    if not retention_records.empty:

        action_options = {
            (
                f"Action {row['action_id']} | "
                f"{row['customer_code']} | "
                f"{row['action_type']}"
            ): int(row["action_id"])
            for _, row in retention_records.iterrows()
        }

        with st.form("outcome_form"):

            selected_action = st.selectbox(
                "Select Retention Record",
                options=list(action_options.keys())
            )

            customer_response = st.selectbox(
                "Customer Response",
                [
                    "PENDING",
                    "ACCEPTED",
                    "REJECTED",
                    "NO_RESPONSE"
                ]
            )

            final_outcome = st.selectbox(
                "Final Subscription Outcome",
                [
                    "PENDING",
                    "RENEWED",
                    "CANCELLED"
                ]
            )

            update_submitted = st.form_submit_button(
                "Update Retention Record",
                use_container_width=True
            )

            if update_submitted:

                try:

                    updated_rows = update_retention_action(
                        action_options[selected_action],
                        customer_response,
                        final_outcome
                    )

                    if updated_rows > 0:
                        st.success(
                            "Retention record updated successfully!"
                        )
                    else:
                        st.warning(
                            "No changes were made to the selected record."
                        )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Unable to update record: {error}"
                    )

    else:

        st.info("No retention records available yet.")


    st.divider()


    # Retention history
    st.subheader("3. Retention Action History")

    if not retention_records.empty:

        st.dataframe(
            retention_records,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Retention history will appear here after the first action."
        )


    st.caption(
        "Note: Retention actions are recorded manually by the administrator. "
        "The system does not automatically contact customers or issue discounts."
    )


except Exception as error:

    st.error(f"Unable to load retention records: {error}")
