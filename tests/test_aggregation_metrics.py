
from app.metric_contract import TOTAL_ORDER_VALUE_CONTRACT
from app.metric_invariants import verify_metric


def test_correct_total_order_value():

    sql = """
    SELECT
        SUM(orders.total_amount) AS total_order_value
    FROM orders
    """

    result = verify_metric(
        sql,
        TOTAL_ORDER_VALUE_CONTRACT,
    )

    assert result["passed"] is True


def test_incorrect_total_order_value():

    sql = """
    SELECT
        COUNT(orders.order_id) AS total_order_value
    FROM orders
    """

    result = verify_metric(
        sql,
        TOTAL_ORDER_VALUE_CONTRACT,
    )

    assert result["passed"] is False

def test_aggregation_inside_unrelated_subquery_is_rejected():

    sql = """
    SELECT
        COUNT(orders.order_id) AS total_order_value,
        (
            SELECT SUM(orders.total_amount)
            FROM orders
        ) AS unrelated_value
    FROM orders
    """

    result = verify_metric(
        sql,
        TOTAL_ORDER_VALUE_CONTRACT,
    )

    assert result["passed"] is False
