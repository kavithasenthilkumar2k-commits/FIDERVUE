from app.db.database import connect, init_db


USERS = [
    (
        "u_rahul",
        "Rahul Sharma",
        "rahul@sentry.demo",
        "Mumbai",
        "rahul-phone-1",
        300000.0,
        85000.0,
    ),
    ("u_neha", "Neha Rao", "neha@sentry.demo", "Bengaluru", "neha-laptop-1", 200000.0, 45000.0),
    ("u_arjun", "Arjun Mehta", "arjun@sentry.demo", "Delhi", "arjun-phone-1", 180000.0, 38000.0),
]

BENEFICIARIES = [
    ("b_rahul_vendor", "u_rahul", "Apex Electronics", "HDFC Bank", "XXXX-2190", "trusted"),
    ("b_rahul_family", "u_rahul", "Priya Sharma", "ICICI Bank", "XXXX-4432", "trusted"),
    ("b_new_crypto", "u_rahul", "Kite Digital Assets", "Axis Bank", "XXXX-7841", "new"),
    ("b_mule_alpha", "u_rahul", "R K Traders", "Yes Bank", "XXXX-9188", "mule_suspected"),
    ("b_neha_mule", "u_neha", "R K Traders", "Yes Bank", "XXXX-9188", "mule_suspected"),
    ("b_arjun_mule", "u_arjun", "R K Traders", "Yes Bank", "XXXX-9188", "mule_suspected"),
]

HISTORICAL_TRANSACTIONS = [
    (
        "seed_neha_to_mule",
        "u_neha",
        "b_neha_mule",
        74000.0,
        "imps",
        "neha-laptop-1",
        "Bengaluru",
        19,
        "supplier advance",
        "2026-09-01T13:00:00+00:00",
        None,
        "SEED_HISTORY",
    ),
    (
        "seed_arjun_to_mule",
        "u_arjun",
        "b_arjun_mule",
        83000.0,
        "upi",
        "arjun-phone-1",
        "Delhi",
        21,
        "vendor payout",
        "2026-09-02T15:30:00+00:00",
        None,
        "SEED_HISTORY",
    ),
]


def seed_demo_data() -> None:
    init_db()
    with connect() as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO users
            (id, name, email, usual_city, trusted_device_id, daily_transfer_limit, average_transfer_amount)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            USERS,
        )
        conn.executemany(
            """
            INSERT OR REPLACE INTO beneficiaries
            (id, user_id, name, bank, account_hint, risk_tag)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            BENEFICIARIES,
        )
        conn.executemany(
            """
            INSERT OR REPLACE INTO transactions
            (id, user_id, beneficiary_id, amount, channel, device_id, ip_city, hour_of_day, note, created_at, risk_result_json, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            HISTORICAL_TRANSACTIONS,
        )
