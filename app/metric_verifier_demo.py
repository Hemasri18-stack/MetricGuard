from app.metric_contract import AVERAGE_ORDER_VALUE_CONTRACT
from app.metric_invariants import verify_metric


def main():
    sql = """
SELECT
    COUNT(orders.order_id) /
    NULLIF(SUM(orders.total_amount), 0)
    AS average_order_value
FROM orders
"""

    result = verify_metric(
        sql,
        AVERAGE_ORDER_VALUE_CONTRACT,
    )

    print("Metric:", result["metric"])
    print("Overall result:", "PASS" if result["passed"] else "FAIL")

    print("\nInvariant checks:")

    for check in result["checks"]:
        status = "PASS" if check["passed"] else "FAIL"

        print(f"[{status}] {check['name']}")
        print(f"       {check['message']}")


if __name__ == "__main__":
    main()