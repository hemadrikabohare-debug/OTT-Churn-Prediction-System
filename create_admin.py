
import re
import getpass
import bcrypt
import mysql.connector

from database.db_connection import get_connection


def create_admin():

    username = input("Enter admin username: ").strip()

    if not re.fullmatch(r"(?=.*[A-Za-z])[A-Za-z0-9_]{4,50}", username):
     print("Username must be 4-50 characters, contain at least one letter, and use only letters, numbers, or underscores.")
     return

    password = getpass.getpass("Enter admin password: ")
    confirm_password = getpass.getpass("Confirm admin password: ")

    if len(password) < 4:
        print("Password must contain at least 4 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        password_hash = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt(rounds=12)
        ).decode("utf-8")

        query = """
            INSERT INTO admins (username, password_hash)
            VALUES (%s, %s)
        """

        cursor.execute(query, (username, password_hash))
        connection.commit()

        print("\nAdmin account created successfully!")

    except mysql.connector.IntegrityError:
        print("This username already exists.")

    except mysql.connector.Error as error:
        if connection:
            connection.rollback()
        print(f"Database error: {error}")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    create_admin()
