# Verification report — FIDERVUE v0.6.0

## Automated backend workflow tests
**16/16 passed** on isolated SQLite files, including:
- Initial dataset counts and role access restrictions; health/version/brand.
- Low-risk payment and unknown-recipient coverage.
- High-risk recipient without automatic sender restriction.
- Customer verification followed by explicit analyst approval.
- Routine verification, customer dispute, investigation lifecycle.
- Customer-initiated restriction and restoration; analyst-originated proposal requires customer confirmation.
- Trusted Activity Mode retaining critical checks.
- Assistant queries remain read-only and scoped to the selected demo customer.
- Audit records and invalid payment amounts.
- All six predefined Simulation Lab scenarios; persistent run history and unchanged operational transaction summary.
- Independent synthetic model evaluation with consistent metrics and unchanged operational transaction summary.
- Analyst-only simulated connector registry; local check, pause and resume; paused ingestion does not add transactions.
- Reset restores the seed dataset, clears simulation/evaluation histories and restores simulator connector states.

## Scenario suite
Each scenario tested the existing operational risk assessment code in a separate in-memory database.

| Scenario | Expected | Observed |
| --- | --- | --- |
| Routine payment | Allow | Allow |
| Recipient risk signals | Review | Review |
| Unrecognized device | Verify | Verify |
| Cross-channel activity | Review | Review |
| Limited recipient coverage | Allow | Allow; recipient remains unrated |
| Trusted mode with critical signals | Review | Review |

All six matched their predefined expectations. No automatic restrictions. Matching expectations is not proof of general real-world effectiveness.

## ML synthetic holdout
Independent deterministic seed 2026; 360 generated feature vectors (240 normal, 120 anomalous). Isolation Forest's native novelty decision produced TN=222, FP=18, FN=0, TP=120. Precision 86.96%, recall 100%, accuracy 95%, false-positive rate 7.5%. **These are synthetic anomaly-label metrics only, not real fraud detection rates.** The hybrid response policy is evaluated separately by the scenario suite. No threshold changes, automated retraining or model deployment.

## Built interface and browser verification
TypeScript compilation and Vite production build passed. Built assets included. Browser automation against an isolated FastAPI backend passed:
- FIDERVUE branding, entry screen and real-linking explanation; sample-data launch.
- All 10 primary institution destinations, recipient and model tabs; all primary customer screens.
- Initial red alert count (12); critical payment (13); recognition and explicit analyst approval (12).
- Unrated external recipient, trusted mode, restriction and shared state.
- All six lab scenarios through the UI; unchanged alert count; inspect persistent history.
- ML evaluation and confusion matrix.
- Simulator connector check, pause/resume and actual CSV download.
- Multiple successive assistant requests with refreshed follow-up options and expandable menu; Listen/Talk controls visible.
- Mobile viewport 390px, all main pages, no document horizontal overflow or uncaught browser errors.
- Desktop and mobile screenshot visual QA performed internally.

## Rerun tests
From backend: `python -m unittest discover -s tests -v`. Use your virtual environment's Python interpreter.

For browser automation, install Playwright (`python -m pip install playwright`, `python -m playwright install chromium`), start backend with FIDERVUE_DB set to a fresh temporary path, and from project root run `python qa/browser_smoke.py`. Default URL is http://127.0.0.1:8000; override with FIDERVUE_URL. FIDERVUE_BROWSER specifies a Chromium executable if needed. The browser test changes demo records; do not point it at your everyday demo database.

## Limitations
The project is a local synthetic demonstration. No live bank, UPI, card or provider integration; no real identity verification, account restrictions or payments. Role switching and the fixed confirmation code are intentionally simulated. Actual microphone capture and spoken audio were not verified with a physical microphone/speaker. Windows launcher authored for Windows; equivalent server command tested on Linux, not a native Windows runtime. Source and compiled bundle included. Name screening was preliminary, not trademark clearance.
