from datetime import timedelta

from fastapi import APIRouter, HTTPException

from app.core.time import utcnow
from app.db import repository
from app.risk.service import assess_transaction
from app.schemas import (
    DashboardResponse,
    LoginRequest,
    LoginResponse,
    OTPChallenge,
    OTPVerifyRequest,
    OTPVerifyResponse,
    OverrideRequest,
    OverrideResponse,
    SecurityHoldRequest,
    SecurityHoldResponse,
    TransactionRequest,
)

router = APIRouter()

DEMO_OTP_CODE = "123456"


@router.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "mode": "simulated-demo",
    }


# ---------------------------------------------------------
# AUTHENTICATION
# ---------------------------------------------------------


@router.post("/auth/login", response_model=LoginResponse)
def login(request: LoginRequest) -> LoginResponse:
    user = repository.get_user_by_email(request.email)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Demo user not found",
        )

    return LoginResponse(
        user=user,
        token=f"demo-token-{user.id}",
    )


# ---------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------


@router.get(
    "/dashboard/{user_id}",
    response_model=DashboardResponse,
)
def dashboard(user_id: str) -> DashboardResponse:
    user = repository.get_user(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Demo user not found",
        )

    return DashboardResponse(
        user=user,
        beneficiaries=repository.list_beneficiaries(user_id),
        recent_results=repository.list_recent_results(user_id),
    )


# ---------------------------------------------------------
# TRANSACTION RISK ASSESSMENT
# ---------------------------------------------------------


@router.post("/transactions/assess")
async def assess(request: TransactionRequest):
    try:
        return await assess_transaction(request)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc


# ---------------------------------------------------------
# UNAUTHORIZED TRANSACTION REPORTING
# ---------------------------------------------------------


@router.post(
    "/transactions/report-unauthorized",
    response_model=SecurityHoldResponse,
)
def report_unauthorized(
    request: SecurityHoldRequest,
) -> SecurityHoldResponse:

    user_id = repository.get_transaction_user_id(
        request.transaction_id
    )

    if not user_id:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    # The transaction must be stopped immediately.
    repository.mark_transaction_blocked(
        request.transaction_id,
        "Customer reported transaction as unauthorized",
    )

    return SecurityHoldResponse(
        transaction_id=request.transaction_id,
        held=True,
        message=(
            "Transaction blocked. "
            "No funds have been transferred. "
            "Redirecting to bank security."
        ),
    )


# ---------------------------------------------------------
# BANK SECURITY CENTER — FREEZE ACCOUNT
# ---------------------------------------------------------


@router.post("/security/freeze/{user_id}")
def freeze_account(user_id: str) -> dict[str, object]:
    user = repository.get_user(user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Demo user not found",
        )

    repository.freeze_account(user_id)

    return {
        "user_id": user_id,
        "frozen": True,
        "message": (
            "Account frozen successfully. "
            "Outgoing transactions are now blocked."
        ),
    }


# ---------------------------------------------------------
# OTP
# ---------------------------------------------------------


@router.post(
    "/otp/challenge/{transaction_id}",
    response_model=OTPChallenge,
)
def create_otp(transaction_id: str) -> OTPChallenge:
    expires_at = (
        utcnow() + timedelta(minutes=5)
    ).isoformat()

    repository.save_otp(
        transaction_id,
        DEMO_OTP_CODE,
        expires_at,
    )

    return OTPChallenge(
        transaction_id=transaction_id,
        code_hint="Demo OTP is 123456",
        expires_in_seconds=300,
    )


@router.post(
    "/otp/verify",
    response_model=OTPVerifyResponse,
)
def verify_otp(
    request: OTPVerifyRequest,
) -> OTPVerifyResponse:

    verified = repository.verify_otp(
        request.transaction_id,
        request.otp_code,
    )

    return OTPVerifyResponse(
        transaction_id=request.transaction_id,
        verified=verified,
        message=(
            "OTP verified. Transfer may proceed."
            if verified
            else "OTP failed or already used."
        ),
    )


# ---------------------------------------------------------
# MANUAL OVERRIDE
# ---------------------------------------------------------


@router.post(
    "/transactions/override",
    response_model=OverrideResponse,
)
def override(
    request: OverrideRequest,
) -> OverrideResponse:

    repository.mark_overridden(
        request.transaction_id,
        request.reason,
    )

    return OverrideResponse(
        transaction_id=request.transaction_id,
        accepted=True,
        message=(
            "Manual demo override captured. "
            "No real money moved."
        ),
    )


# ---------------------------------------------------------
# SECURITY HOLD
# ---------------------------------------------------------


@router.post(
    "/transactions/security-hold",
    response_model=SecurityHoldResponse,
)
def security_hold(
    request: SecurityHoldRequest,
) -> SecurityHoldResponse:

    repository.mark_security_hold(
        request.transaction_id,
        request.reason,
    )

    return SecurityHoldResponse(
        transaction_id=request.transaction_id,
        held=True,
        message=(
            "Transfer held. "
            "Customer is being redirected to bank security."
        ),
    )


# ---------------------------------------------------------
# DEMO SCENARIOS
# ---------------------------------------------------------


@router.get("/demo/scenarios")
def scenarios() -> dict[str, list[dict[str, object]]]:
    return {
        "scenarios": [
            {
                "id": "legit_rahul_purchase",
                "name": "Rahul legitimate purchase",
                "description": (
                    "Trusted device, Mumbai, trusted "
                    "beneficiary, amount within pattern."
                ),
                "request": {
                    "user_id": "u_rahul",
                    "beneficiary_id": "b_rahul_vendor",
                    "amount": 200000,
                    "channel": "imps",
                    "device_id": "rahul-phone-1",
                    "ip_city": "Mumbai",
                    "hour_of_day": 14,
                    "note": "Laptop purchase",
                },
            },
            {
                "id": "rahul_account_takeover",
                "name": "Rahul account takeover",
                "description": (
                    "New device, unusual location and time, "
                    "high amount, new beneficiary."
                ),
                "request": {
                    "user_id": "u_rahul",
                    "beneficiary_id": "b_new_crypto",
                    "amount": 420000,
                    "channel": "upi",
                    "device_id": "unknown-android-77",
                    "ip_city": "Kolkata",
                    "hour_of_day": 2,
                    "note": "urgent wallet movement",
                },
            },
            {
                "id": "mule_network",
                "name": "Mule-network scenario",
                "description": (
                    "Synthetic beneficiary linked across multiple "
                    "users and tagged as mule-suspected."
                ),
                "request": {
                    "user_id": "u_rahul",
                    "beneficiary_id": "b_mule_alpha",
                    "amount": 150000,
                    "channel": "imps",
                    "device_id": "rahul-phone-1",
                    "ip_city": "Mumbai",
                    "hour_of_day": 20,
                    "note": "vendor settlement",
                },
            },
        ]
    }