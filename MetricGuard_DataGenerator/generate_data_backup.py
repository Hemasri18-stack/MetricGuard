"""
MetricGuard realistic data generator
-------------------------------------

IMPORTANT:
- This script assumes the MetricGuard MySQL schema already exists.
- It does NOT create or modify tables.
- Change MYSQL_PASSWORD before running.
- Run the small TEST mode first.
"""

import random
import string
import sys
import time
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
from faker import Faker
from tqdm import tqdm


# ============================================================
# CONFIGURATION
# ============================================================

MYSQL_HOST = "localhost"
MYSQL_PORT = 3306
MYSQL_USER = "root"
MYSQL_PASSWORD = "hemasri2007selvakumar"
MYSQL_DATABASE = "metricguard_analytics"

# Start with TEST. Change to "full" only after the test succeeds.
RUN_MODE = "test"

# Set True only when you intentionally want to delete existing data.
RESET_DATABASE = False

SEED = 42
BATCH_SIZE = 1000

fake = Faker("en_IN")
Faker.seed(SEED)
random.seed(SEED)


SIZES = {
    "test": {
        "customers": 100,
        "addresses_per_customer_max": 2,
        "categories": 6,
        "subcategories": 12,
        "brands": 20,
        "products": 200,
        "warehouses": 3,
        "orders": 500,
        "campaigns": 8,
        "segments": 5,
        "feedback": 100,
        "support_tickets": 100,
    },
    "full": {
        "customers": 10_000,
        "addresses_per_customer_max": 2,
        "categories": 15,
        "subcategories": 45,
        "brands": 100,
        "products": 1_000,
        "warehouses": 8,
        "orders": 50_000,
        "campaigns": 30,
        "segments": 8,
        "feedback": 10_000,
        "support_tickets": 15_000,
    },
}


# ============================================================
# HELPERS
# ============================================================

def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def rand_money(low, high):
    return money(random.uniform(low, high))


def random_datetime(start, end):
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, max(1, seconds)))


def weighted_choice(values, weights):
    return random.choices(values, weights=weights, k=1)[0]


def chunked(rows, size=BATCH_SIZE):
    for i in range(0, len(rows), size):
        yield rows[i:i + size]


def insert_many(cursor, sql, rows):
    for batch in chunked(rows):
        cursor.executemany(sql, batch)


def progress(label, iterable):
    return tqdm(iterable, desc=label, unit="row")


# ============================================================
# CONNECTION
# ============================================================

def connect():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        autocommit=False,
    )


# ============================================================
# RESET
# ============================================================

TABLES = [
    "ticket_events",
    "support_tickets",
    "customer_feedback",
    "customer_segment_memberships",
    "customer_segments",
    "ad_clicks",
    "customer_campaigns",
    "campaign_channels",
    "campaigns",
    "delivery_events",
    "shipment_items",
    "shipments",
    "shipping_addresses",
    "stock_adjustments",
    "inventory_transactions",
    "inventory",
    "warehouses",
    "refunds",
    "return_items",
    "returns",
    "payments",
    "order_items",
    "orders",
    "customer_addresses",
    "products",
    "brands",
    "subcategories",
    "categories",
    "customers",
]


def reset_database(cursor):
    print("\nRESET_DATABASE=True")
    print("Deleting existing project data...")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")

    for table in TABLES:
        cursor.execute(f"DELETE FROM `{table}`")

    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    print("Existing data deleted.\n")


# ============================================================
# REFERENCE DATA
# ============================================================

def generate_categories(cursor, n):
    names = [
        "Electronics", "Home Appliances", "Fashion", "Beauty",
        "Sports", "Books", "Grocery", "Furniture", "Toys",
        "Automotive", "Pet Supplies", "Office", "Footwear",
        "Jewelry", "Travel"
    ][:n]

    rows = [(name, f"{name} products and related merchandise.") for name in names]

    insert_many(
        cursor,
        """
        INSERT INTO categories (category_name, description)
        VALUES (%s, %s)
        """,
        rows,
    )

    cursor.execute("SELECT category_id, category_name FROM categories")
    return cursor.fetchall()


def generate_subcategories(cursor, categories, n):
    templates = {
        "Electronics": ["Laptops", "Phones", "Audio", "Cameras", "Accessories"],
        "Home Appliances": ["Kitchen", "Cleaning", "Cooling", "Small Appliances"],
        "Fashion": ["Shirts", "Trousers", "Dresses", "Jackets", "Accessories"],
        "Beauty": ["Skincare", "Haircare", "Makeup", "Fragrance"],
        "Sports": ["Fitness", "Running", "Outdoor", "Team Sports"],
        "Books": ["Fiction", "Non-Fiction", "Academic", "Children"],
        "Grocery": ["Snacks", "Beverages", "Staples", "Organic"],
        "Furniture": ["Living Room", "Bedroom", "Office", "Dining"],
        "Toys": ["Educational", "Games", "Action", "Outdoor"],
        "Automotive": ["Car Care", "Accessories", "Tools", "Safety"],
        "Pet Supplies": ["Food", "Toys", "Grooming", "Health"],
        "Office": ["Stationery", "Printers", "Storage", "Furniture"],
        "Footwear": ["Sports Shoes", "Casual Shoes", "Formal Shoes"],
        "Jewelry": ["Necklaces", "Earrings", "Rings", "Bracelets"],
        "Travel": ["Luggage", "Backpacks", "Accessories", "Travel Gear"],
    }

    rows = []
    per_category = max(1, n // len(categories))

    for category_id, category_name in categories:
        options = templates.get(
            category_name,
            ["General", "Premium", "Accessories", "Essentials"]
        )
        for name in options[:per_category]:
            rows.append((category_id, name))

    while len(rows) < n:
        category_id, category_name = random.choice(categories)
        name = f"{category_name} {random.choice(['Basic', 'Premium', 'Pro', 'Plus'])} {len(rows)+1}"
        rows.append((category_id, name))

    rows = rows[:n]

    insert_many(
        cursor,
        """
        INSERT INTO subcategories (category_id, subcategory_name)
        VALUES (%s, %s)
        """,
        rows,
    )

    cursor.execute("SELECT subcategory_id, category_id FROM subcategories")
    return cursor.fetchall()


def generate_brands(cursor, n):
    prefixes = [
        "Nova", "Apex", "Vertex", "Prime", "Urban", "Zen",
        "Orbit", "Vivid", "Core", "Elite", "Terra", "Pulse",
        "Ever", "Bright", "Max", "True", "Nexa", "Omni"
    ]
    suffixes = [
        "Tech", "Works", "Labs", "Home", "Life", "Gear",
        "Plus", "Direct", "Store", "World"
    ]

    names = set()

    while len(names) < n:
        names.add(f"{random.choice(prefixes)}{random.choice(suffixes)}{len(names)+1}")

    rows = [
        (name, random.choice(["India", "USA", "Germany", "Japan", "UK", "South Korea"]))
        for name in names
    ]

    insert_many(
        cursor,
        """
        INSERT INTO brands (brand_name, country)
        VALUES (%s, %s)
        """,
        rows,
    )

    cursor.execute("SELECT brand_id, brand_name FROM brands")
    return cursor.fetchall()


def generate_customers(cursor, n):
    rows = []

    start = datetime.now() - timedelta(days=5 * 365)

    for _ in progress("Customers", range(n)):
        first = fake.first_name()
        last = fake.last_name()
        email = f"{first.lower()}.{last.lower()}.{random.randint(1000,999999)}@example.com"

        rows.append((
            first,
            last,
            email,
            fake.phone_number()[:20],
            fake.date_of_birth(minimum_age=18, maximum_age=75),
            weighted_choice(["MALE", "FEMALE", "OTHER"], [48, 48, 4]),
            weighted_choice(["ACTIVE", "INACTIVE", "SUSPENDED"], [90, 8, 2]),
            random_datetime(start, datetime.now()),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO customers
        (first_name, last_name, email, phone, date_of_birth,
         gender, customer_status, registration_date)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("SELECT customer_id FROM customers ORDER BY customer_id")
    return [r[0] for r in cursor.fetchall()]


def generate_addresses(cursor, customer_ids, max_per_customer):
    rows = []

    for customer_id in progress("Customer addresses", customer_ids):
        count = random.choices([1, 2], weights=[60, 40], k=1)[0]
        count = min(count, max_per_customer)

        for i in range(count):
            address_type = (
                "BOTH" if count == 1
                else ("BILLING" if i == 0 else "SHIPPING")
            )
rows.append((
    customer_id,
    address_type,
    fake.street_address(),
    f"Apt {random.randint(1, 999)}" if random.random() < 0.25 else None,
    fake.city(),
    fake.state(),
    fake.postcode(),
    "India",
    i == 0,
            ))

    insert_many(
        cursor,
        """
        INSERT INTO customer_addresses
        (customer_id, address_type, address_line1, address_line2,
         city, state, postal_code, country, is_default)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT address_id, customer_id, address_type
        FROM customer_addresses
        ORDER BY address_id
    """)
    return cursor.fetchall()


def generate_products(cursor, subcategories, brands, n):
    rows = []

    for i in progress("Products", range(n)):
        subcategory_id, _ = random.choice(subcategories)
        brand_id, _ = random.choice(brands)

        unit = rand_money(199, 100000)
        cost = money(unit * random.uniform(0.45, 0.82))

        rows.append((
            subcategory_id,
            brand_id,
            f"Product {i+1} - {fake.word().title()}",
            f"SKU-{i+1:06d}",
            unit,
            cost,
            round(random.uniform(0.05, 25), 3),
            weighted_choice(
                ["ACTIVE", "DISCONTINUED", "OUT_OF_STOCK"],
                [88, 5, 7]
            ),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO products
        (subcategory_id, brand_id, product_name, sku, unit_price,
         cost_price, weight_kg, product_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT product_id, unit_price
        FROM products
        ORDER BY product_id
    """)
    return cursor.fetchall()


def generate_warehouses(cursor, n):
    names = [
        ("North Hub", "WH-NORTH"),
        ("South Hub", "WH-SOUTH"),
        ("West Hub", "WH-WEST"),
        ("East Hub", "WH-EAST"),
        ("Central Hub", "WH-CENTRAL"),
        ("Metro Hub", "WH-METRO"),
        ("Express Hub", "WH-EXP"),
        ("Backup Hub", "WH-BACK"),
    ]

    cities = [
        ("Delhi", "Delhi"),
        ("Bengaluru", "Karnataka"),
        ("Mumbai", "Maharashtra"),
        ("Kolkata", "West Bengal"),
        ("Hyderabad", "Telangana"),
        ("Chennai", "Tamil Nadu"),
        ("Pune", "Maharashtra"),
        ("Ahmedabad", "Gujarat"),
    ]

    rows = []
    for i in range(n):
        name, code = names[i]
        city, state = cities[i]
        rows.append((name, code, city, state, "India", "ACTIVE"))

    insert_many(
        cursor,
        """
        INSERT INTO warehouses
        (warehouse_name, warehouse_code, city, state, country, warehouse_status)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("SELECT warehouse_id FROM warehouses ORDER BY warehouse_id")
    return [r[0] for r in cursor.fetchall()]


# ============================================================
# ORDERS
# ============================================================

def generate_orders_and_items(cursor, customer_ids, addresses, products, n_orders):
    addresses_by_customer = {}

    for address_id, customer_id, address_type in addresses:
        addresses_by_customer.setdefault(customer_id, []).append(
            (address_id, address_type)
        )

    products_list = products

    order_rows = []
    item_rows = []

    start = datetime.now() - timedelta(days=730)
    now = datetime.now()

    for i in progress("Orders + order items", range(n_orders)):
        customer_id = random.choice(customer_ids)

        customer_addresses = addresses_by_customer.get(customer_id, [])
        shipping_address_id = (
            random.choice(customer_addresses)[0]
            if customer_addresses else None
        )

        billing_address_id = (
            random.choice(customer_addresses)[0]
            if customer_addresses else None
        )

        order_date = random_datetime(start, now)

        status = weighted_choice(
            [
                "PENDING", "CONFIRMED", "SHIPPED",
                "DELIVERED", "CANCELLED", "RETURNED"
            ],
            [2, 5, 10, 65, 8, 10]
        )

        # Deliberately variable order size to create realistic one-to-many fan-out.
        item_count = weighted_choice(
            [1, 2, 3, 4, 5, 6, 8, 10],
            [22, 24, 18, 13, 9, 6, 5, 3]
        )

        item_total = Decimal("0.00")

        for _ in range(item_count):
            product_id, base_price = random.choice(products_list)

            quantity = weighted_choice(
                [1, 2, 3, 4, 5],
                [65, 22, 8, 4, 1]
            )

            unit_price = money(base_price * random.uniform(0.92, 1.08))
            discount = money(unit_price * quantity * random.uniform(0, 0.15))
            line_total = money(unit_price * quantity - discount)

            item_total += line_total

            item_rows.append((
                i + 1,
                product_id,
                quantity,
                unit_price,
                discount,
                line_total,
            ))

        order_discount = money(item_total * random.uniform(0, 0.12))
        tax = money((item_total - order_discount) * random.uniform(0.05, 0.18))
        shipping_fee = (
            Decimal("0.00")
            if item_total >= Decimal("1000")
            else rand_money(30, 150)
        )

        total = money(item_total - order_discount + tax + shipping_fee)

        order_rows.append((
            customer_id,
            order_date,
            status,
            shipping_address_id,
            billing_address_id,
            item_total,
            order_discount,
            tax,
            shipping_fee,
            total,
            "INR",
        ))

    insert_many(
        cursor,
        """
        INSERT INTO orders
        (customer_id, order_date, order_status,
         shipping_address_id, billing_address_id,
         subtotal, discount_amount, tax_amount,
         shipping_fee, total_amount, currency)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        order_rows,
    )

    insert_many(
        cursor,
        """
        INSERT INTO order_items
        (order_id, product_id, quantity, unit_price,
         discount_amount, line_total)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        item_rows,
    )

    cursor.execute("""
        SELECT order_id, customer_id, order_date, order_status, total_amount
        FROM orders
        ORDER BY order_id
    """)
    orders = cursor.fetchall()

    cursor.execute("""
        SELECT order_item_id, order_id, product_id, quantity, line_total
        FROM order_items
        ORDER BY order_item_id
    """)
    items = cursor.fetchall()

    return orders, items


# ============================================================
# PAYMENTS
# ============================================================

def generate_payments(cursor, orders):
    rows = []

    for order_id, customer_id, order_date, status, total in progress(
        "Payments", orders
    ):
        if status == "CANCELLED":
            payment_status = weighted_choice(
                ["FAILED", "PENDING"], [70, 30]
            )
            amount = Decimal("0.00")
        else:
            payment_status = weighted_choice(
                ["SUCCESS", "PENDING", "FAILED", "REFUNDED"],
                [82, 7, 5, 6]
            )
            amount = total if payment_status != "FAILED" else Decimal("0.00")

        payment_date = order_date + timedelta(
            minutes=random.randint(1, 1440)
        )

        rows.append((
            order_id,
            payment_date,
            weighted_choice(
                ["CARD", "UPI", "NET_BANKING", "WALLET", "COD"],
                [35, 35, 12, 8, 10]
            ),
            payment_status,
            amount,
            f"TXN-{order_id}-{random.randint(100000,999999)}"
        ))

    insert_many(
        cursor,
        """
        INSERT INTO payments
        (order_id, payment_date, payment_method,
         payment_status, amount, transaction_reference)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT payment_id, order_id, payment_status, amount
        FROM payments
        ORDER BY payment_id
    """)
    return cursor.fetchall()


# ============================================================
# RETURNS / REFUNDS
# ============================================================

def generate_returns(cursor, orders, order_items, payments):
    delivered_orders = [
        o for o in orders
        if o[3] in ("DELIVERED", "RETURNED")
    ]

    if not delivered_orders:
        return [], [], []

    items_by_order = {}
    for item in order_items:
        order_item_id, order_id, product_id, qty, line_total = item
        items_by_order.setdefault(order_id, []).append(item)

    payment_by_order = {}
    for p in payments:
        payment_id, order_id, status, amount = p
        if status in ("SUCCESS", "REFUNDED"):
            payment_by_order.setdefault(order_id, []).append(p)

    target_count = max(1, int(len(delivered_orders) * 0.10))
    selected = random.sample(
        delivered_orders,
        min(target_count, len(delivered_orders))
    )

    return_rows = []
    return_item_rows = []

    for return_id, order in enumerate(
        progress("Returns", selected), start=1
    ):
        order_id, customer_id, order_date, status, total = order

        return_date = order_date + timedelta(
            days=random.randint(2, 45)
        )

        return_status = weighted_choice(
            ["REQUESTED", "APPROVED", "REJECTED", "COMPLETED"],
            [10, 15, 10, 65]
        )

        return_rows.append((
            order_id,
            customer_id,
            return_date,
            random.choice([
                "Damaged item",
                "Wrong product",
                "Changed mind",
                "Product not as expected",
                "Size issue",
                "Late delivery",
            ]),
            return_status,
        ))

        candidates = items_by_order.get(order_id, [])
        if not candidates:
            continue

        count = random.randint(1, min(2, len(candidates)))

        for item in random.sample(candidates, count):
            order_item_id, _, _, original_qty, line_total = item
            quantity = random.randint(1, original_qty)

            unit_value = (
                line_total / Decimal(original_qty)
                if original_qty
                else Decimal("0")
            )

            refund_amount = money(unit_value * quantity)

            return_item_rows.append((
                return_id,
                order_item_id,
                quantity,
                refund_amount,
            ))

    insert_many(
        cursor,
        """
        INSERT INTO returns
        (order_id, customer_id, return_date, return_reason, return_status)
        VALUES (%s,%s,%s,%s,%s)
        """,
        return_rows,
    )

    insert_many(
        cursor,
        """
        INSERT INTO return_items
        (return_id, order_item_id, quantity, refund_amount)
        VALUES (%s,%s,%s,%s)
        """,
        return_item_rows,
    )

    cursor.execute("""
        SELECT return_id, order_id, customer_id, return_status
        FROM returns
        ORDER BY return_id
    """)
    returns = cursor.fetchall()

    cursor.execute("""
        SELECT return_item_id, return_id, order_item_id,
               quantity, refund_amount
        FROM return_items
        ORDER BY return_item_id
    """)
    return_items = cursor.fetchall()

    refund_rows = []

    for return_id, order_id, customer_id, return_status in returns:
        if return_status != "COMPLETED":
            continue

        related_items = [
            r for r in return_items
            if r[1] == return_id
        ]

        if not related_items:
            continue

        refund_amount = money(
            sum((Decimal(str(r[4])) for r in related_items), Decimal("0"))
        )

        possible_payments = payment_by_order.get(order_id, [])
        payment_id = (
            random.choice(possible_payments)[0]
            if possible_payments else None
        )

        refund_rows.append((
            return_id,
            payment_id,
            datetime.now() - timedelta(days=random.randint(0, 30)),
            refund_amount,
            weighted_choice(
                ["PENDING", "PROCESSED", "FAILED"],
                [8, 88, 4]
            ),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO refunds
        (return_id, payment_id, refund_date,
         refund_amount, refund_status)
        VALUES (%s,%s,%s,%s,%s)
        """,
        refund_rows,
    )

    cursor.execute("""
        SELECT refund_id, return_id, payment_id, refund_amount
        FROM refunds
        ORDER BY refund_id
    """)
    refunds = cursor.fetchall()

    return returns, return_items, refunds


# ============================================================
# INVENTORY
# ============================================================

def generate_inventory(cursor, warehouses, products):
    rows = []

    for warehouse_id in progress("Inventory", warehouses):
        # Each warehouse carries most, but not necessarily all, products.
        chosen_products = random.sample(
            products,
            k=max(1, int(len(products) * random.uniform(0.65, 0.95)))
        )

        for product_id, _ in chosen_products:
            quantity = random.randint(0, 500)
            reserved = random.randint(0, min(50, quantity))
            reorder = random.randint(5, 80)

            rows.append((
                warehouse_id,
                product_id,
                quantity,
                reserved,
                reorder,
            ))

    insert_many(
        cursor,
        """
        INSERT INTO inventory
        (warehouse_id, product_id, quantity_on_hand,
         reserved_quantity, reorder_level)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT inventory_id, warehouse_id, product_id, quantity_on_hand
        FROM inventory
        ORDER BY inventory_id
    """)
    return cursor.fetchall()


def generate_inventory_transactions(cursor, inventory):
    rows = []

    for inventory_id, warehouse_id, product_id, quantity in progress(
        "Inventory transactions", inventory
    ):
        event_count = random.randint(2, 8)

        for _ in range(event_count):
            rows.append((
                inventory_id,
                weighted_choice(
                    [
                        "PURCHASE", "SALE", "RETURN",
                        "ADJUSTMENT", "TRANSFER_IN",
                        "TRANSFER_OUT", "DAMAGE"
                    ],
                    [25, 35, 10, 8, 8, 8, 6]
                ),
                random.randint(1, 50),
                random.choice(["ORDER", "RETURN", "MANUAL", "TRANSFER"]),
                random.randint(1, 50000),
                datetime.now() - timedelta(days=random.randint(0, 730)),
                fake.sentence(nb_words=5),
            ))

    insert_many(
        cursor,
        """
        INSERT INTO inventory_transactions
        (inventory_id, transaction_type, quantity,
         reference_type, reference_id, transaction_date, notes)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )


def generate_stock_adjustments(cursor, inventory):
    rows = []

    sample = random.sample(
        inventory,
        min(len(inventory), max(100, len(inventory) // 5))
    )

    for inventory_id, _, _, _ in progress("Stock adjustments", sample):
        rows.append((
            inventory_id,
            random.choice([
                "DAMAGE", "LOSS", "FOUND",
                "COUNT_CORRECTION", "OTHER"
            ]),
            random.randint(-20, 20),
            fake.sentence(nb_words=7),
            datetime.now() - timedelta(days=random.randint(0, 365)),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO stock_adjustments
        (inventory_id, adjustment_type, quantity_change,
         reason, adjustment_date)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )


# ============================================================
# SHIPPING
# ============================================================

def generate_shipping_addresses(cursor, customer_ids):
    rows = []

    for customer_id in progress("Shipping addresses", customer_ids):
        rows.append((
            customer_id,
            fake.name(),
            fake.street_address(),
            None,
            fake.city(),
            fake.state(),
            fake.postcode(),
            "India",
            fake.phone_number()[:20],
        ))

    insert_many(
        cursor,
        """
        INSERT INTO shipping_addresses
        (customer_id, recipient_name, address_line1, address_line2,
         city, state, postal_code, country, phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT shipping_address_id, customer_id
        FROM shipping_addresses
        ORDER BY shipping_address_id
    """)
    return cursor.fetchall()


def generate_shipments(cursor, orders, warehouses, shipping_addresses, order_items):
    addresses_by_customer = {}
    for address_id, customer_id in shipping_addresses:
        addresses_by_customer.setdefault(customer_id, []).append(address_id)

    shipment_rows = []
    shipment_item_rows = []

    items_by_order = {}
    for item in order_items:
        items_by_order.setdefault(item[1], []).append(item)

    shipment_counter = 1

    for order in progress("Shipments", orders):
        order_id, customer_id, order_date, status, total = order

        if status in ("PENDING", "CANCELLED"):
            continue

        shipment_count = 1

        # Some orders intentionally split into multiple shipments.
        if random.random() < 0.08:
            shipment_count = 2

        for _ in range(shipment_count):
            shipment_status = weighted_choice(
                [
                    "PACKED", "SHIPPED", "IN_TRANSIT",
                    "OUT_FOR_DELIVERY", "DELIVERED", "RETURNED"
                ],
                [5, 10, 15, 8, 55, 7]
            )

            shipped_at = order_date + timedelta(
                days=random.randint(1, 5)
            )

            delivered_at = (
                shipped_at + timedelta(days=random.randint(1, 8))
                if shipment_status in ("DELIVERED", "RETURNED")
                else None
            )

            shipment_id_placeholder = shipment_counter

            customer_addresses = addresses_by_customer.get(customer_id, [])
            shipping_address_id = (
                random.choice(customer_addresses)
                if customer_addresses
                else None
            )

            shipment_rows.append((
                order_id,
                random.choice(warehouses),
                shipping_address_id,
                random.choice([
                    "Delhivery", "BlueDart", "DTDC",
                    "Ecom Express", "XpressBees"
                ]),
                f"TRK{shipment_counter:09d}",
                shipment_status,
                shipped_at,
                (delivered_at.date() if delivered_at else None),
                delivered_at,
                rand_money(40, 250),
            ))

            selected_items = items_by_order.get(order_id, [])
            if selected_items:
                for item in random.sample(
                    selected_items,
                    k=random.randint(1, len(selected_items))
                ):
                    order_item_id = item[0]
                    original_qty = item[3]
                    shipped_qty = random.randint(1, original_qty)

                    shipment_item_rows.append((
                        shipment_id_placeholder,
                        order_item_id,
                        shipped_qty,
                    ))

            shipment_counter += 1

    insert_many(
        cursor,
        """
        INSERT INTO shipments
        (order_id, warehouse_id, shipping_address_id, carrier,
         tracking_number, shipment_status, shipped_at,
         estimated_delivery_date, delivered_at, shipping_cost)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        shipment_rows,
    )

    # Because shipment IDs are auto-incremented and we inserted in order,
    # fetch the real IDs and map them to the generated sequence.
    cursor.execute("""
        SELECT shipment_id
        FROM shipments
        ORDER BY shipment_id
    """)
    real_shipment_ids = [r[0] for r in cursor.fetchall()]

    # shipment_item_rows currently stores sequence numbers.
    fixed_rows = []
    for sequence_id, order_item_id, quantity in shipment_item_rows:
        if 1 <= sequence_id <= len(real_shipment_ids):
            fixed_rows.append((
                real_shipment_ids[sequence_id - 1],
                order_item_id,
                quantity,
            ))

    insert_many(
        cursor,
        """
        INSERT INTO shipment_items
        (shipment_id, order_item_id, quantity_shipped)
        VALUES (%s,%s,%s)
        """,
        fixed_rows,
    )

    cursor.execute("""
        SELECT shipment_id, shipment_status, shipped_at, delivered_at
        FROM shipments
        ORDER BY shipment_id
    """)
    return cursor.fetchall()


def generate_delivery_events(cursor, shipments):
    rows = []

    for shipment_id, status, shipped_at, delivered_at in progress(
        "Delivery events", shipments
    ):
        if not shipped_at:
            continue

        event_sequence = [
            ("LABEL_CREATED", shipped_at - timedelta(hours=4)),
            ("PICKED_UP", shipped_at),
            ("IN_TRANSIT", shipped_at + timedelta(days=1)),
        ]

        if delivered_at:
            event_sequence += [
                (
                    "OUT_FOR_DELIVERY",
                    delivered_at - timedelta(hours=8)
                ),
                ("DELIVERED", delivered_at),
            ]

        for event_type, timestamp in event_sequence:
            rows.append((
                shipment_id,
                event_type,
                timestamp,
                fake.city(),
                fake.sentence(nb_words=5),
            ))

    insert_many(
        cursor,
        """
        INSERT INTO delivery_events
        (shipment_id, event_type, event_timestamp, location, notes)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )


# ============================================================
# MARKETING
# ============================================================

def generate_campaigns(cursor, n):
    rows = []

    for i in range(n):
        start = date.today() - timedelta(days=random.randint(0, 500))
        end = start + timedelta(days=random.randint(7, 90))

        rows.append((
            f"Campaign {i+1} - {fake.word().title()}",
            random.choice([
                "EMAIL", "SOCIAL", "SEARCH",
                "DISPLAY", "AFFILIATE", "PROMOTION"
            ]),
            start,
            end,
            rand_money(5000, 500000),
            weighted_choice(
                ["PLANNED", "ACTIVE", "PAUSED", "COMPLETED", "CANCELLED"],
                [5, 20, 5, 60, 10]
            ),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO campaigns
        (campaign_name, campaign_type, start_date, end_date,
         budget, campaign_status)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("SELECT campaign_id FROM campaigns ORDER BY campaign_id")
    return [r[0] for r in cursor.fetchall()]


def generate_campaign_channels(cursor, campaign_ids):
    rows = []

    channels = ["EMAIL", "SOCIAL", "SEARCH", "DISPLAY", "AFFILIATE"]

    for campaign_id in campaign_ids:
        chosen = random.sample(channels, random.randint(1, 3))

        for channel in chosen:
            rows.append((
                campaign_id,
                channel,
                rand_money(500, 100000),
            ))

    insert_many(
        cursor,
        """
        INSERT INTO campaign_channels
        (campaign_id, channel_type, channel_budget)
        VALUES (%s,%s,%s)
        """,
        rows,
    )


def generate_customer_campaigns(cursor, customer_ids, campaign_ids):
    rows = []

    target = min(
        len(customer_ids) * 3,
        len(customer_ids) * max(1, len(campaign_ids) // 3)
    )

    used = set()

    while len(rows) < target:
        customer_id = random.choice(customer_ids)
        campaign_id = random.choice(campaign_ids)

        key = (customer_id, campaign_id)

        if key in used:
            continue

        used.add(key)

        rows.append((
            customer_id,
            campaign_id,
            datetime.now() - timedelta(days=random.randint(0, 500)),
            weighted_choice(
                [
                    "TARGETED", "OPENED", "CLICKED",
                    "CONVERTED", "UNSUBSCRIBED"
                ],
                [35, 25, 20, 15, 5]
            ),
            rand_money(0, 25000),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO customer_campaigns
        (customer_id, campaign_id, enrollment_date,
         response_status, conversion_value)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )


def generate_ad_clicks(cursor, customer_ids, campaign_ids):
    n = 20_000 if RUN_MODE == "test" else 100_000
    rows = []

    for _ in progress("Ad clicks", range(n)):
        rows.append((
            random.choice(customer_ids) if random.random() < 0.85 else None,
            random.choice(campaign_ids),
            random.choice([
                "EMAIL", "SOCIAL", "SEARCH",
                "DISPLAY", "AFFILIATE"
            ]),
            datetime.now() - timedelta(days=random.randint(0, 500)),
            random.choice(["DESKTOP", "MOBILE", "TABLET"]),
            f"/landing/{random.randint(1, 30)}",
            random.random() < 0.08,
        ))

    insert_many(
        cursor,
        """
        INSERT INTO ad_clicks
        (customer_id, campaign_id, channel_type,
         click_timestamp, device_type, landing_page, conversion_flag)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )


# ============================================================
# CUSTOMER SEGMENTS
# ============================================================

def generate_segments(cursor, n):
    names = [
        "New Customers",
        "High Value",
        "Frequent Buyers",
        "At Risk",
        "Loyal Customers",
        "Price Sensitive",
        "Occasional Buyers",
        "Dormant",
    ][:n]

    rows = []

    for name in names:
        rows.append((
            name,
            f"Automatically generated segment: {name}",
            None,
            None,
            "ACTIVE",
        ))

    insert_many(
        cursor,
        """
        INSERT INTO customer_segments
        (segment_name, description,
         min_lifetime_value, max_lifetime_value, segment_status)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )

    cursor.execute("""
        SELECT segment_id, segment_name
        FROM customer_segments
        ORDER BY segment_id
    """)
    return cursor.fetchall()


def generate_segment_memberships(cursor, customer_ids, segments):
    rows = []

    for customer_id in progress(
        "Customer segment memberships", customer_ids
    ):
        segment_id, _ = random.choice(segments)

        effective_from = datetime.now() - timedelta(
            days=random.randint(0, 500)
        )

        effective_to = (
            effective_from + timedelta(days=random.randint(30, 365))
            if random.random() < 0.25
            else None
        )

        rows.append((
            customer_id,
            segment_id,
            effective_from,
            effective_to,
            "ACTIVE" if effective_to is None else "INACTIVE",
        ))

    insert_many(
        cursor,
        """
        INSERT INTO customer_segment_memberships
        (customer_id, segment_id, effective_from,
         effective_to, membership_status)
        VALUES (%s,%s,%s,%s,%s)
        """,
        rows,
    )


# ============================================================
# FEEDBACK
# ============================================================

def generate_feedback(cursor, customer_ids, orders):
    n = SIZES[RUN_MODE]["feedback"]

    order_ids = [o[0] for o in orders]
    rows = []

    for _ in progress("Customer feedback", range(n)):
        rows.append((
            random.choice(customer_ids),
            random.choice(order_ids) if random.random() < 0.75 else None,
            random.randint(1, 5),
            random.choice([
                "Good experience.",
                "Delivery was quick.",
                "Product quality was excellent.",
                "Item was different from expected.",
                "Customer support was helpful.",
                "Delivery took too long.",
                "Packaging could be improved.",
                "Satisfied with the purchase.",
            ]),
            datetime.now() - timedelta(days=random.randint(0, 700)),
            weighted_choice(
                ["VISIBLE", "HIDDEN", "FLAGGED"],
                [92, 5, 3]
            ),
        ))

    insert_many(
        cursor,
        """
        INSERT INTO customer_feedback
        (customer_id, order_id, rating, feedback_text,
         feedback_date, feedback_status)
        VALUES (%s,%s,%s,%s,%s,%s)
        """,
        rows,
    )


# ============================================================
# SUPPORT
# ============================================================

def generate_support(cursor, customer_ids, orders):
    n = SIZES[RUN_MODE]["support_tickets"]

    order_ids = [o[0] for o in orders]

    ticket_rows = []

    for _ in progress("Support tickets", range(n)):
        created = datetime.now() - timedelta(
            days=random.randint(0, 700)
        )

        status = weighted_choice(
            ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"],
            [15, 15, 25, 45]
        )

        resolved_at = (
            created + timedelta(hours=random.randint(2, 240))
            if status in ("RESOLVED", "CLOSED")
            else None
        )

        ticket_rows.append((
            random.choice(customer_ids),
            random.choice(order_ids) if random.random() < 0.75 else None,
            random.choice([
                "ORDER_ISSUE",
                "PAYMENT_ISSUE",
                "DELIVERY_ISSUE",
                "REFUND_ISSUE",
                "PRODUCT_ISSUE",
                "GENERAL",
            ]),
            weighted_choice(
                ["LOW", "MEDIUM", "HIGH", "URGENT"],
                [35, 45, 15, 5]
            ),
            status,
            random.choice([
                "Order has not arrived",
                "Payment issue",
                "Refund request",
                "Product issue",
                "Delivery address update",
                "Wrong item received",
                "General question",
            ]),
            fake.sentence(nb_words=12),
            created,
            resolved_at,
        ))

    insert_many(
        cursor,
        """
        INSERT INTO support_tickets
        (customer_id, order_id, ticket_type, priority,
         ticket_status, subject, description,
         created_at, resolved_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,
        ticket_rows,
    )

    cursor.execute("""
        SELECT ticket_id, created_at, ticket_status
        FROM support_tickets
        ORDER BY ticket_id
    """)
    tickets = cursor.fetchall()

    event_rows = []

    for ticket_id, created_at, status in progress(
        "Ticket events", tickets
    ):
        event_rows.append((
            ticket_id,
            "CREATED",
            created_at,
            "System",
            "Ticket created.",
        ))

        if status in ("IN_PROGRESS", "RESOLVED", "CLOSED"):
            assigned_at = created_at + timedelta(
                hours=random.randint(1, 12)
            )

            event_rows.append((
                ticket_id,
                "ASSIGNED",
                assigned_at,
                fake.name(),
                "Ticket assigned to support agent.",
            ))

        if status in ("RESOLVED", "CLOSED"):
            resolved_at = created_at + timedelta(
                hours=random.randint(12, 240)
            )

            event_rows.append((
                ticket_id,
                "RESOLVED",
                resolved_at,
                fake.name(),
                "Issue resolved.",
            ))

        if status == "CLOSED":
            closed_at = created_at + timedelta(
                hours=random.randint(24, 300)
            )

            event_rows.append((
                ticket_id,
                "CLOSED",
                closed_at,
                fake.name(),
                "Ticket closed.",
            ))

    insert_many(
        cursor,
        """
        INSERT INTO ticket_events
        (ticket_id, event_type, event_timestamp,
         agent_name, notes)
        VALUES (%s,%s,%s,%s,%s)
        """,
        event_rows,
    )


# ============================================================
# VALIDATION
# ============================================================

VALIDATION_TABLES = [
    "customers",
    "customer_addresses",
    "categories",
    "subcategories",
    "brands",
    "products",
    "orders",
    "order_items",
    "payments",
    "returns",
    "return_items",
    "refunds",
    "warehouses",
    "inventory",
    "inventory_transactions",
    "stock_adjustments",
    "shipping_addresses",
    "shipments",
    "shipment_items",
    "delivery_events",
    "campaigns",
    "campaign_channels",
    "customer_campaigns",
    "ad_clicks",
    "customer_feedback",
    "customer_segments",
    "customer_segment_memberships",
    "support_tickets",
    "ticket_events",
]


def validate_counts(cursor):
    print("\n" + "=" * 60)
    print("ROW COUNT VALIDATION")
    print("=" * 60)

    for table in VALIDATION_TABLES:
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        count = cursor.fetchone()[0]
        print(f"{table:35s} {count:>10,}")

    print("=" * 60)


def validate_relationships(cursor):
    print("\nRELATIONSHIP VALIDATION")

    checks = [
        (
            "Orders with invalid customers",
            """
            SELECT COUNT(*)
            FROM orders o
            LEFT JOIN customers c ON c.customer_id = o.customer_id
            WHERE c.customer_id IS NULL
            """
        ),
        (
            "Order items with invalid orders",
            """
            SELECT COUNT(*)
            FROM order_items oi
            LEFT JOIN orders o ON o.order_id = oi.order_id
            WHERE o.order_id IS NULL
            """
        ),
        (
            "Order items with invalid products",
            """
            SELECT COUNT(*)
            FROM order_items oi
            LEFT JOIN products p ON p.product_id = oi.product_id
            WHERE p.product_id IS NULL
            """
        ),
        (
            "Payments with invalid orders",
            """
            SELECT COUNT(*)
            FROM payments p
            LEFT JOIN orders o ON o.order_id = p.order_id
            WHERE o.order_id IS NULL
            """
        ),
        (
            "Returns with invalid customers",
            """
            SELECT COUNT(*)
            FROM returns r
            LEFT JOIN customers c ON c.customer_id = r.customer_id
            WHERE c.customer_id IS NULL
            """
        ),
        (
            "Return items with invalid order items",
            """
            SELECT COUNT(*)
            FROM return_items ri
            LEFT JOIN order_items oi
              ON oi.order_item_id = ri.order_item_id
            WHERE oi.order_item_id IS NULL
            """
        ),
        (
            "Shipment items with invalid shipments",
            """
            SELECT COUNT(*)
            FROM shipment_items si
            LEFT JOIN shipments s ON s.shipment_id = si.shipment_id
            WHERE s.shipment_id IS NULL
            """
        ),
        (
            "Ticket events with invalid tickets",
            """
            SELECT COUNT(*)
            FROM ticket_events te
            LEFT JOIN support_tickets st
              ON st.ticket_id = te.ticket_id
            WHERE st.ticket_id IS NULL
            """
        ),
    ]

    failed = 0

    for name, sql in checks:
        cursor.execute(sql)
        value = cursor.fetchone()[0]
        status = "PASS" if value == 0 else "FAIL"

        print(f"[{status}] {name}: {value}")

        if value != 0:
            failed += 1

    return failed == 0


# ============================================================
# MAIN
# ============================================================

def main():
    if RUN_MODE not in SIZES:
        raise ValueError("RUN_MODE must be 'test' or 'full'.")

    if MYSQL_PASSWORD == "YOUR_MYSQL_PASSWORD":
        raise ValueError(
            "Change MYSQL_PASSWORD in generate_data.py before running."
        )

    print("\n" + "=" * 60)
    print("METRICGUARD DATA GENERATOR")
    print("=" * 60)
    print(f"Database : {MYSQL_DATABASE}")
    print(f"Mode     : {RUN_MODE}")
    print(f"Seed     : {SEED}")
    print("=" * 60)

    conn = None
    cursor = None

    try:
        conn = connect()
        cursor = conn.cursor()

        print("\nConnected to MySQL successfully.")

        if RESET_DATABASE:
            reset_database(cursor)
            conn.commit()

        print("\nGenerating reference data...")

        categories = generate_categories(
            cursor, SIZES[RUN_MODE]["categories"]
        )

        subcategories = generate_subcategories(
            cursor,
            categories,
            SIZES[RUN_MODE]["subcategories"]
        )

        brands = generate_brands(
            cursor, SIZES[RUN_MODE]["brands"]
        )

        customers = generate_customers(
            cursor, SIZES[RUN_MODE]["customers"]
        )

        addresses = generate_addresses(
            cursor,
            customers,
            SIZES[RUN_MODE]["addresses_per_customer_max"]
        )

        products = generate_products(
            cursor,
            subcategories,
            brands,
            SIZES[RUN_MODE]["products"]
        )

        segments = generate_segments(
            cursor,
            SIZES[RUN_MODE]["segments"]
        )

        warehouses = generate_warehouses(
            cursor,
            SIZES[RUN_MODE]["warehouses"]
        )

        conn.commit()

        print("\nReference data committed.")

        print("\nGenerating transactional data...")

        orders, order_items = generate_orders_and_items(
            cursor,
            customers,
            addresses,
            products,
            SIZES[RUN_MODE]["orders"]
        )

        payments = generate_payments(cursor, orders)

        generate_returns(
            cursor,
            orders,
            order_items,
            payments
        )

        inventory = generate_inventory(
            cursor,
            warehouses,
            products
        )

        generate_inventory_transactions(
            cursor,
            inventory
        )

        generate_stock_adjustments(
            cursor,
            inventory
        )

        shipping_addresses = generate_shipping_addresses(
            cursor,
            customers
        )

        shipments = generate_shipments(
            cursor,
            orders,
            warehouses,
            shipping_addresses,
            order_items
        )

        generate_delivery_events(
            cursor,
            shipments
        )

        conn.commit()

        print("\nTransactional data committed.")

        print("\nGenerating customer/marketing/support data...")

        campaigns = generate_campaigns(
            cursor,
            SIZES[RUN_MODE]["campaigns"]
        )

        generate_campaign_channels(
            cursor,
            campaigns
        )

        generate_customer_campaigns(
            cursor,
            customers,
            campaigns
        )

        generate_ad_clicks(
            cursor,
            customers,
            campaigns
        )

        generate_segment_memberships(
            cursor,
            customers,
            segments
        )

        generate_feedback(
            cursor,
            customers,
            orders
        )

        generate_support(
            cursor,
            customers,
            orders
        )

        conn.commit()

        print("\nFinal data committed.")

        validate_counts(cursor)

        if validate_relationships(cursor):
            print("\nALL RELATIONSHIP CHECKS PASSED.")
        else:
            print("\nWARNING: Some relationship checks failed.")

        print("\nDATA GENERATION COMPLETED SUCCESSFULLY.")

    except Exception as exc:
        if conn:
            conn.rollback()

        print("\nERROR:")
        print(type(exc).__name__, exc)
        print("\nTransaction rolled back.")
        sys.exit(1)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    main()
