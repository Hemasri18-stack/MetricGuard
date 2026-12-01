import sqlglot


def validate_sql(sql):
    try:
        tree = sqlglot.parse_one(sql, dialect="mysql")

        if tree.key != "select":
            return {
                "valid": False,
                "reason": "Only SELECT statements are allowed.",
            }

        return {
            "valid": True,
            "reason": None,
            "ast": tree,
        }

    except Exception as error:
        return {
            "valid": False,
            "reason": str(error),
            "ast": None,
        }