
import os
import pandas as pd

from database.db_connection import get_connection


def prepare_dataset():

    connection = None
    cursor = None

    try:
        print("Connecting to MySQL...")

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                c.customer_id,
                s.subscription_plan,
                s.monthly_fee,

                DATEDIFF(
                    va.activity_date,
                    s.start_date
                ) AS tenure_days,

                s.auto_renewal,
                va.watch_hours,
                va.login_count,
                va.days_since_last_login,

                COALESCE(p.total_payments, 0) AS total_payments,
                COALESCE(p.failed_payments, 0) AS failed_payments,

                CASE
                    WHEN s.end_date > va.activity_date
                     AND s.end_date <= DATE_ADD(
                         va.activity_date,
                         INTERVAL 30 DAY
                     )
                    THEN 1
                    ELSE 0
                END AS churn

            FROM customers c

            INNER JOIN subscriptions s
                ON c.customer_id = s.customer_id

            INNER JOIN viewing_activity va
                ON c.customer_id = va.customer_id

            LEFT JOIN (
                SELECT
                    customer_id,
                    COUNT(*) AS total_payments,

                    SUM(
                        CASE
                            WHEN payment_status = 'FAILED'
                            THEN 1
                            ELSE 0
                        END
                    ) AS failed_payments

                FROM payments

                WHERE payment_date <= (
                    SELECT MAX(activity_date)
                    FROM viewing_activity
                )

                GROUP BY customer_id

            ) p
                ON c.customer_id = p.customer_id

            WHERE
                s.end_date IS NULL
                OR s.end_date > va.activity_date
        """

        print("Fetching customer data...")

        cursor.execute(query)
        records = cursor.fetchall()

        df = pd.DataFrame(records)

        if df.empty:
            raise ValueError("No eligible customer records found.")

        # Validate required data
        required_columns = [
            "customer_id",
            "subscription_plan",
            "monthly_fee",
            "tenure_days",
            "auto_renewal",
            "watch_hours",
            "login_count",
            "days_since_last_login",
            "total_payments",
            "failed_payments",
            "churn"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing columns: {missing_columns}"
            )

        # Handle missing numerical values
        numerical_columns = [
            "monthly_fee",
            "tenure_days",
            "watch_hours",
            "login_count",
            "days_since_last_login",
            "total_payments",
            "failed_payments"
        ]

        df[numerical_columns] = (
            df[numerical_columns].fillna(0)
        )

        df["subscription_plan"] = (
            df["subscription_plan"].fillna("Unknown")
        )

        df["churn"] = df["churn"].astype(int)

        if not df["churn"].isin([0, 1]).all():
            raise ValueError("Invalid churn labels detected.")

        # Identify the prediction snapshot date
        snapshot_date = pd.to_datetime(
            pd.read_sql(
                "SELECT MAX(activity_date) AS snapshot_date "
                "FROM viewing_activity",
                connection
            )["snapshot_date"].iloc[0]
        ).date()

        # Save processed dataset
        output_folder = os.path.join("data", "processed")
        os.makedirs(output_folder, exist_ok=True)

        output_file = os.path.join(
            output_folder,
            "ott_churn_dataset.csv"
        )

        df.to_csv(output_file, index=False)

        print("\nDataset prepared successfully!")
        print("Snapshot date:", snapshot_date)
        print("Prediction window: 30 days")
        print("Total eligible records:", len(df))
        print("Active customers:", (df["churn"] == 0).sum())
        print("Churned customers:", (df["churn"] == 1).sum())
        print("Excluded customers:", 5000 - len(df))
        print("Missing values:", df.isnull().sum().sum())
        print("Duplicate rows:", df.duplicated().sum())
        print("Saved at:", output_file)

        print("\nDataset preview:")
        print(df.head())

    except Exception as error:
        print("\nDataset preparation failed:", error)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    prepare_dataset()
