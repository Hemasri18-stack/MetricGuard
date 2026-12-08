
from app.join_analyzer import analyze_join_fanout
from app.metric_contract import TOTAL_ORDER_VALUE_CONTRACT


TEST_RELATIONSHIPS = [
    {
        "child_table": "order_items",
        "child_column": "order_id",
        "parent_table": "orders",
        "parent_column": "order_id",
        "constraint": "fk_order_items_orders",
        "cardinality": "MANY_TO_ONE"
    },
    {
        "child_table": "orders",
        "child_column": "customer_id",
        "parent_table": "customers",
        "parent_column": "customer_id",
        "constraint": "fk_orders_customers",
        "cardinality": "MANY_TO_ONE"
    }
]


def test_one_to_many_join_detects_fanout():

    query = """
    SELECT SUM(orders.total_amount)
    FROM orders
    JOIN order_items
        ON orders.order_id = order_items.order_id
    """

    result = analyze_join_fanout(
        query,
        TOTAL_ORDER_VALUE_CONTRACT,
        TEST_RELATIONSHIPS
    )

    assert result["valid"] is False
    assert len(result["warnings"]) == 1
    assert result["warnings"][0]["type"] == "POTENTIAL_JOIN_FANOUT"


def test_many_to_one_join_does_not_flag_fanout():

    query = """
    SELECT SUM(orders.total_amount)
    FROM orders
    JOIN customers
        ON orders.customer_id = customers.customer_id
    """

    result = analyze_join_fanout(
        query,
        TOTAL_ORDER_VALUE_CONTRACT,
        TEST_RELATIONSHIPS
    )

    assert result["valid"] is True
    assert len(result["warnings"]) == 0


def test_one_to_one_join_does_not_flag_fanout():

    relationships = [
        {
            "child_table": "orders",
            "child_column": "customer_id",
            "parent_table": "customers",
            "parent_column": "customer_id",
            "constraint": "fk_orders_customers",
            "cardinality": "ONE_TO_ONE"
        }
    ]

    query = """
    SELECT SUM(orders.total_amount)
    FROM orders
    JOIN customers
        ON orders.customer_id = customers.customer_id
    """

    result = analyze_join_fanout(
        query,
        TOTAL_ORDER_VALUE_CONTRACT,
        relationships
    )

    assert result["valid"] is True
    assert len(result["warnings"]) == 0
