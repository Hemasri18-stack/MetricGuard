from mysql.connector import Error

from app.db import get_connection


def execute_query(sql):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(sql)

        results = cursor.fetchall()

        return {
            "success": True,
            "rows": results,
            "row_count": len(results),
            "error": None,
        }

    except Error as error:
        return {
            "success": False,
            "rows": [],
            "row_count": 0,
            "error": str(error),
        }

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()