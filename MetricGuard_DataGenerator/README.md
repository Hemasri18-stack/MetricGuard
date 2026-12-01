# MetricGuard Data Generator

This generator inserts realistic test/full data into the EXISTING
`metricguard_analytics` MySQL schema. It does not create or alter tables.

## 1. Configure MySQL

Open `generate_data.py` and change only:

    "password": "PUT_YOUR_MYSQL_PASSWORD_HERE",

Do not share your password.

## 2. Install packages

Open Command Prompt in this folder:

    python -m pip install -r requirements.txt

## 3. Run TEST mode

Keep:

    MODE = "test"

Then:

    python generate_data.py

The test run is deliberately small. Verify the output and MySQL counts before using full mode.

## 4. Run FULL mode

After the test succeeds, change:

    MODE = "full"

Then:

    python generate_data.py

Full mode creates approximately 10,000 customers, 1,000 products,
50,000 orders, 150,000+ order items, and related transactional,
shipping, marketing, segmentation, feedback, and support data.

## Important

The generator expects the data tables to be empty before the first run.
It preserves the 12 pre-existing subcategory rows if they already exist.

If the script fails, it rolls back the current transaction.

Do not manually delete tables or change the schema.
