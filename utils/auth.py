
import bcrypt
from database.db_connection import get_connection


def verify_admin(username, password):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            SELECT password_hash
            FROM admins
            WHERE username = %s
        """

        cursor.execute(query, (username,))
        result = cursor.fetchone()

        if result is None:
            return False

        stored_hash = result[0].encode("utf-8")

        return bcrypt.checkpw(
            password.encode("utf-8"),
            stored_hash
        )

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


def record_login(username, status):

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO admin_login_logs
            (username, login_status)
            VALUES (%s, %s)
        """

        cursor.execute(query, (username, status))
        connection.commit()

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
