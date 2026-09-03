from app.schemas import EngineSignal, TransactionRequest, User


def evaluate_behaviour(user: User, request: TransactionRequest) -> EngineSignal:
    score = 0
    reasons: list[str] = []

    amount_ratio = request.amount / max(user.average_transfer_amount, 1)
    if amount_ratio >= 4:
        score += 35
        reasons.append("amount is far above Rahul's usual transfer pattern")
    elif amount_ratio >= 2:
        score += 18
        reasons.append("amount is higher than the usual transfer pattern")
    else:
        reasons.append("amount is consistent with the usual transfer pattern")

    if request.amount > user.daily_transfer_limit:
        score += 28
        reasons.append("amount exceeds the configured daily transfer limit")

    if request.device_id != user.trusted_device_id:
        score += 25
        reasons.append("device does not match the trusted device profile")
    else:
        reasons.append("trusted device matched")

    if request.ip_city.lower() != user.usual_city.lower():
        score += 18
        reasons.append("location differs from the normal banking city")
    else:
        reasons.append("location matches the normal banking city")

    return EngineSignal(
        name="Behaviour",
        score=min(score, 100),
        reasons=reasons,
        features={
            "amount_ratio": round(amount_ratio, 2),
            "trusted_device": request.device_id == user.trusted_device_id,
            "usual_city": user.usual_city,
        },
    )
