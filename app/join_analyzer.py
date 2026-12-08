
from sqlglot import parse_one, exp

from app.relationship_inspector import get_database_relationships


def analyze_join_fanout(sql, metric_contract, relationships=None):

    if relationships is None:
        relationships = get_database_relationships()

    try:
        tree = parse_one(sql, dialect="mysql")

    except Exception as error:
        return {
            "valid": False,
            "warnings": [],
            "errors": [f"SQL parsing failed: {error}"]
        }

    if not isinstance(tree, exp.Select):
        return {
            "valid": False,
            "warnings": [],
            "errors": ["Only SELECT queries are supported."]
        }

    measure = metric_contract.get("measure", "")

    if "." not in measure:
        return {
            "valid": False,
            "warnings": [],
            "errors": ["Metric measure must be table-qualified."]
        }

    metric_table = measure.split(".")[0].lower()

    alias_map = {}

    from_clause = tree.args.get("from_")

    if from_clause is not None:
        base_table = from_clause.this

        if isinstance(base_table, exp.Table):
            alias_map[base_table.alias_or_name.lower()] = (
                base_table.name.lower()
            )

    joins = tree.args.get("joins") or []

    for join in joins:
        joined_table = join.this

        if isinstance(joined_table, exp.Table):
            alias_map[joined_table.alias_or_name.lower()] = (
                joined_table.name.lower()
            )

    warnings = []

    for join in joins:

        on_expression = join.args.get("on")

        if on_expression is None:
            continue

        for equality in on_expression.find_all(exp.EQ):

            left = equality.this
            right = equality.expression

            if not isinstance(left, exp.Column):
                continue

            if not isinstance(right, exp.Column):
                continue

            if not left.table or not right.table:
                continue

            left_table = alias_map.get(left.table.lower())
            right_table = alias_map.get(right.table.lower())

            if not left_table or not right_table:
                continue

            left_column = left.name.lower()
            right_column = right.name.lower()

            for relation in relationships:

                child_table = relation["child_table"].lower()
                child_column = relation["child_column"].lower()

                parent_table = relation["parent_table"].lower()
                parent_column = relation["parent_column"].lower()

                match = (
                    left_table == child_table
                    and left_column == child_column
                    and right_table == parent_table
                    and right_column == parent_column
                ) or (
                    right_table == child_table
                    and right_column == child_column
                    and left_table == parent_table
                    and left_column == parent_column
                )

                if not match:
                    continue

                # Only joins where the metric table is the parent
                # can multiply rows at the metric's parent grain.
                if parent_table != metric_table:
                    continue

                cardinality = relation.get(
                    "cardinality",
                    "UNKNOWN"
                )

                if cardinality == "MANY_TO_ONE":

                    warnings.append({
                        "type": "POTENTIAL_JOIN_FANOUT",
                        "metric": metric_contract["metric"],
                        "metric_table": metric_table,
                        "child_table": child_table,
                        "cardinality": cardinality,
                        "message": (
                            f"Joining '{metric_table}' with "
                            f"'{child_table}' may duplicate "
                            "the metric's grain."
                        )
                    })

                elif cardinality == "UNKNOWN_COMPOSITE_FK":

                    warnings.append({
                        "type": "UNKNOWN_JOIN_CARDINALITY",
                        "metric": metric_contract["metric"],
                        "metric_table": metric_table,
                        "child_table": child_table,
                        "cardinality": cardinality,
                        "message": (
                            f"Cannot establish join cardinality "
                            f"for '{metric_table}' and '{child_table}'."
                        )
                    })

    return {
        "valid": len(warnings) == 0,
        "warnings": warnings,
        "errors": []
    }


if __name__ == "__main__":

    from app.metric_contract import TOTAL_ORDER_VALUE_CONTRACT

    query = """
    SELECT SUM(orders.total_amount)
    FROM orders
    JOIN order_items
        ON orders.order_id = order_items.order_id
    """

    result = analyze_join_fanout(
        query,
        TOTAL_ORDER_VALUE_CONTRACT
    )

    print("Fan-out analysis")
    print("=" * 50)
    print("Safe:", result["valid"])

    for warning in result["warnings"]:
        print(warning["type"])
        print(warning["message"])
