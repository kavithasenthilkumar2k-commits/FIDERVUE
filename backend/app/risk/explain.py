from app.core.config import settings
from app.schemas import Decision, EngineSignal, RiskLevel

try:
    import httpx
except ImportError:
    httpx = None


def fallback_explanation(score: int, level: RiskLevel, decision: Decision, signals: list[EngineSignal]) -> str:
    top = sorted(signals, key=lambda item: item.score, reverse=True)[0]
    if decision.value == "PROCEED":
        action = "The payment can proceed because the simulated behaviour, time, and network signals are low risk."
    elif decision.value == "VERIFY_OTP":
        action = "Ask for OTP verification before continuing because one or more signals differ from the normal profile."
    elif decision.value == "HOLD_FOR_REVIEW":
        action = "Hold the payment for manual review because the combined score is high."
    else:
        action = "Block the payment in this demo because the simulated score is critical."
    return f"SENTRY scored this transfer {score}/100 ({level.value}). Strongest signal: {top.name} at {top.score}/100. {action}"


async def explain_with_gemini(score: int, level: RiskLevel, decision: Decision, signals: list[EngineSignal]) -> str:
    if not settings.gemini_api_key or httpx is None:
        return fallback_explanation(score, level, decision, signals)

    prompt = {
        "score": score,
        "level": level.value,
        "decision": decision.value,
        "signals": [signal.model_dump() for signal in signals],
        "instruction": "Explain this bank fraud-risk decision in two concise sentences. Say it is simulated.",
    }
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
    )
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.post(url, json={"contents": [{"parts": [{"text": str(prompt)}]}]})
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return fallback_explanation(score, level, decision, signals)
