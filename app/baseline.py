from app.query_executor import execute_query
from app.sql_validator import validate_sql


def run_baseline(sql):
    validation = validate_sql(sql)

    if not validation["valid"]:
        return {
            "success": False,
            "stage": "validation",
            "error": validation["reason"],
        }

    result = execute_query(sql)

    if not result["success"]:
        return {
            "success": False,
            "stage": "execution",
            "error": result["error"],
        }

    return {
        "success": True,
        "stage": "completed",
        "rows": result["rows"],
        "row_count": result["row_count"],
    }


if __name__ == "__main__":
    sql =sql = """
DROP TABLE customers
"""

    result = run_baseline(sql)

    print(result)