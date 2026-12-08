
from app.db import get_connection


def get_database_schema():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
        SELECT
            TABLE_NAME,
            COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE()
        ORDER BY TABLE_NAME, ORDINAL_POSITION
        """

        cursor.execute(query)

        rows = cursor.fetchall()

        schema = {}

        for table_name, column_name in rows:

            if table_name not in schema:
                schema[table_name] = []

            schema[table_name].append(column_name)

        return schema

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":

    schema = get_database_schema()

    print("DATABASE SCHEMA")
    print("=" * 50)

    for table, columns in schema.items():

        print(f"\nTable: {table}")

        for column in columns:
            print(f"  - {column}")

    print("\nTotal tables:", len(schema))
