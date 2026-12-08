
from sqlglot import parse_one, exp

from app.schema_inspector import get_database_schema


def validate_schema(sql, schema=None):
    """
    Validate table and column references against database metadata.

    schema can be injected for testing.
    If omitted, the current MySQL database schema is loaded.
    """

    if schema is None:
        schema = get_database_schema()

    # Make table and column lookup case-insensitive.
    normalized_schema = {
        table.lower(): {column.lower() for column in columns}
        for table, columns in schema.items()
    }

    errors = []

    try:
        tree = parse_one(sql, dialect="mysql")

    except Exception as error:
        return {
            "valid": False,
            "errors": [{
                "type": "SQL_PARSE_ERROR",
                "message": str(error)
            }]
        }

    if not isinstance(tree, exp.Select):
        return {
            "valid": False,
            "errors": [{
                "type": "UNSUPPORTED_STATEMENT",
                "message": "Only SELECT queries are supported."
            }]
        }

    # This initial version does not resolve nested query scopes.
    if tree.find(exp.Subquery) or tree.find(exp.CTE):
        return {
            "valid": False,
            "errors": [{
                "type": "UNSUPPORTED_QUERY_SCOPE",
                "message": "Subqueries and CTEs are not supported yet."
            }]
        }

    # Map each table name or alias to its actual table name.
    alias_map = {}
    referenced_tables = []

    for table in tree.find_all(exp.Table):

        actual_table = table.name.lower()
        alias = table.alias_or_name.lower()

        if actual_table not in normalized_schema:
            errors.append({
                "type": "TABLE_NOT_FOUND",
                "message": f"Table '{table.name}' does not exist."
            })
            continue

        alias_map[alias] = actual_table
        referenced_tables.append(actual_table)


    # Validate every column reference.
    for column in tree.find_all(exp.Column):

        if column.is_star:
            continue

        column_name = column.name.lower()
        qualifier = column.table.lower()

        if qualifier:
            # Example: orders.order_id or o.order_id
            actual_table = alias_map.get(qualifier)

            if actual_table is None:
                errors.append({
                    "type": "UNKNOWN_TABLE_REFERENCE",
                    "message": (
                        f"Table or alias '{column.table}' "
                        "is not present in the query."
                    )
                })
                continue

            if actual_table not in normalized_schema:
                continue

            if column_name not in normalized_schema[actual_table]:
                errors.append({
                    "type": "COLUMN_NOT_FOUND",
                    "message": (
                        f"Column '{column.name}' does not exist "
                        f"in table '{actual_table}'."
                    )
                })

        else:
            # Example: SELECT order_id FROM orders
            matching_tables = [
                table
                for table in referenced_tables
                if column_name in normalized_schema[table]
            ]

            if len(matching_tables) == 0:
                errors.append({
                    "type": "COLUMN_NOT_FOUND",
                    "message": (
                        f"Column '{column.name}' does not exist "
                        "in the referenced tables."
                    )
                })

            elif len(matching_tables) > 1:
                errors.append({
                    "type": "AMBIGUOUS_COLUMN",
                    "message": (
                        f"Column '{column.name}' exists in multiple "
                        f"referenced tables: {matching_tables}."
                    )
                })

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


if __name__ == "__main__":

    test_queries = [
        "SELECT orders.order_id FROM orders",

        "SELECT orders.customer_name FROM orders",

        "SELECT o.order_id FROM orders AS o",

        "SELECT * FROM unknown_table"
    ]

    for query in test_queries:

        print("\nSQL:", query)

        result = validate_schema(query)

        print("Valid:", result["valid"])

        for error in result["errors"]:
            print(error["type"], "-", error["message"])
