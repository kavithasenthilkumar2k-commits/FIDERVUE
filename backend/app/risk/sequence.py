from app.schemas import EngineSignal, TransactionRequest


def evaluate_sequence(request: TransactionRequest, beneficiary_age_hint: str) -> EngineSignal:
    score = 0
    reasons: list[str] = []

    if beneficiary_age_hint in {"new", "mule_suspected"}:
        score += 20
        reasons.append("beneficiary is not part of the trusted transfer routine")
    else:
        reasons.append("beneficiary is already trusted")

    if request.hour_of_day < 6 or request.hour_of_day > 22:
        score += 24
        reasons.append("transfer is happening at an unusual time")
    elif request.hour_of_day in {6, 22}:
        score += 10
        reasons.append("transfer time is slightly outside the normal daytime window")
    else:
        reasons.append("transfer time is normal")

    if request.channel in {"imps", "upi"} and request.amount >= 250000:
        score += 18
        reasons.append("large instant transfer has higher time-decay risk")

    return EngineSignal(
        name="Sequence/Time-decay",
        score=min(score, 100),
        reasons=reasons,
        features={
            "hour_of_day": request.hour_of_day,
            "beneficiary_age_hint": beneficiary_age_hint,
            "instant_channel": request.channel in {"imps", "upi"},
        },
    )
