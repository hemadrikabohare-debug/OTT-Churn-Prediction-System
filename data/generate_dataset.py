
from datetime import date, timedelta

import numpy as np

from database.db_connection import get_connection


TOTAL_CUSTOMERS = 5000
RANDOM_SEED = 42


def generate_dataset():

    rng = np.random.default_rng(RANDOM_SEED)

    connection = None
    cursor = None

    try:
        connection = get_connection()
        connection.start_transaction()
        cursor = connection.cursor()

        # Reuse existing customer records and IDs
        cursor.execute("""
            SELECT customer_id, customer_code
            FROM customers
            ORDER BY customer_id
        """)

        existing_customers = cursor.fetchall()

        if len(existing_customers) != TOTAL_CUSTOMERS:
            raise ValueError(
                f"Expected {TOTAL_CUSTOMERS} existing customers, "
                f"but found {len(existing_customers)}. "
                "No data was changed."
            )

        customer_map = {
            code: customer_id
            for customer_id, code in existing_customers
        }

        expected_codes = {
            f"OTT{i:06d}"
            for i in range(1, TOTAL_CUSTOMERS + 1)
        }

        if set(customer_map.keys()) != expected_codes:
            raise ValueError(
                "Existing customer codes do not match the "
                "expected OTT customer IDs. No data was changed."
            )

        print("Existing customer records verified.")

        # The prediction snapshot is 45 days in the past.
        # This allows the complete 30-day outcome window
        # to have elapsed before dataset preparation.
        snapshot_date = date.today() - timedelta(days=45)

        plans = ["Basic", "Standard", "Premium"]

        fees = {
            "Basic": 199.00,
            "Standard": 399.00,
            "Premium": 599.00
        }

        # Generate historical customer behaviour
        watch_hours = np.clip(
            rng.gamma(2.5, 7.0, TOTAL_CUSTOMERS),
            0,
            80
        )

        login_count = np.clip(
            rng.poisson(12, TOTAL_CUSTOMERS),
            0,
            60
        )

        days_inactive = rng.integers(
            0, 31, TOTAL_CUSTOMERS
        )

        auto_renewals = rng.choice(
            [True, False],
            TOTAL_CUSTOMERS,
            p=[0.72, 0.28]
        )

        payment_history = []

        for i in range(TOTAL_CUSTOMERS):

            failure_probability = (
                0.03
                + max(0, 15 - watch_hours[i]) * 0.003
                + days_inactive[i] * 0.002
            )

            failure_probability = min(
                failure_probability, 0.40
            )

            customer_payments = []

            for month in range(3):

                random_value = rng.random()

                if random_value < failure_probability:
                    status = "FAILED"
                elif random_value < failure_probability + 0.02:
                    status = "PENDING"
                else:
                    status = "SUCCESS"

                customer_payments.append(status)

            payment_history.append(customer_payments)

        payment_failures = np.array([
            history.count("FAILED")
            for history in payment_history
        ])

        # Generate churn outcomes using historical features.
        churn_score = (
            -2.0
            + (15 - watch_hours) * 0.045
            + (12 - login_count) * 0.055
            + days_inactive * 0.045
            + payment_failures * 0.65
            + (~auto_renewals) * 0.45
        )

        churn_probability = 1 / (
            1 + np.exp(-churn_score)
        )

        churn_labels = rng.binomial(
            1, churn_probability
        )

        subscriptions = []
        activities = []
        payments = []

        for i in range(TOTAL_CUSTOMERS):

            customer_code = f"OTT{i + 1:06d}"

            plan = rng.choice(plans)
            monthly_fee = fees[plan]

            start_date = snapshot_date - timedelta(
                days=int(rng.integers(60, 700))
            )

            if churn_labels[i] == 1:

                subscription_status = "CANCELLED"

                # Churn occurs after the prediction snapshot,
                # within the following 30-day window.
                end_date = snapshot_date + timedelta(
                    days=int(rng.integers(1, 31))
                )

            else:
                subscription_status = "ACTIVE"
                end_date = None

            customer_id = customer_map[customer_code]

            subscriptions.append((
                customer_id,
                plan,
                monthly_fee,
                start_date,
                end_date,
                bool(auto_renewals[i]),
                subscription_status
            ))

            # One row summarizing historical viewing behaviour
            activities.append((
                customer_id,
                snapshot_date,
                round(float(watch_hours[i]), 2),
                int(login_count[i]),
                int(days_inactive[i])
            ))

            # All payment records occur before the snapshot
            for month, status in enumerate(payment_history[i]):

                payment_date = snapshot_date - timedelta(
                    days=30 * (month + 1)
                )

                payments.append((
                    customer_id,
                    payment_date,
                    monthly_fee,
                    status
                ))

        print("Preparing to replace synthetic records...")

        # Delete only the three synthetic-data tables.
        # Existing customers, admins, predictions and
        # retention records remain untouched.
        cursor.execute("DELETE FROM payments")
        cursor.execute("DELETE FROM viewing_activity")
        cursor.execute("DELETE FROM subscriptions")

        cursor.executemany(
            """
            INSERT INTO subscriptions (
                customer_id,
                subscription_plan,
                monthly_fee,
                start_date,
                end_date,
                auto_renewal,
                subscription_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            subscriptions
        )

        cursor.executemany(
            """
            INSERT INTO viewing_activity (
                customer_id,
                activity_date,
                watch_hours,
                login_count,
                days_since_last_login
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            activities
        )

        cursor.executemany(
            """
            INSERT INTO payments (
                customer_id,
                payment_date,
                amount,
                payment_status
            )
            VALUES (%s, %s, %s, %s)
            """,
            payments
        )

        # Commit only after all inserts succeed
        connection.commit()

        print("\nSynthetic dataset regenerated successfully!")
        print("Existing customers preserved:", len(existing_customers))
        print("Snapshot date:", snapshot_date)
        print("Prediction window: 30 days")
        print("Churned customers:", int(churn_labels.sum()))
        print(
            "Active customers:",
            int(TOTAL_CUSTOMERS - churn_labels.sum())
        )
        print("Subscription records:", len(subscriptions))
        print("Viewing records:", len(activities))
        print("Payment records:", len(payments))

    except Exception as error:

        if connection:
            connection.rollback()

        print("\nDataset generation failed:", error)
        print("Database transaction rolled back.")

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    generate_dataset()
