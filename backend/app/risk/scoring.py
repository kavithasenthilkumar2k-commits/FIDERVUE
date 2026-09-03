from app.schemas import Decision, EngineSignal, RiskLevel


WEIGHTS = {
    "Behaviour": 0.45,
    "Sequence/Time-decay": 0.25,
    "Network": 0.30,
}


def calculate_score(signals: list[EngineSignal]) -> int:
    weighted = sum(signal.score * WEIGHTS.get(signal.name, 0.0) for signal in signals)
    max_signal = max((signal.score for signal in signals), default=0)
    escalation = 12 if max_signal >= 70 else 0
    return min(100, round(weighted + escalation))


def classify(score: int) -> tuple[RiskLevel, Decision]:
    if score >= 85:
        return RiskLevel.CRITICAL, Decision.BLOCK
    if score >= 65:
        return RiskLevel.HIGH, Decision.HOLD_FOR_REVIEW
    if score >= 35:
        return RiskLevel.MEDIUM, Decision.VERIFY_OTP
    return RiskLevel.LOW, Decision.PROCEED
