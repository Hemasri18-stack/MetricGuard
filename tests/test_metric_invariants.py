
from app.metric_contract import AVERAGE_ORDER_VALUE_CONTRACT
from app.metric_invariants import verify_metric


def test_correct_aov_query():
    sql = """
    SELECT
        SUM(orders.total_amount) /
        COUNT(orders.order_id) AS average_order_value
    FROM orders
    """

    result = verify_metric(sql, AVERAGE_ORDER_VALUE_CONTRACT)

    assert result["passed"] is True


def test_correct_aov_query_with_nullif():
    sql = """
    SELECT
        SUM(orders.total_amount) /
        NULLIF(COUNT(orders.order_id), 0)
        AS average_order_value
    FROM orders
    """

    result = verify_metric(sql, AVERAGE_ORDER_VALUE_CONTRACT)

    assert result["passed"] is True


def test_reversed_aov_query():
    sql = """
    SELECT
        COUNT(orders.order_id) /
        SUM(orders.total_amount) AS average_order_value
    FROM orders
    """

    result = verify_metric(sql, AVERAGE_ORDER_VALUE_CONTRACT)

    assert result["passed"] is False


def test_reversed_aov_query_with_nullif():
    sql = """
    SELECT
        COUNT(orders.order_id) /
        NULLIF(SUM(orders.total_amount), 0)
        AS average_order_value
    FROM orders
    """

    result = verify_metric(sql, AVERAGE_ORDER_VALUE_CONTRACT)

    assert result["passed"] is False
