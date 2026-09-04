from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Decision(str, Enum):
    PROCEED = "PROCEED"
    VERIFY_OTP = "VERIFY_OTP"
    HOLD_FOR_REVIEW = "HOLD_FOR_REVIEW"
    BLOCK = "BLOCK"


class User(BaseModel):
    id: str
    name: str
    email: str
    usual_city: str
    trusted_device_id: str
    daily_transfer_limit: float
    average_transfer_amount: float
    account_status: Literal["ACTIVE", "FROZEN"] = "ACTIVE"


class Beneficiary(BaseModel):
    id: str
    name: str
    bank: str
    account_hint: str
    risk_tag: Literal["trusted", "new", "mule_suspected"] = "new"


class TransactionRequest(BaseModel):
    user_id: str
    beneficiary_id: str
    amount: float = Field(gt=0)
    channel: Literal["upi", "imps", "neft", "card"] = "imps"
    device_id: str
    ip_city: str
    hour_of_day: int = Field(ge=0, le=23)
    note: str = ""


class EngineSignal(BaseModel):
    name: str
    score: int = Field(ge=0, le=100)
    reasons: list[str]
    features: dict[str, Any] = Field(default_factory=dict)


class RiskResult(BaseModel):
    transaction_id: str
    score: int = Field(ge=0, le=100)
    level: RiskLevel
    decision: Decision
    reasons: list[str]
    engine_signals: list[EngineSignal]
    explanation: str
    otp_required: bool
    simulated: bool = True


class LoginRequest(BaseModel):
    email: str


class LoginResponse(BaseModel):
    user: User
    token: str


class OTPChallenge(BaseModel):
    transaction_id: str
    code_hint: str
    expires_in_seconds: int


class OTPVerifyRequest(BaseModel):
    transaction_id: str
    otp_code: str


class OTPVerifyResponse(BaseModel):
    transaction_id: str
    verified: bool
    message: str


class OverrideRequest(BaseModel):
    transaction_id: str
    reason: str


class OverrideResponse(BaseModel):
    transaction_id: str
    accepted: bool
    message: str


class SecurityHoldRequest(BaseModel):
    transaction_id: str
    reason: str = "Customer reported suspicious transfer"


class SecurityHoldResponse(BaseModel):
    transaction_id: str
    held: bool
    message: str


class DashboardResponse(BaseModel):
    user: User
    beneficiaries: list[Beneficiary]
    recent_results: list[RiskResult]
