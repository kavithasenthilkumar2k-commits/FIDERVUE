# FIDERVUE — Financial Security | Carbon Edition
**Version 0.6.0 · Hackathon prototype · Batches A–F**

FIDERVUE is a simulated financial-security layer for participating institutions. It monitors linked payment channels, evaluates both the sender and the recipient, and recommends additional verification or analyst review. It does not declare a payment fraudulent or restrict an account automatically on the basis of a risk score.

## Start on Windows (recommended)

1. Extract this ZIP completely; open the **FIDERVUE** folder in VS Code.
2. Install Python 3.11 or 3.12 if necessary. Enable the PATH option during installation.
3. Double-click `run_fidervue.bat` (or run `.\run_fidervue.bat` in the VS Code terminal). The first start creates an isolated Python environment and installs dependencies; internet access is required for that installation.
4. After Uvicorn says it is running, open **http://127.0.0.1:8000** in Chrome.
5. Choose **Explore with sample data** on the entry screen. The account-linking option describes a real-world provider-mediated flow but does not request or store financial credentials.
6. Keep the terminal open while using FIDERVUE. Press Ctrl+C to stop the server.

The compiled React interface is already included: **Node.js is not needed just to run the demo.** On Linux/macOS use `bash run_fidervue.sh`.

### Manual startup

From FIDERVUE in a Windows PowerShell terminal:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If `py` is unavailable use `python -m venv .venv`. Do not open the compiled HTML directly; the interface needs the local backend. The local API docs are at http://127.0.0.1:8000/docs.

## What to demonstrate
The initial dataset has four fictional customers, six recipient profiles, 28 payment instruments, 48 transactions, 12 open alerts and two investigation cases. All initial and newly added records are local and persistent.

1. **Institution overview:** inspect live counts from SQLite. Open the red Fraud Alerts badge below Transaction Monitor.
2. **Recipient checks:** Entity Intelligence → Recipient Intelligence. Compare established recipients, a recipient with several risk signals, and the external unrated recipient.
3. **Payment assessment:** select Evaluate payment. Choose Aarav (CUS-1048), an active instrument, Recipient 8821 (R-8821), ₹25,000 and a recognized demo device. Submit. FIDERVUE recommends analyst review; no instrument is automatically restricted. Inspect the individual risk indicators.
4. **Customer verification:** switch to Customer at the top; choose Aarav. Open My transactions and the new payment. Enter demo code **246810** and select “I recognize this payment.” A critical payment still awaits analyst review even after customer confirmation.
5. **Analyst review:** switch to Institution, open Fraud Alerts and the new transaction. Select Approve and enter a review rationale. Record the decision. The badge decreases and the status updates. Alternatively the analyst may decline explicitly or open an investigation.
6. **Protection/recovery:** in Customer → Security controls, choose specific instrument(s), type a reason and use demo code 246810. Submit for review. In Institution → Adaptive Safe Mode, select that customer and authorize or reject with a rationale. Other instruments remain active. Repeat using Request restoration to restore the restricted instrument. An analyst-originated proposal first requires customer confirmation.
7. **Trusted Activity Mode:** Customer → Security controls; select 1 hour, 6 hours or until midnight India time, then verify with the demo code. Routine additional checks may be reduced; recipient, device, authentication and serious cross-instrument signals remain active.
8. **FIDERVUE Assistant:** the floating right-side button stays available on every page in both interfaces. Ask to review transactions, see alerts, explain a risk score or open security controls. It reads authorized demo data and links to workflows, but cannot execute financial actions. After each answer it asks what to do next and presents clickable follow-up choices; More options opens the remaining menu. The mic uses browser speech recognition; Listen uses browser text-to-speech. Speech availability depends on browser, network, OS and permissions; if unavailable, use text.
9. **Network & investigations:** explore observed customer–recipient relationships, select graph nodes, open linked payment details and update case status.
10. **Simulation Lab:** run one or all six predefined scenarios through the actual risk engine in isolated in-memory databases. Compare expected and actual recommendations, inspect evidence and review saved lab history. The operational payment dashboard is unaffected.
11. **ML Control Center:** run an independent, deterministic synthetic holdout evaluation (360 examples) and inspect precision, recall, accuracy, false positive rate and the confusion matrix. These are model anomaly-detection metrics on generated labels, not fraud-detection accuracy.
12. **Administration:** check fictional payment connector coverage or pause/resume local simulator ingestion; review, search and export audit events; reset the sample dataset and all lab/evaluation history. Reset is destructive for your local demo changes.
13. **Return to welcome:** use the link at the bottom of the navigation. This does not delete saved demo records.

## Development

Backend: Python / FastAPI / SQLite / NumPy / scikit-learn.
Frontend: React / TypeScript / Vite / Lucide / Cytoscape. Carbon theme and responsive layouts.

To edit the frontend, install Node.js 20+ and run these commands in a separate terminal while the backend server runs:

```sh
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173 for hot reload. Rebuild the compiled frontend with `npm run build` before using the backend-served interface. Restart the backend if it was started with no compiled frontend.

## Source layout

```text
FIDERVUE/
├── backend/
│   ├── app/
│   │   ├── api/routes.py
│   │   ├── services/risk.py
│   │   ├── services/transactions.py
│   │   ├── services/lab.py
│   │   ├── auth.py, db.py, main.py, models.py, seed.py
│   ├── tests/test_workflows.py
│   └── requirements.txt
├── frontend/
│   ├── src/components/   # Dialogs, shared UI, global Assistant
│   ├── src/pages/        # Institution and customer workflows
│   ├── src/services/     # API integration
│   ├── src/styles/       # Carbon styling
│   ├── dist/            # Built frontend
│   └── package.json / package-lock.json
├── database/             # Automatically created SQLite database
├── docs/
├── qa/browser_smoke.py
├── run_fidervue.bat
├── run_fidervue.sh
└── README.md
```

## Test and safety boundaries

Run backend workflow tests from the backend directory using the Python environment: `python -m unittest discover -s tests -v`. The optional browser automation requires Playwright; see docs/TEST_REPORT.md.

This is a **local hackathon sandbox**, not production financial software. All customer identities, recipient metadata, transactions, auth events and channels are fictional. Role switching and the fixed confirmation code simulate authorization rather than implement real authentication. Risk scores are indicators, not calibrated fraud probabilities. The model is trained on synthetic data only. No institution APIs, actual account controls, notifications, or real payments are connected. Do not deploy this prototype with real financial data. Batches A–F are implemented within the synthetic hackathon scope. Production identity/authentication, actual financial-institution integrations, operational model governance and real-world model evaluation remain outside this prototype. Post-fraud fund tracing and adaptive fraudster bots are excluded from the locked scope.
