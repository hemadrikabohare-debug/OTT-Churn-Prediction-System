
from database.db_connection import get_connection


def get_active_customers():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                c.customer_id,
                c.customer_code
            FROM customers c
            INNER JOIN subscriptions s
                ON s.customer_id = c.customer_id
            WHERE s.subscription_status = 'ACTIVE'
            ORDER BY c.customer_code
        """

        cursor.execute(query)
        return cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


def get_customer_features(customer_id):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT
                s.subscription_plan,
                s.monthly_fee,

                DATEDIFF(
                    COALESCE(va.activity_date, CURDATE()),
                    s.start_date
                ) AS tenure_days,

                s.auto_renewal,
                va.watch_hours,
                va.login_count,
                va.days_since_last_login,

                COALESCE(p.total_payments, 0) AS total_payments,
                COALESCE(p.failed_payments, 0) AS failed_payments

            FROM subscriptions s

            LEFT JOIN viewing_activity va
                ON va.activity_id = (
                    SELECT va2.activity_id
                    FROM viewing_activity va2
                    WHERE va2.customer_id = s.customer_id
                    ORDER BY va2.activity_date DESC, va2.activity_id DESC
                    LIMIT 1
                )

            LEFT JOIN (
                SELECT
                    customer_id,
                    COUNT(*) AS total_payments,
                    SUM(
                        CASE
                            WHEN payment_status = 'FAILED'
                            THEN 1 ELSE 0
                        END
                    ) AS failed_payments
                FROM payments
                GROUP BY customer_id
            ) p
                ON p.customer_id = s.customer_id

            WHERE s.customer_id = %s
              AND s.subscription_status = 'ACTIVE'

            ORDER BY s.start_date DESC, s.subscription_id DESC
            LIMIT 1
        """

        cursor.execute(query, (customer_id,))
        return cursor.fetchone()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
