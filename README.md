# SENTRY Hackathon Prototype

SENTRY is a simulated banking fraud-risk demo. It evaluates a transfer with deterministic Behaviour, Sequence/Time-decay, and Network engines, combines them into a graduated risk decision, and shows the result in a React flow.

This is not real banking software and does not claim production fraud accuracy.

## What is included

- FastAPI backend with shared Pydantic contracts
- SQLite persistence seeded with Rahul and multi-user mule-network demo data
- Deterministic Behaviour, Sequence/Time-decay, and Network risk engines
- Weighted risk scoring with `PROCEED`, `VERIFY_OTP`, `HOLD_FOR_REVIEW`, and `BLOCK`
- Optional Gemini explanation call with a deterministic fallback
- Simulated OTP flow using demo code `123456`
- Simulated manual override capture
- React/Vite frontend for login, dashboard-style transfer review, warnings, OTP, and override

## Demo users

- Rahul: `rahul@sentry.demo`
- Neha: `neha@sentry.demo`
- Arjun: `arjun@sentry.demo`

The frontend logs in as Rahul automatically for a reliable demo.

## Backend setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

Backend URL: `http://localhost:8000`

Useful endpoints:

- `GET /api/health`
- `GET /api/demo/scenarios`
- `POST /api/transactions/assess`

## Frontend setup

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend URL: `http://localhost:5173`

## Demo script

1. Open the frontend.
2. Select `Rahul legitimate purchase` and assess the transfer. It should stay low risk and proceed.
3. Select `Rahul account takeover`. It should become high or critical because of new device, unusual city, unusual time, high amount, and new beneficiary.
4. Select `Mule-network scenario`. It should show the Network engine as a major contributor.
5. For medium-risk cases, use OTP `123456`.
6. For hold/block cases, record the simulated manual review override.

## Gemini integration

Gemini is optional. If `GEMINI_API_KEY` is empty, explanations use the built-in deterministic fallback.

```bash
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash
```

## Notes for judges

Banking rails, OTP delivery, device detection, IP geolocation, and fraud labels are intentionally simulated. The prototype is designed to demonstrate the architecture and explainability flow, not to process real money or predict real fraud.
