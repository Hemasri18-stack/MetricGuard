AVERAGE_ORDER_VALUE_CONTRACT = {
    "metric": "average_order_value",
    "entity": "order",
    "measure": "orders.total_amount",
    "numerator": {
        "function": "SUM",
        "column": "orders.total_amount",
    },
    "denominator": {
        "function": "COUNT",
        "column": "orders.order_id",
    },
    "grain": "order",
}

TOTAL_ORDER_VALUE_CONTRACT = {
    "metric": "total_order_value",
    "entity": "order",
    "measure": "orders.total_amount",
    "aggregation": {
        "function": "SUM",
        "column": "orders.total_amount",
    },
    "grain": "order",
}
