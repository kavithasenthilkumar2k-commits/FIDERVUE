from uuid import uuid4

from app.core.time import iso_now
from app.db import repository
from app.risk.behaviour import evaluate_behaviour
from app.risk.explain import explain_with_gemini
from app.risk.network import evaluate_network
from app.risk.scoring import calculate_score, classify
from app.risk.sequence import evaluate_sequence
from app.schemas import RiskResult, TransactionRequest


async def assess_transaction(request: TransactionRequest) -> RiskResult:
    user = repository.get_user(request.user_id)
    beneficiary = repository.get_beneficiary(request.beneficiary_id)
    if not user:
        raise ValueError("Unknown user")
    if not beneficiary:
        raise ValueError("Unknown beneficiary")

    transaction_id = f"txn_{uuid4().hex[:10]}"
    repository.create_transaction(transaction_id, request, iso_now())

    signals = [
        evaluate_behaviour(user, request),
        evaluate_sequence(request, beneficiary.risk_tag),
        evaluate_network(beneficiary, request),
    ]
    score = calculate_score(signals)
    level, decision = classify(score)
    explanation = await explain_with_gemini(score, level, decision, signals)
    reasons = [reason for signal in signals for reason in signal.reasons]

    result = RiskResult(
        transaction_id=transaction_id,
        score=score,
        level=level,
        decision=decision,
        reasons=reasons,
        engine_signals=signals,
        explanation=explanation,
        otp_required=decision.value == "VERIFY_OTP",
    )
    repository.save_risk_result(transaction_id, result)
    return result
