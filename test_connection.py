from database.db_connection import get_connection

connection = None

try:
    connection = get_connection()

    print("Database connected successfully!")
    print("MySQL server version:", connection.server_info)

except Exception as error:
    print("Connection test failed:", error)

finally:
    if connection and connection.is_connected():
        connection.close()