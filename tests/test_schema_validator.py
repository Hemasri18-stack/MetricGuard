
from app.schema_validator import validate_schema


# Small test schema; no MySQL connection is required.
TEST_SCHEMA = {
    "orders": [
        "order_id",
        "customer_id",
        "total_amount"
    ],
    "customers": [
        "customer_id",
        "customer_name",
        "email"
    ]
}


def test_valid_qualified_column():
    result = validate_schema(
        "SELECT orders.order_id FROM orders",
        TEST_SCHEMA
    )

    assert result["valid"] is True


def test_nonexistent_table():
    result = validate_schema(
        "SELECT * FROM products",
        TEST_SCHEMA
    )

    assert result["valid"] is False
    assert result["errors"][0]["type"] == "TABLE_NOT_FOUND"


def test_nonexistent_column():
    result = validate_schema(
        "SELECT orders.customer_name FROM orders",
        TEST_SCHEMA
    )

    assert result["valid"] is False
    assert result["errors"][0]["type"] == "COLUMN_NOT_FOUND"


def test_valid_table_alias():
    result = validate_schema(
        "SELECT o.order_id FROM orders AS o",
        TEST_SCHEMA
    )

    assert result["valid"] is True


def test_ambiguous_unqualified_column():
    result = validate_schema(
        """
        SELECT customer_id
        FROM orders
        JOIN customers
        ON orders.customer_id = customers.customer_id
        """,
        TEST_SCHEMA
    )

    assert result["valid"] is False
    assert any(
        error["type"] == "AMBIGUOUS_COLUMN"
        for error in result["errors"]
    )


def test_unqualified_column_in_single_table():
    result = validate_schema(
        "SELECT order_id FROM orders",
        TEST_SCHEMA
    )

    assert result["valid"] is True
