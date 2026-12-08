import sqlglot
from sqlglot import exp


def get_function_signature(function):
    function_name = function.sql_name().upper()

    expression = function.this

    if expression is None:
        return function_name, None

    column_name = expression.sql(dialect="mysql")

    return function_name, column_name


def find_ratio_expression(tree):
    for division in tree.find_all(exp.Div):
        return division.left, division.right

    return None, None

def normalize_expression(expression):

    if isinstance(expression, exp.Nullif):

        value_expression = expression.this
        zero_expression = expression.expression

        if (
            isinstance(zero_expression, exp.Literal)
            and zero_expression.is_number
            and zero_expression.this == "0"
        ):
            return normalize_expression(value_expression)

    return expression

def check_numerator(numerator, contract):
    expected_function = contract["numerator"]["function"]
    expected_column = contract["numerator"]["column"]

    if numerator is None:
        return {
            "name": "NUMERATOR_MATCH",
            "passed": False,
            "message": "Required numerator was not found.",
        }

    if not isinstance(numerator, exp.Func):
        return {
            "name": "NUMERATOR_MATCH",
            "passed": False,
            "message": "Numerator is not an aggregate function.",
        }

    actual_function, actual_column = get_function_signature(numerator)

    if (
        actual_function == expected_function
        and actual_column == expected_column
    ):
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
            f"but detected {actual_function}({actual_column})."
        ),
    }


def check_denominator(denominator, contract):
    expected_function = contract["denominator"]["function"]
    expected_column = contract["denominator"]["column"]

    if denominator is None:
        return {
            "name": "DENOMINATOR_MATCH",
            "passed": False,
            "message": "Required denominator was not found.",
        }

    if not isinstance(denominator, exp.Func):
        return {
            "name": "DENOMINATOR_MATCH",
            "passed": False,
            "message": "Denominator is not an aggregate function.",
        }

    actual_function, actual_column = get_function_signature(denominator)

    if (
        actual_function == expected_function
        and actual_column == expected_column
    ):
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
            f"but detected {actual_function}({actual_column})."
        ),
    }



def verify_metric(sql, contract):
    tree = sqlglot.parse_one(sql, dialect="mysql")

    # AGGREGATION-BASED METRIC

    # AGGREGATION-BASED METRIC
    if "aggregation" in contract:

        aggregation = contract["aggregation"]

        expected_function = aggregation["function"]
        expected_column = aggregation["column"]

        found = False

        # Inspect only top-level SELECT expressions.
        for projection in tree.expressions:

            # Remove the output alias, if present.
            if isinstance(projection, exp.Alias):
                projection = projection.this

            # Require the selected expression itself
            # to be the expected aggregate.
            if isinstance(projection, exp.Func):

                actual_function, actual_column = (
                    get_function_signature(projection)
                )

                if (
                    actual_function == expected_function
                    and actual_column == expected_column
                ):
                    found = True
                    break

        checks = [{
            "name": "AGGREGATION_MATCH",
            "passed": found,
            "message": (
                "Aggregation matches the metric contract."
                if found
                else (
                    f"Expected selected expression "
                    f"{expected_function}({expected_column})."
                )
            ),
        }]

        return {
            "metric": contract["metric"],
            "passed": found,
            "checks": checks,
        }

    # RATIO-BASED METRIC
    numerator, denominator = find_ratio_expression(tree)

    numerator = normalize_expression(numerator)
    denominator = normalize_expression(denominator)

    if numerator is None or denominator is None:
        return {
            "metric": contract["metric"],
            "passed": False,
            "checks": [
                {
                    "name": "RATIO_STRUCTURE",
                    "passed": False,
                    "message": (
                        "Could not find the expected "
                        "numerator/denominator division."
                    ),
                }
            ],
        }

    numerator_check = check_numerator(
        numerator,
        contract,
    )

    denominator_check = check_denominator(
        denominator,
        contract,
    )

    checks = [
        numerator_check,
        denominator_check,
    ]

    return {
        "metric": contract["metric"],
        "passed": all(check["passed"] for check in checks),
        "checks": checks,
    }
