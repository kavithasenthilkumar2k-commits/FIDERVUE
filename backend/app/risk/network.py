from app.db import repository
from app.schemas import Beneficiary, EngineSignal, TransactionRequest


def evaluate_network(beneficiary: Beneficiary, request: TransactionRequest) -> EngineSignal:
    score = 0
    reasons: list[str] = []
    distinct_sources = repository.count_recent_beneficiary_inflows(request.beneficiary_id)

    if beneficiary.risk_tag == "mule_suspected":
        score += 45
        reasons.append("beneficiary appears in the synthetic mule-network watchlist")
    elif beneficiary.risk_tag == "new":
        score += 12
        reasons.append("beneficiary has limited network history")
    else:
        reasons.append("beneficiary network profile is trusted")

    if distinct_sources >= 2:
        score += 25
        reasons.append("same beneficiary has received funds from multiple demo users")

    if request.note.lower().find("urgent") >= 0:
        score += 8
        reasons.append("payment note contains urgency language")

    return EngineSignal(
        name="Network",
        score=min(score, 100),
        reasons=reasons,
        features={
            "beneficiary_risk_tag": beneficiary.risk_tag,
            "distinct_recent_sources": distinct_sources,
        },
    )
