import mysql.connector
from mysql.connector import Error

from app.config import MYSQL_CONFIG


def get_connection():
    return mysql.connector.connect(**MYSQL_CONFIG)


def test_connection():
    connection = None

    try:
        connection = get_connection()

        if connection.is_connected():
            print("MySQL connection successful")

            cursor = connection.cursor()
            cursor.execute("SELECT DATABASE();")

            database = cursor.fetchone()[0]
            print(f"Connected database: {database}")

    except Error as error:
        print(f"MySQL connection failed: {error}")

    finally:
        if connection is not None and connection.is_connected():
            connection.close()
            print("MySQL connection closed")


if __name__ == "__main__":
    test_connection()