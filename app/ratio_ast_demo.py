import sqlglot
from sqlglot import exp


sql = """
SELECT
    COUNT(orders.order_id) / SUM(orders.total_amount)
    AS average_order_value
FROM orders
"""

tree = sqlglot.parse_one(sql, dialect="mysql")

division = next(tree.find_all(exp.Div))

print("Division:")
print(division)

print("\nLeft side:")
print(division.left)

print("\nLeft type:")
print(type(division.left))

print("\nRight side:")
print(division.right)

print("\nRight type:")
print(type(division.right))