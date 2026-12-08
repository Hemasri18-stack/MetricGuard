import sqlglot
from sqlglot import exp


sql = """
SELECT
    SUM(orders.total_amount) / COUNT(orders.order_id)
    AS average_order_value
FROM orders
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