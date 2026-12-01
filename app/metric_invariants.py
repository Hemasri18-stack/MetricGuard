import sqlglot
from sqlglot import exp


def check_numerator(tree, contract):
    expected_function = contract["numerator"]["function"]
    expected_column = contract["numerator"]["column"]

    for function in tree.find_all(exp.Func):
        function_name = function.sql_name().upper()

        if function_name == expected_function:
            expression = function.this

            if expression is not None:
                column_name = expression.sql(dialect="mysql")

                if column_name == expected_column:
                    return {
                        "name": "NUMERATOR_MATCH",
                        "passed": True,
                        "message": "Numerator matches the metric contract.",
                    }

    return {
        "name": "NUMERATOR_MATCH",
        "passed": False,
        "message": (
            f"Expected {expected_function}({expected_column}) "
            "but the required numerator was not found."
        ),
    }


def check_denominator(tree, contract):
    expected_function = contract["denominator"]["function"]
    expected_column = contract["denominator"]["column"]

    for function in tree.find_all(exp.Func):
        function_name = function.sql_name().upper()

        if function_name == expected_function:
            expression = function.this

            if expression is not None:
                column_name = expression.sql(dialect="mysql")

                if column_name == expected_column:
                    return {
                        "name": "DENOMINATOR_MATCH",
                        "passed": True,
                        "message": "Denominator matches the metric contract.",
                    }

    return {
        "name": "DENOMINATOR_MATCH",
        "passed": False,
        "message": (
            f"Expected {expected_function}({expected_column}) "
            "but the required denominator was not found."
        ),
    }


def verify_metric(sql, contract):
    tree = sqlglot.parse_one(sql, dialect="mysql")

    checks = [
        check_numerator(tree, contract),
        check_denominator(tree, contract),
    ]

    return {
        "metric": contract["metric"],
        "passed": all(check["passed"] for check in checks),
        "checks": checks,
    }