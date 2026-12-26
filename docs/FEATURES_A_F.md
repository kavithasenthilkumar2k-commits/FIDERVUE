# Batches A–F: delivered scope

| Batch | Functionality |
| --- | --- |
| A – Foundation | Local FastAPI API, SQLite persistence, seed dataset, Carbon React shell, responsive institution/customer interfaces, simulated role-scoped API access, linked payment instruments. |
| B – Risk assessment | Rules and trained synthetic Isolation Forest, sender/recipient intelligence, device and authentication context, multi-instrument activity, explainable risk dimensions, unknown-recipient coverage, adaptive verification/review recommendations. |
| C – Monitoring and investigation | Dynamic overview, combined Transaction Monitor and nested Fraud Alerts count, searchable/filterable records, payment evidence and review decisions, customer and recipient directories, cases, observed relationship graph. |
| D – Protection and recovery | Shared analyst/customer workflow, customer consent for analyst proposals, authorized channel-specific restrictions/restorations, audit records, customer verification/dispute, expiring Trusted Activity Mode. |
| E – Customer and smart assistant | Customer overview, transactions, verification and controls, synthetic payment scenario form, always-accessible assistant with text intent routing, review links, listen/read-aloud and browser speech input. |
| F – System evaluation & administration | Fixed scenario laboratory with isolated databases, run history, separate synthetic holdout evaluation and model metrics, mock connector configuration and checks, filtered audit CSV export. |

## Risk logic
Eight dimension scores (0–100 where evidence is available): sender, recipient, transaction, device, authentication, cross-channel, network, ML anomaly. The hybrid overall score retains the maximum serious signal rather than averaging it away. Scoring and response are separate: low signals allow, elevated signals generally require verification, critical signals or possible compromise require review. Numeric thresholds and contributing rules are in backend/app/services/risk.py. The anomaly model alone cannot trigger account restrictions. Missing recipient evidence is shown as unrated, not assumed to be safe or fraudulent. Trusted mode may reduce routine verification only within explicit safeguards.

## Authorization
A review flag is not a fraud finding. No automatic blocking, freezing, restricting or declaring fraud from a risk score. Customer verification and analyst review are separate. The customer's recognition is required before analyst approval of a high-risk payment. Protection proposals must be customer-confirmed before analyst approval, and only specified instruments change state. All authorization is simulated for the hackathon.

## Entry and assistant updates
FIDERVUE opens at a Carbon-themed entry screen. The linking option explains provider-mediated authorization and states that live linkage is unavailable. Explore with sample data opens the institution dashboard. The customer view remains available. The assistant offers contextual follow-up options after each reply with a larger menu when requested.
 
## Deferred / excluded
Live account linking, institution authorization, production authentication, deployment, full regulatory governance, genuine model validation and external banking control are not implemented. No post-fraud money tracing, selective hold allocation, or self-adapting attack bot is included.
