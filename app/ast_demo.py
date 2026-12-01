import sqlglot
from sqlglot import exp


sql = """
SELECT
    region,
    COUNT(DISTINCT customer_id) AS customers
FROM orders
GROUP BY region
"""

tree = sqlglot.parse_one(sql, dialect="mysql")

print("SQL:")
print(sql)

print("\nAST:")
print(tree)

print("\nTables:")
for table in tree.find_all(exp.Table):
    print(table.name)

print("\nColumns:")
for column in tree.find_all(exp.Column):
    print(column.name)

print("\nFunctions:")
for function in tree.find_all(exp.Func):
    print(function.sql())