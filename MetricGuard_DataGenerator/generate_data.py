
import random
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import mysql.connector
from faker import Faker
from tqdm import tqdm

# ============================================================
# METRICGUARD DATA GENERATOR
# ============================================================
# This script INSERTS DATA ONLY. It does not create/alter tables.
# Run TEST mode first. After validation, change MODE = "full".
# ============================================================

MYSQL_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "hemasri2007selvakumar",
    "database": "metricguard_analytics",
}

MODE = "test"          # "test" or "full"
SEED = 42
BATCH_SIZE = 1000

COUNTS = {
    "test": {
        "customers": 100,
        "categories": 15,
        "brands": 20,
        "products": 100,
        "warehouses": 3,
        "orders": 500,
        "campaigns": 10,
        "ad_clicks": 1000,
        "feedback": 100,
        "segments": 5,
        "tickets": 150,
    },
    "full": {
        "customers": 10000,
        "categories": 15,
        "brands": 100,
        "products": 1000,
        "warehouses": 8,
        "orders": 50000,
        "campaigns": 30,
        "ad_clicks": 100000,
        "feedback": 10000,
        "segments": 8,
        "tickets": 15000,
    },
}

N = COUNTS[MODE]
random.seed(SEED)
fake = Faker("en_IN")
Faker.seed(SEED)

STATUSES = ["PENDING", "CONFIRMED", "SHIPPED", "DELIVERED", "CANCELLED", "RETURNED"]
PAYMENT_METHODS = ["CARD", "UPI", "NET_BANKING", "WALLET", "COD"]
PAYMENT_STATUSES = ["PENDING", "SUCCESS", "FAILED", "REFUNDED"]
CARRIERS = ["Delhivery", "Blue Dart", "DTDC", "Ecom Express", "XpressBees"]

def money(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def dt(days_ago=0, max_extra_days=0):
    base = datetime.now() - timedelta(days=days_ago)
    if max_extra_days:
        base -= timedelta(days=random.randint(0, max_extra_days))
    return base.replace(microsecond=0)

def bulk_insert(cur, sql, rows, label):
    if not rows:
        return
    for start in range(0, len(rows), BATCH_SIZE):
        cur.executemany(sql, rows[start:start + BATCH_SIZE])
    print(f"  {label}: {len(rows):,} rows")

def scalar(cur, sql, params=()):
    cur.execute(sql, params)
    return cur.fetchone()[0]

def existing_ids(cur, table, column):
    cur.execute(f"SELECT {column} FROM {table}")
    return [r[0] for r in cur.fetchall()]

def ensure_empty(cur):
    # We intentionally allow the 12 pre-existing subcategories.
    # Other data tables should be empty before the first run.
    checks = [
        "customers", "customer_addresses", "categories", "brands", "products",
        "orders", "order_items", "payments", "returns", "return_items",
        "refunds", "warehouses", "inventory", "inventory_transactions",
        "stock_adjustments", "shipping_addresses", "shipments", "shipment_items",
        "delivery_events", "campaigns", "campaign_channels", "customer_campaigns",
        "ad_clicks", "customer_feedback", "customer_segments",
        "customer_segment_memberships", "support_tickets", "ticket_events"
    ]
    occupied = [(t, scalar(cur, f"SELECT COUNT(*) FROM {t}")) for t in checks]
    occupied = [(t, c) for t, c in occupied if c]
    if occupied:
        raise RuntimeError(
            "Database is not empty. This generator expects a fresh data phase. "
            f"Existing rows: {occupied}"
        )

def generate_categories(cur, n):
    if scalar(cur, "SELECT COUNT(*) FROM categories") == 0:
        names = [
            "Electronics", "Home Appliances", "Mobiles", "Laptops", "Furniture",
            "Fashion", "Footwear", "Beauty", "Sports", "Books", "Groceries",
            "Kitchen", "Toys", "Automotive", "Accessories"
        ][:n]
        rows = [(name, f"{name} products and related items") for name in names]
        bulk_insert(cur,
            "INSERT INTO categories (category_name, description) VALUES (%s,%s)",
            rows, "Categories")
    return existing_ids(cur, "categories", "category_id")

def generate_subcategories(cur, category_ids):
    # Preserve the 12 rows already created in the user's database.
    if scalar(cur, "SELECT COUNT(*) FROM subcategories") == 0:
        names = [
            "Smartphones", "Televisions", "Headphones", "Cameras",
            "Refrigerators", "Washing Machines", "Laptops", "Tablets",
            "Shirts", "Shoes", "Skincare", "Kitchenware",
            "Gaming", "Fitness", "Books"
        ]
        rows = []
        for i, name in enumerate(names):
            rows.append((category_ids[i % len(category_ids)], name))
        bulk_insert(cur,
            "INSERT INTO subcategories (category_id, subcategory_name) VALUES (%s,%s)",
            rows, "Subcategories")
    return existing_ids(cur, "subcategories", "subcategory_id")

def generate_brands(cur, n):
    names = [
        "Nova", "Orion", "Vertex", "Aster", "Zenith", "Pulse", "Nimbus",
        "Apex", "Vivo", "Samsung", "Apple", "Dell", "HP", "Lenovo", "Sony",
        "LG", "Philips", "Adidas", "Nike", "Puma", "Boat", "OnePlus",
        "JBL", "Canon", "Nikon", "Whirlpool", "Bosch", "IKEA", "Parker", "Reebok"
    ]
    while len(names) < n:
        names.append(f"Brand-{len(names)+1}")
    if scalar(cur, "SELECT COUNT(*) FROM brands") == 0:
        rows = [(name, random.choice(["India", "USA", "Germany", "Japan", "South Korea", "Sweden"]))
                for name in names[:n]]
        bulk_insert(cur,
            "INSERT INTO brands (brand_name, country) VALUES (%s,%s)",
            rows, "Brands")
    return existing_ids(cur, "brands", "brand_id")

def generate_customers(cur, n):
    rows = []
    for _ in tqdm(range(n), desc="Customers", unit="row"):
        first = fake.first_name()
        last = fake.last_name()
        email = f"{first.lower()}.{last.lower()}.{random.randint(1000,999999)}@example.com"
        rows.append((
            first, last, email, fake.phone_number()[:20],
            fake.date_of_birth(minimum_age=18, maximum_age=70),
            random.choice(["MALE", "FEMALE", "OTHER"]),
            random.choices(["ACTIVE", "INACTIVE", "SUSPENDED"], [92,6,2])[0],
            fake.date_time_between(start_date="-4y", end_date="-30d"),
        ))
    bulk_insert(cur, """
        INSERT INTO customers
        (first_name,last_name,email,phone,date_of_birth,gender,customer_status,registration_date)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows, "Customers")
    return existing_ids(cur, "customers", "customer_id")

def generate_customer_addresses(cur, customer_ids):
    rows = []
    for cid in tqdm(customer_ids, desc="Customer addresses", unit="customer"):
        count = random.choices([1,2], [55,45])[0]
        for j in range(count):
            rows.append((
                cid,
                "BILLING" if count == 1 else ("BILLING" if j == 0 else "SHIPPING"),
                fake.street_address(),
                f"Apt {random.randint(1,999)}" if random.random() < .25 else None,
                fake.city(),
                fake.state(),
                fake.postcode(),
                "India",
                j == 0
            ))
    bulk_insert(cur, """
        INSERT INTO customer_addresses
        (customer_id,address_type,address_line1,address_line2,city,state,postal_code,country,is_default)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows, "Customer addresses")
    return existing_ids(cur, "customer_addresses", "address_id")

def generate_products(cur, n, subcategory_ids, brand_ids):
    rows = []
    for i in range(n):
        price = money(random.uniform(199, 150000))
        cost = money(float(price) * random.uniform(.45,.85))
        rows.append((
            random.choice(subcategory_ids),
            random.choice(brand_ids),
            f"{fake.word().title()} {random.choice(['Pro','Plus','Max','Series','Prime'])} {i+1}",
            f"SKU-{i+1:06d}",
            price, cost, round(random.uniform(.1,25),3),
            random.choices(["ACTIVE","DISCONTINUED","OUT_OF_STOCK"], [90,5,5])[0]
        ))
    bulk_insert(cur, """
        INSERT INTO products
        (subcategory_id,brand_id,product_name,sku,unit_price,cost_price,weight_kg,product_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, rows, "Products")
    return existing_ids(cur, "products", "product_id")

def generate_warehouses(cur, n):
    rows = []
    cities = [("Bengaluru","Karnataka"),("Mumbai","Maharashtra"),
              ("Delhi","Delhi"),("Chennai","Tamil Nadu"),
              ("Hyderabad","Telangana"),("Pune","Maharashtra"),
              ("Kochi","Kerala"),("Kolkata","West Bengal")]
    for i in range(n):
        city, state = cities[i % len(cities)]
        rows.append((f"Warehouse {i+1}", f"WH-{i+1:03d}", city, state, "India"))
    bulk_insert(cur, """
        INSERT INTO warehouses
        (warehouse_name,warehouse_code,city,state,country)
        VALUES (%s,%s,%s,%s,%s)
    """, rows, "Warehouses")
    return existing_ids(cur, "warehouses", "warehouse_id")

def generate_orders(cur, n, customer_ids, address_by_customer, product_ids):
    order_ids = []
    item_rows = []
    order_totals = []

    # Cache product prices once instead of querying MySQL for every order item.
    cur.execute("SELECT product_id, unit_price FROM products")
    product_price = {pid: price for pid, price in cur.fetchall()}
    for _ in tqdm(range(n), desc="Orders + items", unit="order"):
        cid = random.choice(customer_ids)
        addr = address_by_customer[cid]
        status = random.choices(STATUSES, [4,8,10,65,7,6])[0]
        order_date = fake.date_time_between(start_date="-2y", end_date="now")
        item_count = random.choices([1,2,3,4,5,8,12], [25,30,20,12,7,4,2])[0]

        cur.execute("""
            INSERT INTO orders
            (customer_id,order_date,order_status,shipping_address_id,billing_address_id,
             subtotal,discount_amount,tax_amount,shipping_fee,total_amount,currency)
            VALUES (%s,%s,%s,%s,%s,0,0,0,0,0,'INR')
        """, (cid, order_date, status, addr[0], addr[0]))
        oid = cur.lastrowid
        order_ids.append(oid)

        subtotal = Decimal("0")
        for _ in range(item_count):
            pid = random.choice(product_ids)
            unit_price = product_price[pid]
            qty = random.choices([1,2,3,4,5], [55,25,12,6,2])[0]
            discount = money(float(unit_price) * random.uniform(0,.15))
            line_total = money(Decimal(unit_price) * qty - discount)
            subtotal += line_total
            item_rows.append((oid,pid,qty,unit_price,discount,line_total))

        order_discount = money(float(subtotal) * random.uniform(0,.10))
        tax = money(float(subtotal - order_discount) * random.uniform(.03,.18))
        shipping = money(random.choice([0,49,79,99,149]))
        total = money(subtotal - order_discount + tax + shipping)
        order_totals.append((subtotal,order_discount,tax,shipping,total,oid))

    bulk_insert(cur, """
        INSERT INTO order_items
        (order_id,product_id,quantity,unit_price,discount_amount,line_total)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, item_rows, "Order items")

    for start in range(0, len(order_totals), BATCH_SIZE):
        cur.executemany("""
            UPDATE orders
            SET subtotal=%s,discount_amount=%s,tax_amount=%s,
                shipping_fee=%s,total_amount=%s
            WHERE order_id=%s
        """, order_totals[start:start+BATCH_SIZE])
    return order_ids, item_rows

def generate_payments(cur, order_ids):
    rows = []
    for oid in order_ids:
        cur.execute("SELECT total_amount,order_status,order_date FROM orders WHERE order_id=%s", (oid,))
        total,status,odate = cur.fetchone()
        if status == "CANCELLED" and random.random() < .5:
            pstatus = "FAILED"
            amount = Decimal("0")
        else:
            pstatus = random.choices(["SUCCESS","PENDING","FAILED"], [88,8,4])[0]
            amount = total if pstatus == "SUCCESS" else money(float(total)*random.uniform(.1,1))
        rows.append((oid,odate if pstatus=="SUCCESS" else None,
                     random.choice(PAYMENT_METHODS),pstatus,amount,
                     f"TXN-{oid}-{random.randint(10000,99999)}"))
    bulk_insert(cur, """
        INSERT INTO payments
        (order_id,payment_date,payment_method,payment_status,amount,transaction_reference)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, rows, "Payments")
    return existing_ids(cur, "payments", "payment_id")

def generate_returns(cur, order_ids):
    eligible = []
    for oid in order_ids:
        cur.execute("SELECT customer_id,order_status,order_date FROM orders WHERE order_id=%s", (oid,))
        cid,status,odate = cur.fetchone()
        if status in ("DELIVERED","RETURNED") and random.random() < .12:
            eligible.append((oid,cid,odate))
    return_rows = []
    for oid,cid,odate in eligible:
        rdate = odate + timedelta(days=random.randint(3,45))
        return_rows.append((oid,cid,rdate,
                            random.choice(["Damaged","Wrong item","Not as expected","Size issue","Changed mind"]),
                            random.choice(["REQUESTED","APPROVED","COMPLETED","REJECTED"])))
    bulk_insert(cur, """
        INSERT INTO returns
        (order_id,customer_id,return_date,return_reason,return_status)
        VALUES (%s,%s,%s,%s,%s)
    """, return_rows, "Returns")
    return existing_ids(cur, "returns", "return_id")

def generate_return_items(cur):
    rows = []
    cur.execute("""
        SELECT r.return_id, oi.order_item_id, oi.quantity, oi.line_total
        FROM returns r
        JOIN order_items oi ON oi.order_id=r.order_id
    """)
    candidates = cur.fetchall()
    for rid,oiid,qty,total in candidates:
        if random.random() < .65:
            rq = random.randint(1, qty)
            refund = money(float(total) * rq / qty)
            rows.append((rid,oiid,rq,refund))
    bulk_insert(cur, """
        INSERT INTO return_items
        (return_id,order_item_id,quantity,refund_amount)
        VALUES (%s,%s,%s,%s)
    """, rows, "Return items")

def generate_refunds(cur):
    rows = []
    cur.execute("""
        SELECT ri.return_id, ri.refund_amount, p.payment_id
        FROM return_items ri
        JOIN returns r ON r.return_id=ri.return_id
        LEFT JOIN payments p ON p.order_id=r.order_id AND p.payment_status IN ('SUCCESS','REFUNDED')
    """)
    for rid,amount,pid in cur.fetchall():
        if random.random() < .9:
            rows.append((rid,pid,datetime.now()-timedelta(days=random.randint(0,30)),
                         amount,random.choice(["PROCESSED","PENDING","FAILED"])))
    bulk_insert(cur, """
        INSERT INTO refunds
        (return_id,payment_id,refund_date,refund_amount,refund_status)
        VALUES (%s,%s,%s,%s,%s)
    """, rows, "Refunds")

def generate_inventory(cur, warehouse_ids, product_ids):
    rows = []
    for wid in warehouse_ids:
        for pid in random.sample(product_ids, min(len(product_ids), max(10,len(product_ids)//2))):
            qty = random.randint(0,500)
            rows.append((wid,pid,qty,random.randint(0,min(50,qty)),random.randint(5,50)))
    bulk_insert(cur, """
        INSERT INTO inventory
        (warehouse_id,product_id,quantity_on_hand,reserved_quantity,reorder_level)
        VALUES (%s,%s,%s,%s,%s)
    """, rows, "Inventory")
    inv_ids = existing_ids(cur, "inventory", "inventory_id")
    trans = []
    for iid in inv_ids:
        for _ in range(random.randint(1,4)):
            trans.append((iid,random.choice(["PURCHASE","SALE","RETURN","ADJUSTMENT","DAMAGE"]),
                          random.randint(1,100),random.choice(["ORDER","PURCHASE","MANUAL",None]),
                          random.choice([None,random.randint(1,50000)]),
                          dt(random.randint(0,365))))
    bulk_insert(cur, """
        INSERT INTO inventory_transactions
        (inventory_id,transaction_type,quantity,reference_type,reference_id,transaction_date)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, trans, "Inventory transactions")

    adj = []
    for iid in random.sample(inv_ids, min(len(inv_ids), max(5,len(inv_ids)//10))):
        adj.append((iid,random.choice(["DAMAGE","LOSS","FOUND","COUNT_CORRECTION","OTHER"]),
                    random.randint(-20,20),fake.sentence(nb_words=5),dt(random.randint(0,365))))
    bulk_insert(cur, """
        INSERT INTO stock_adjustments
        (inventory_id,adjustment_type,quantity_change,reason,adjustment_date)
        VALUES (%s,%s,%s,%s,%s)
    """, adj, "Stock adjustments")

def generate_shipping(cur, customer_ids, address_by_customer, order_ids, warehouse_ids):
    shipping_rows = []
    for cid in customer_ids:
        shipping_rows.append((cid,fake.name(),fake.street_address(),
                              f"Apt {random.randint(1,999)}" if random.random()<.2 else None,
                              fake.city(),fake.state(),fake.postcode(),"India",
                              fake.phone_number()[:20]))
    bulk_insert(cur, """
        INSERT INTO shipping_addresses
        (customer_id,recipient_name,address_line1,address_line2,city,state,postal_code,country,phone)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, shipping_rows, "Shipping addresses")

    ship_addr = {}
    cur.execute("SELECT shipping_address_id,customer_id FROM shipping_addresses")
    for sid,cid in cur.fetchall():
        ship_addr.setdefault(cid,[]).append(sid)

    shipments = []
    for oid in order_ids:
        cur.execute("SELECT customer_id,order_date,order_status FROM orders WHERE order_id=%s", (oid,))
        cid,odate,status = cur.fetchone()
        if status == "CANCELLED" and random.random() < .8:
            continue
        count = 2 if random.random() < .08 else 1
        for _ in range(count):
            sstatus = random.choice(["SHIPPED","IN_TRANSIT","OUT_FOR_DELIVERY","DELIVERED"])
            shipped = odate + timedelta(days=random.randint(1,5))
            delivered = shipped + timedelta(days=random.randint(1,7)) if sstatus=="DELIVERED" else None
            shipments.append((oid,random.choice(warehouse_ids),random.choice(ship_addr[cid]),
                              random.choice(CARRIERS),f"TRK-{oid}-{random.randint(1000,9999)}",
                              sstatus,shipped.date() if sstatus!="PENDING" else None,
                              (shipped+timedelta(days=random.randint(2,8))).date(),
                              delivered, money(random.choice([49,79,99,149,199]))))
    bulk_insert(cur, """
        INSERT INTO shipments
        (order_id,warehouse_id,shipping_address_id,carrier,tracking_number,shipment_status,
         shipped_at,estimated_delivery_date,delivered_at,shipping_cost)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """, shipments, "Shipments")

    shipment_ids = existing_ids(cur, "shipments", "shipment_id")
    ship_items = []
    for sid in shipment_ids:
        cur.execute("SELECT order_id FROM shipments WHERE shipment_id=%s", (sid,))
        oid = cur.fetchone()[0]
        cur.execute("SELECT order_item_id,quantity FROM order_items WHERE order_id=%s", (oid,))
        items = cur.fetchall()
        if items:
            chosen = random.sample(items, min(len(items), random.randint(1,min(3,len(items)))))
            for oiid,qty in chosen:
                ship_items.append((sid,oiid,random.randint(1,qty)))
    bulk_insert(cur, """
        INSERT INTO shipment_items
        (shipment_id,order_item_id,quantity_shipped)
        VALUES (%s,%s,%s)
    """, ship_items, "Shipment items")

    events = []
    for sid in shipment_ids:
        cur.execute("SELECT shipment_status,shipped_at,delivered_at FROM shipments WHERE shipment_id=%s", (sid,))
        status,shipped,delivered = cur.fetchone()
        base = shipped or datetime.now()
        seq = [("LABEL_CREATED", base-timedelta(hours=4)),
               ("PICKED_UP",base),
               ("IN_TRANSIT",base+timedelta(hours=12))]
        if status in ("OUT_FOR_DELIVERY","DELIVERED"):
            seq.append(("OUT_FOR_DELIVERY",base+timedelta(days=1)))
        if status=="DELIVERED":
            seq.append(("DELIVERED",delivered or base+timedelta(days=2)))
        for et,ts in seq:
            events.append((sid,et,ts,fake.city(),None))
    bulk_insert(cur, """
        INSERT INTO delivery_events
        (shipment_id,event_type,event_timestamp,location,notes)
        VALUES (%s,%s,%s,%s,%s)
    """, events, "Delivery events")

def generate_campaigns(cur, n):
    rows=[]
    types=["EMAIL","SOCIAL","SEARCH","DISPLAY","AFFILIATE","PROMOTION"]
    for i in range(n):
        start = (datetime.now()-timedelta(days=random.randint(0,700))).date()
        end = start+timedelta(days=random.randint(7,90))
        rows.append((f"Campaign {i+1}",random.choice(types),start,end,
                     money(random.uniform(10000,1000000)),
                     random.choice(["PLANNED","ACTIVE","PAUSED","COMPLETED"])))
    bulk_insert(cur, """
        INSERT INTO campaigns
        (campaign_name,campaign_type,start_date,end_date,budget,campaign_status)
        VALUES (%s,%s,%s,%s,%s,%s)
    """, rows, "Campaigns")
    ids=existing_ids(cur,"campaigns","campaign_id")
    channels=[]
    for cid in ids:
        for ch in random.sample(["EMAIL","SOCIAL","SEARCH","DISPLAY","AFFILIATE"],
                                random.randint(1,3)):
            channels.append((cid,ch,money(random.uniform(1000,50000))))
    bulk_insert(cur, """
        INSERT INTO campaign_channels
        (campaign_id,channel_type,channel_budget)
        VALUES (%s,%s,%s)
    """,channels,"Campaign channels")
    return ids

def generate_customer_campaigns(cur, customer_ids, campaign_ids):
    rows=[]
    for cid in customer_ids:
        for camp in random.sample(campaign_ids, min(len(campaign_ids), random.randint(1,4))):
            status=random.choice(["TARGETED","OPENED","CLICKED","CONVERTED","UNSUBSCRIBED"])
            value=money(random.uniform(100,10000)) if status=="CONVERTED" else Decimal("0")
            rows.append((cid,camp,dt(random.randint(0,500)),status,value))
    bulk_insert(cur, """
        INSERT INTO customer_campaigns
        (customer_id,campaign_id,enrollment_date,response_status,conversion_value)
        VALUES (%s,%s,%s,%s,%s)
    """,rows,"Customer campaigns")

def generate_ad_clicks(cur, customer_ids, campaign_ids, n):
    rows=[]
    for _ in tqdm(range(n),desc="Ad clicks",unit="click"):
        rows.append((random.choice(customer_ids) if random.random()<.85 else None,
                     random.choice(campaign_ids),random.choice(["EMAIL","SOCIAL","SEARCH","DISPLAY","AFFILIATE"]),
                     fake.date_time_between(start_date="-1y",end_date="now"),
                     random.choice(["DESKTOP","MOBILE","TABLET"]),
                     random.choice(["/home","/products","/sale","/checkout"]),
                     random.random()<.08))
    bulk_insert(cur, """
        INSERT INTO ad_clicks
        (customer_id,campaign_id,channel_type,click_timestamp,device_type,landing_page,conversion_flag)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """,rows,"Ad clicks")

def generate_segments(cur, n):
    names=["VIP","High Value","Frequent Buyers","New Customers","At Risk","Dormant","Budget Buyers","Loyal"]
    rows=[]
    for i in range(n):
        min_ltv = money(random.uniform(0,50000))
        max_ltv = money(float(min_ltv) + random.uniform(50000,250000))
        rows.append((names[i],f"Customer segment: {names[i]}",
                     min_ltv,max_ltv,"ACTIVE"))
    bulk_insert(cur, """
        INSERT INTO customer_segments
        (segment_name,description,min_lifetime_value,max_lifetime_value,segment_status)
        VALUES (%s,%s,%s,%s,%s)
    """,rows,"Customer segments")
    return existing_ids(cur,"customer_segments","segment_id")

def generate_memberships(cur, customer_ids, segment_ids):
    rows=[]
    for cid in customer_ids:
        for sid in random.sample(segment_ids, min(len(segment_ids),random.choices([1,2],[75,25])[0])):
            start=dt(random.randint(30,500))
            end=None if random.random()<.75 else start+timedelta(days=random.randint(10,100))
            rows.append((cid,sid,start,end,"ACTIVE" if end is None else "INACTIVE"))
    bulk_insert(cur, """
        INSERT INTO customer_segment_memberships
        (customer_id,segment_id,effective_from,effective_to,membership_status)
        VALUES (%s,%s,%s,%s,%s)
    """,rows,"Segment memberships")

def generate_feedback(cur, customer_ids, order_ids, n):
    rows=[]
    for _ in range(n):
        cid=random.choice(customer_ids)
        oid=random.choice(order_ids) if random.random()<.8 else None
        rows.append((cid,oid,random.choices([1,2,3,4,5],[3,5,12,30,50])[0],
                     random.choice(["Good product","Fast delivery","Could be better","Excellent service","Not satisfied"]),
                     fake.date_time_between(start_date="-1y",end_date="now"),
                     random.choice(["VISIBLE","VISIBLE","VISIBLE","HIDDEN","FLAGGED"])))
    bulk_insert(cur, """
        INSERT INTO customer_feedback
        (customer_id,order_id,rating,feedback_text,feedback_date,feedback_status)
        VALUES (%s,%s,%s,%s,%s,%s)
    """,rows,"Customer feedback")

def generate_tickets(cur, customer_ids, order_ids, n):
    ticket_rows=[]
    types=["ORDER_ISSUE","PAYMENT_ISSUE","DELIVERY_ISSUE","REFUND_ISSUE","PRODUCT_ISSUE","GENERAL"]
    subjects={
        "ORDER_ISSUE":"Order issue",
        "PAYMENT_ISSUE":"Payment issue",
        "DELIVERY_ISSUE":"Delivery delayed",
        "REFUND_ISSUE":"Refund request",
        "PRODUCT_ISSUE":"Product issue",
        "GENERAL":"General enquiry",
    }
    for _ in tqdm(range(n),desc="Support tickets",unit="ticket"):
        typ=random.choice(types)
        ticket_rows.append((random.choice(customer_ids),
                            random.choice(order_ids) if random.random()<.75 else None,
                            typ,random.choice(["LOW","MEDIUM","HIGH","URGENT"]),
                            random.choice(["OPEN","IN_PROGRESS","RESOLVED","CLOSED"]),
                            subjects[typ],fake.sentence(nb_words=10),
                            fake.date_time_between(start_date="-1y",end_date="now"),None))
    bulk_insert(cur, """
        INSERT INTO support_tickets
        (customer_id,order_id,ticket_type,priority,ticket_status,subject,description,created_at,resolved_at)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """,ticket_rows,"Support tickets")

    ticket_ids=existing_ids(cur,"support_tickets","ticket_id")
    events=[]
    for tid in ticket_ids:
        created=dt(random.randint(0,365))
        events.append((tid,"CREATED",created,None,"Ticket created"))
        if random.random()<.75:
            events.append((tid,"ASSIGNED",created+timedelta(hours=2),fake.name(),"Assigned to support agent"))
        if random.random()<.5:
            events.append((tid,"CUSTOMER_REPLY",created+timedelta(hours=8),None,"Customer replied"))
        if random.random()<.7:
            events.append((tid,"AGENT_REPLY",created+timedelta(days=1),fake.name(),"Agent response"))
        if random.random()<.35:
            events.append((tid,"ESCALATED",created+timedelta(days=1),fake.name(),"Escalated"))
        if random.random()<.55:
            events.append((tid,"RESOLVED",created+timedelta(days=2),fake.name(),"Resolved"))
        if random.random()<.35:
            events.append((tid,"CLOSED",created+timedelta(days=3),fake.name(),"Closed"))
    bulk_insert(cur, """
        INSERT INTO ticket_events
        (ticket_id,event_type,event_timestamp,agent_name,notes)
        VALUES (%s,%s,%s,%s,%s)
    """,events,"Ticket events")

def print_counts(cur):
    tables=[
        "categories","subcategories","brands","customers","customer_addresses",
        "products","warehouses","orders","order_items","payments","returns",
        "return_items","refunds","inventory","inventory_transactions",
        "stock_adjustments","shipping_addresses","shipments","shipment_items",
        "delivery_events","campaigns","campaign_channels","customer_campaigns",
        "ad_clicks","customer_feedback","customer_segments",
        "customer_segment_memberships","support_tickets","ticket_events"
    ]
    print("\n" + "="*60)
    print("FINAL ROW COUNTS")
    print("="*60)
    for t in tables:
        print(f"{t:32s} {scalar(cur, f'SELECT COUNT(*) FROM {t}'):>10,}")

def main():
    print("\n" + "="*60)
    print("METRICGUARD DATA GENERATOR")
    print("="*60)
    print(f"Database : {MYSQL_CONFIG['database']}")
    print(f"Mode     : {MODE}")
    print(f"Seed     : {SEED}")
    print("="*60)

    conn = None
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        cur = conn.cursor()
        print("\nConnected to MySQL successfully.\n")

        ensure_empty(cur)

        print("Generating reference data...")
        category_ids=generate_categories(cur,N["categories"])
        subcategory_ids=generate_subcategories(cur,category_ids)
        brand_ids=generate_brands(cur,N["brands"])
        customer_ids=generate_customers(cur,N["customers"])

        addr_by_customer={}
        # Generate addresses first, then build map.
        address_ids=generate_customer_addresses(cur,customer_ids)
        cur.execute("SELECT address_id,customer_id FROM customer_addresses")
        for aid,cid in cur.fetchall():
            addr_by_customer.setdefault(cid,[]).append(aid)

        product_ids=generate_products(cur,N["products"],subcategory_ids,brand_ids)
        warehouse_ids=generate_warehouses(cur,N["warehouses"])

        print("\nGenerating transactional data...")
        order_ids,item_rows=generate_orders(cur,N["orders"],customer_ids,addr_by_customer,product_ids)
        generate_payments(cur,order_ids)
        generate_returns(cur,order_ids)
        generate_return_items(cur)
        generate_refunds(cur)
        generate_inventory(cur,warehouse_ids,product_ids)
        generate_shipping(cur,customer_ids,addr_by_customer,order_ids,warehouse_ids)

        print("\nGenerating marketing/customer data...")
        campaign_ids=generate_campaigns(cur,N["campaigns"])
        generate_customer_campaigns(cur,customer_ids,campaign_ids)
        generate_ad_clicks(cur,customer_ids,campaign_ids,N["ad_clicks"])
        segment_ids=generate_segments(cur,N["segments"])
        generate_memberships(cur,customer_ids,segment_ids)
        generate_feedback(cur,customer_ids,order_ids,N["feedback"])

        print("\nGenerating support data...")
        generate_tickets(cur,customer_ids,order_ids,N["tickets"])

        conn.commit()
        print("\nTransaction committed successfully.")
        print_counts(cur)

        print("\nDATA GENERATION COMPLETED SUCCESSFULLY.")

    except Exception as e:
        if conn:
            conn.rollback()
        print("\nERROR:")
        print(type(e).__name__, str(e))
        print("\nTransaction rolled back.")
        raise
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    main()
