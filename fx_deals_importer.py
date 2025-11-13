import csv
import psycopg2
from datetime import datetime

# ----------------------------
# CONFIGURATION
# ----------------------------
DB_CONFIG = {
    "dbname": "fx_deals_db",
    "user": "fx_user",
    "password": "fx_pass",
    "host": "localhost",
    "port": 5432
}

CSV_FILE = "fx_deals_sample.csv"

# ----------------------------
# DATABASE SETUP
# ----------------------------
def init_db():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fx_deals (
            id SERIAL PRIMARY KEY,
            deal_unique_id VARCHAR(50) UNIQUE NOT NULL,
            from_currency_iso_code CHAR(3) NOT NULL,
            to_currency_iso_code CHAR(3) NOT NULL,
            deal_timestamp TIMESTAMP NOT NULL,
            deal_amount NUMERIC(15,2) NOT NULL
        );
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Database initialized successfully.")


# ----------------------------
# VALIDATION LOGIC
# ----------------------------
def validate_row(row):
    required_fields = ["deal_unique_id", "from_currency_iso_code", "to_currency_iso_code", "deal_timestamp", "deal_amount"]
    for field in required_fields:
        if not row.get(field):
            print(f"❌ Missing field: {field} in row {row}")
            return False

    if len(row["from_currency_iso_code"]) != 3 or len(row["to_currency_iso_code"]) != 3:
        print(f"❌ Invalid currency code in row: {row}")
        return False

    try:
        datetime.fromisoformat(row["deal_timestamp"].replace("Z", "+00:00"))
    except Exception:
        print(f"❌ Invalid timestamp: {row['deal_timestamp']}")
        return False

    try:
        float(row["deal_amount"])
    except ValueError:
        print(f"❌ Invalid amount: {row['deal_amount']}")
        return False

    return True


# ----------------------------
# IMPORT LOGIC
# ----------------------------
def import_csv():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    imported, skipped = 0, 0

    with open(CSV_FILE, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if not validate_row(row):
                skipped += 1
                continue

            cur.execute("SELECT 1 FROM fx_deals WHERE deal_unique_id = %s", (row["deal_unique_id"],))
            if cur.fetchone():
                print(f"⚠️ Skipped duplicate deal ID: {row['deal_unique_id']}")
                skipped += 1
                continue

            try:
                cur.execute("""
                    INSERT INTO fx_deals (deal_unique_id, from_currency_iso_code, to_currency_iso_code, deal_timestamp, deal_amount)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    row["deal_unique_id"],
                    row["from_currency_iso_code"],
                    row["to_currency_iso_code"],
                    datetime.fromisoformat(row["deal_timestamp"].replace("Z", "+00:00")),
                    float(row["deal_amount"])
                ))
                conn.commit()
                imported += 1
                print(f"✅ Imported deal: {row['deal_unique_id']}")
            except Exception as e:
                print(f"❌ Failed to insert row {row}: {e}")
                conn.rollback()

    cur.close()
    conn.close()
    print(f"\n📊 Import complete: {imported} imported, {skipped} skipped.")


# ----------------------------
# MAIN
# ----------------------------
if __name__ == "__main__":
    print("🚀 Starting FX Deals Importer...")
    init_db()
    import_csv()
