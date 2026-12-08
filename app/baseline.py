
from app.query_executor import execute_query
from app.sql_validator import validate_sql
from app.schema_validator import validate_schema
from app.metric_invariants import verify_metric
from app.join_analyzer import analyze_join_fanout


def run_baseline(sql, metric_contract, allow_warnings=False):

    report = {
        "success": False,
        "stage": "initialization",
        "metric": metric_contract["metric"],
        "validation": {},
        "execution": None
    }

    # STAGE 1: SQL validation
    try:
        sql_result = validate_sql(sql)

    except Exception as error:
        report["stage"] = "sql_validation"
        report["validation"]["sql"] = {
            "passed": False,
            "error": str(error)
        }
        return report

    report["validation"]["sql"] = sql_result

    if not sql_result["valid"]:
        report["stage"] = "sql_validation"
        return report

    # STAGE 2: Schema validation
    try:
        schema_result = validate_schema(sql)

    except Exception as error:
        report["stage"] = "schema_validation"
        report["validation"]["schema"] = {
            "passed": False,
            "error": str(error)
        }
        return report

    report["validation"]["schema"] = schema_result

    if not schema_result["valid"]:
        report["stage"] = "schema_validation"
        return report

    # STAGE 3: Metric contract validation
    try:
        metric_result = verify_metric(sql, metric_contract)

    except Exception as error:
        report["stage"] = "metric_validation"
        report["validation"]["metric"] = {
            "passed": False,
            "error": str(error)
        }
        return report

    report["validation"]["metric"] = metric_result

    if not metric_result["passed"]:
        report["stage"] = "metric_validation"
        return report

    # STAGE 4: Join fan-out analysis
    try:
        join_result = analyze_join_fanout(
            sql,
            metric_contract
        )

    except Exception as error:
        report["stage"] = "join_analysis"
        report["validation"]["joins"] = {
            "passed": False,
            "error": str(error)
        }
        return report

    report["validation"]["joins"] = join_result

    if join_result["errors"]:
        report["stage"] = "join_analysis"
        return report

    if join_result["warnings"] and not allow_warnings:
        report["stage"] = "join_warning"
        return report

    # STAGE 5: Query execution
    try:
        execution_result = execute_query(sql)

    except Exception as error:
        report["stage"] = "execution"
        report["execution"] = {
            "success": False,
            "error": str(error)
        }
        return report

    report["execution"] = execution_result

    if not execution_result["success"]:
        report["stage"] = "execution"
        return report

    report["success"] = True
    report["stage"] = "completed"

    return report


if __name__ == "__main__":

    from app.metric_contract import TOTAL_ORDER_VALUE_CONTRACT

    sql = """
    SELECT SUM(orders.total_amount)
    FROM orders
    """

    result = run_baseline(
        sql,
        TOTAL_ORDER_VALUE_CONTRACT
    )

    print("\nSENTINELSQL VALIDATION REPORT")
    print("=" * 50)

    print("Success:", result["success"])
    print("Stage:", result["stage"])
    print("Metric:", result["metric"])

    for stage, details in result["validation"].items():
        print(f"\n{stage.upper()} VALIDATION")
        print(details)

    print("\nEXECUTION")
    print(result["execution"])
