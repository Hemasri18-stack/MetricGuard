
from app.db import get_connection


def get_database_relationships():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        query = """
        SELECT
            k.TABLE_NAME,
            k.COLUMN_NAME,
            k.REFERENCED_TABLE_NAME,
            k.REFERENCED_COLUMN_NAME,
            k.CONSTRAINT_NAME,

            (
                SELECT COUNT(*)
                FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE k2
                WHERE k2.TABLE_SCHEMA = k.TABLE_SCHEMA
                  AND k2.TABLE_NAME = k.TABLE_NAME
                  AND k2.CONSTRAINT_NAME = k.CONSTRAINT_NAME
            ) AS fk_column_count,

            (
                SELECT COUNT(*)
                FROM INFORMATION_SCHEMA.STATISTICS s
                WHERE s.TABLE_SCHEMA = k.TABLE_SCHEMA
                  AND s.TABLE_NAME = k.TABLE_NAME
                  AND s.COLUMN_NAME = k.COLUMN_NAME
                  AND s.NON_UNIQUE = 0
                  AND s.INDEX_NAME IN (
                      SELECT s2.INDEX_NAME
                      FROM INFORMATION_SCHEMA.STATISTICS s2
                      WHERE s2.TABLE_SCHEMA = k.TABLE_SCHEMA
                        AND s2.TABLE_NAME = k.TABLE_NAME
                      GROUP BY s2.INDEX_NAME
                      HAVING COUNT(*) = 1
                  )
            ) > 0 AS child_column_unique

        FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE k

        WHERE k.TABLE_SCHEMA = DATABASE()
          AND k.REFERENCED_TABLE_NAME IS NOT NULL

        ORDER BY k.TABLE_NAME, k.COLUMN_NAME
        """

        cursor.execute(query)
        rows = cursor.fetchall()

        relationships = []

        for row in rows:

            (
                child_table,
                child_column,
                parent_table,
                parent_column,
                constraint,
                fk_column_count,
                child_column_unique
            ) = row

            # This initial implementation classifies
            # single-column foreign keys only.
            if fk_column_count > 1:
                cardinality = "UNKNOWN_COMPOSITE_FK"

            elif child_column_unique:
                cardinality = "ONE_TO_ONE"

            else:
                cardinality = "MANY_TO_ONE"

            relationships.append({
                "child_table": child_table,
                "child_column": child_column,
                "parent_table": parent_table,
                "parent_column": parent_column,
                "constraint": constraint,
                "fk_column_count": fk_column_count,
                "child_column_unique": bool(child_column_unique),
                "cardinality": cardinality
            })

        return relationships

    finally:

        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()


if __name__ == "__main__":

    relationships = get_database_relationships()

    print("DATABASE RELATIONSHIPS WITH CARDINALITY")
    print("=" * 70)

    for relation in relationships:

        print(
            f"{relation['child_table']}."
            f"{relation['child_column']}"
            f" -> "
            f"{relation['parent_table']}."
            f"{relation['parent_column']}"
        )

        print(
            f"  Cardinality: {relation['cardinality']}"
        )

        print(
            f"  Child column unique: "
            f"{relation['child_column_unique']}"
        )

    print("\nTotal relationships:", len(relationships))
