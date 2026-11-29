
from database.db_connection import get_connection


def save_churn_prediction(customer_id, prediction):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO churn_predictions
            (
                customer_id,
                churn_probability,
                risk_level,
                model_version
            )
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (
                customer_id,
                prediction["churn_probability"],
                prediction["risk_level"],
                prediction["model_name"]
            )
        )

        connection.commit()

        return cursor.lastrowid

    except Exception:
        if connection:
            connection.rollback()
        raise

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
