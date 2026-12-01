from app.query_executor import execute_query


def test_customer_count():
    result = execute_query(
        "SELECT COUNT(*) AS customer_count FROM customers"
    )

    assert result["success"] is True
    assert result["row_count"] == 1
    assert result["rows"][0]["customer_count"] > 0