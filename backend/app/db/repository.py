from app.db.database import (
    connect,
    json_dumps,
    json_loads,
    row_to_dict,
)
from app.schemas import (
    Beneficiary,
    RiskResult,
    TransactionRequest,
    User,
)


def get_user_by_email(email: str) -> User | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    data = row_to_dict(row)
    return User(**data) if data else None


def get_user(user_id: str) -> User | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()

    data = row_to_dict(row)
    return User(**data) if data else None


def list_beneficiaries(user_id: str) -> list[Beneficiary]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, name, bank, account_hint, risk_tag
            FROM beneficiaries
            WHERE user_id = ?
            ORDER BY risk_tag, name
            """,
            (user_id,),
        ).fetchall()

    return [
        Beneficiary(**row_to_dict(row))
        for row in rows
        if row_to_dict(row)
    ]


def get_beneficiary(beneficiary_id: str) -> Beneficiary | None:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT id, name, bank, account_hint, risk_tag
            FROM beneficiaries
            WHERE id = ?
            """,
            (beneficiary_id,),
        ).fetchone()

    data = row_to_dict(row)
    return Beneficiary(**data) if data else None


def count_recent_beneficiary_inflows(beneficiary_id: str) -> int:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(DISTINCT user_id) AS source_count
            FROM transactions
            WHERE beneficiary_id IN (
                SELECT linked.id
                FROM beneficiaries selected
                JOIN beneficiaries linked
                  ON linked.bank = selected.bank
                 AND linked.account_hint = selected.account_hint
                WHERE selected.id = ?
            )
            """,
            (beneficiary_id,),
        ).fetchone()

    return int(row["source_count"]) if row else 0


def create_transaction(
    transaction_id: str,
    request: TransactionRequest,
    created_at: str,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO transactions
            (
                id,
                user_id,
                beneficiary_id,
                amount,
                channel,
                device_id,
                ip_city,
                hour_of_day,
                note,
                created_at,
                status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                transaction_id,
                request.user_id,
                request.beneficiary_id,
                request.amount,
                request.channel,
                request.device_id,
                request.ip_city,
                request.hour_of_day,
                request.note,
                created_at,
                "RISK_EVALUATED",
            ),
        )


def save_risk_result(
    transaction_id: str,
    result: RiskResult,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET risk_result_json = ?,
                status = ?
            WHERE id = ?
            """,
            (
                json_dumps(result.model_dump()),
                result.decision.value,
                transaction_id,
            ),
        )


def list_recent_results(
    user_id: str,
    limit: int = 5,
) -> list[RiskResult]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT risk_result_json
            FROM transactions
            WHERE user_id = ?
              AND risk_result_json IS NOT NULL
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()

    return [
        RiskResult(**json_loads(row["risk_result_json"]))
        for row in rows
    ]


def save_otp(
    transaction_id: str,
    code: str,
    expires_at: str,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO otp_challenges
            (
                transaction_id,
                code,
                expires_at,
                verified
            )
            VALUES (?, ?, ?, 0)
            """,
            (
                transaction_id,
                code,
                expires_at,
            ),
        )


def verify_otp(
    transaction_id: str,
    code: str,
) -> bool:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT code, verified
            FROM otp_challenges
            WHERE transaction_id = ?
            """,
            (transaction_id,),
        ).fetchone()

        if not row or row["verified"]:
            return False

        if row["code"] != code:
            return False

        conn.execute(
            """
            UPDATE otp_challenges
            SET verified = 1
            WHERE transaction_id = ?
            """,
            (transaction_id,),
        )

        conn.execute(
            """
            UPDATE transactions
            SET status = ?
            WHERE id = ?
            """,
            (
                "OTP_VERIFIED",
                transaction_id,
            ),
        )

        return True


def mark_overridden(
    transaction_id: str,
    reason: str,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET status = ? || ':' || ?
            WHERE id = ?
            """,
            (
                "MANUAL_OVERRIDE",
                reason[:120],
                transaction_id,
            ),
        )


def mark_security_hold(
    transaction_id: str,
    reason: str,
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET status = ? || ':' || ?
            WHERE id = ?
            """,
            (
                "SECURITY_HOLD",
                reason[:120],
                transaction_id,
            ),
        )


# ---------------------------------------------------------
# ACCOUNT SECURITY
# ---------------------------------------------------------


def mark_transaction_blocked(
    transaction_id: str,
    reason: str = "Unauthorized transaction reported",
) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE transactions
            SET status = ?
            WHERE id = ?
            """,
            (
                "BLOCKED:" + reason[:120],
                transaction_id,
            ),
        )


def freeze_account(user_id: str) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE users
            SET account_status = 'FROZEN'
            WHERE id = ?
            """,
            (user_id,),
        )


def unfreeze_account(user_id: str) -> None:
    with connect() as conn:
        conn.execute(
            """
            UPDATE users
            SET account_status = 'ACTIVE'
            WHERE id = ?
            """,
            (user_id,),
        )


def is_account_frozen(user_id: str) -> bool:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT account_status
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

    return bool(
        row and row["account_status"] == "FROZEN"
    )


def get_transaction_user_id(
    transaction_id: str,
) -> str | None:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT user_id
            FROM transactions
            WHERE id = ?
            """,
            (transaction_id,),
        ).fetchone()

    return row["user_id"] if row else None