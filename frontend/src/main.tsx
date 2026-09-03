import { onAuthStateChanged, signOut } from "firebase/auth";
import { auth } from "./firebase";
import LoginPage from "./pages/LoginPage";

import React from "react";
import ReactDOM from "react-dom/client";

import {
  assessTransfer,
  createOtp,
  dashboard,
  login,
  overrideTransfer,
  scenarios,
  verifyOtp,
} from "./api/client";
import type { Beneficiary, RiskResult, Scenario, TransactionRequest, User } from "./types/contracts";
import "./styles.css";



function Icon({ label }: { label: string }) {
  return <span className="icon" aria-hidden="true">{label}</span>;
}

function riskTone(level: string) {
  if (level === "LOW") return "low";
  if (level === "MEDIUM") return "medium";
  if (level === "HIGH") return "high";
  return "critical";
}

function App() {
  const [user, setUser] = React.useState<User | null>(null);
  const [beneficiaries, setBeneficiaries] = React.useState<Beneficiary[]>([]);
  const [demoScenarios, setDemoScenarios] = React.useState<Scenario[]>([]);
  const [form, setForm] = React.useState<TransactionRequest | null>(null);
  const [risk, setRisk] = React.useState<RiskResult | null>(null);
  const [otpStatus, setOtpStatus] = React.useState("");
  const [otpCode, setOtpCode] = React.useState("123456");
  const [overrideReason, setOverrideReason] = React.useState("Customer confirmed identity at branch desk.");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState("");

  React.useEffect(() => {
  const unsubscribe = onAuthStateChanged(auth, async (firebaseUser) => {
    if (!firebaseUser) {
      setUser(null);
      return;
    }

    try {
      setError("");

      const email = firebaseUser.email;

      if (!email) {
        throw new Error("Authenticated Firebase account has no email.");
      }

      const sentryAuth = await login(email);

      setUser(sentryAuth.user);

      const [dash, scenarioResponse] = await Promise.all([
        dashboard(sentryAuth.user.id),
        scenarios(),
      ]);

      setBeneficiaries(dash.beneficiaries);
      setDemoScenarios(scenarioResponse.scenarios);
      setForm(scenarioResponse.scenarios[0].request);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load SENTRY account"
      );
    }
  });
  if (!user) {
  return (
    <LoginPage
      onLogin={() => {
        // Firebase auth state listener will load the SENTRY dashboard.
      }}
    />
  );
  }
  async function handleLogout() {
  try {
    await signOut(auth);

    setUser(null);
    setRisk(null);
    setForm(null);
    setBeneficiaries([]);
    setDemoScenarios([]);
    setOtpStatus("");
    setError("");
  } catch (err) {
    setError(
      err instanceof Error ? err.message : "Could not log out"
    );
  }
  }
  return () => unsubscribe();
}, []);

  async function submitTransfer() {
    if (!form) return;
    setLoading(true);
    setError("");
    setOtpStatus("");
    try {
      const result = await assessTransfer(form);
      setRisk(result);
      if (result.otp_required) {
        const challenge = await createOtp(result.transaction_id);
        setOtpStatus(challenge.code_hint);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Transfer assessment failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleOtp() {
    if (!risk) return;
    const response = await verifyOtp(risk.transaction_id, otpCode);
    setOtpStatus(response.message);
  }

  async function handleOverride() {
    if (!risk) return;
    const response = await overrideTransfer(risk.transaction_id, overrideReason);
    setOtpStatus(response.message);
  }

  function loadScenario(scenario: Scenario) {
    setForm(scenario.request);
    setRisk(null);
    setOtpStatus("");
    setError("");
  }

  const selectedBeneficiary = beneficiaries.find((beneficiary) => beneficiary.id === form?.beneficiary_id);

  return (
    <main className="shell">
      <header className="topbar">
        <div className="brand">
          <Icon label="S" />
          <div>
            <strong>SENTRY Demo Bank</strong>
            <span>Simulated fraud-risk prototype</span>
          </div>
        </div>
        <div className="profile-menu">
  <button
    className="profile"
    type="button"
    onClick={() => setProfileOpen((value) => !value)}
  >
    <Icon label="U" />
    <span>{user?.name ?? "Loading"}</span>
  </button>

  {profileOpen && (
    <div className="profile-dropdown">
      <strong>{user?.name}</strong>
      <span>{user?.email}</span>

      <hr />

      <button type="button" onClick={handleLogout}>
        Logout
      </button>

      <button type="button" className="danger">
        Delete SENTRY Account
      </button>
    </div>
  )}
</div>
      </header>

      <section className="workspace">
        <aside className="sidebar">
          <h2>Demo scenarios</h2>
          {demoScenarios.map((scenario) => (
            <button
              className={form && scenario.request.beneficiary_id === form.beneficiary_id && scenario.request.amount === form.amount ? "scenario active" : "scenario"}
              key={scenario.id}
              onClick={() => loadScenario(scenario)}
              type="button"
            >
              <strong>{scenario.name}</strong>
              <span>{scenario.description}</span>
            </button>
          ))}
        </aside>

        <section className="transfer">
          <div className="section-title">
            <Icon label="T" />
            <h1>Transfer review</h1>
          </div>

          {form && (
            <div className="form-grid">
              <label>
                Beneficiary
                <select
                  value={form.beneficiary_id}
                  onChange={(event) => setForm({ ...form, beneficiary_id: event.target.value })}
                >
                  {beneficiaries.map((beneficiary) => (
                    <option key={beneficiary.id} value={beneficiary.id}>
                      {beneficiary.name} - {beneficiary.bank}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Amount
                <input
                  min="1"
                  type="number"
                  value={form.amount}
                  onChange={(event) => setForm({ ...form, amount: Number(event.target.value) })}
                />
              </label>
              <label>
                Channel
                <select value={form.channel} onChange={(event) => setForm({ ...form, channel: event.target.value as TransactionRequest["channel"] })}>
                  <option value="imps">IMPS</option>
                  <option value="upi">UPI</option>
                  <option value="neft">NEFT</option>
                  <option value="card">Card</option>
                </select>
              </label>
              <label>
                Device
                <input value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} />
              </label>
              <label>
                City
                <input value={form.ip_city} onChange={(event) => setForm({ ...form, ip_city: event.target.value })} />
              </label>
              <label>
                Hour
                <input
                  max="23"
                  min="0"
                  type="number"
                  value={form.hour_of_day}
                  onChange={(event) => setForm({ ...form, hour_of_day: Number(event.target.value) })}
                />
              </label>
              <label className="wide">
                Note
                <input value={form.note} onChange={(event) => setForm({ ...form, note: event.target.value })} />
              </label>
            </div>
          )}

          <div className="beneficiary-strip">
            <span>{selectedBeneficiary?.account_hint ?? "No account selected"}</span>
            <span>{selectedBeneficiary?.risk_tag.replace("_", " ") ?? ""}</span>
            <span>No real banking rails connected</span>
          </div>

          <button className="primary" disabled={loading || !form} onClick={submitTransfer} type="button">
            <Icon label="R" />
            {loading ? "Assessing" : "Assess transfer"}
          </button>
          {error && <p className="error">{error}</p>}
        </section>

        <section className="result">
          {!risk && (
            <div className="empty-state">
              <Icon label="!" />
              <h2>Risk decision appears here</h2>
              <p>Pick a scenario or edit the transfer, then assess it.</p>
            </div>
          )}

          {risk && (
            <>
              <div className={`score-panel ${riskTone(risk.level)}`}>
                <div>
                  <span className="eyebrow">Decision</span>
                  <h2>{risk.decision.replace(/_/g, " ")}</h2>
                  <p>{risk.explanation}</p>
                </div>
                <div className="score">{risk.score}</div>
              </div>

              <div className="signals">
                {risk.engine_signals.map((signal) => (
                  <div className="signal" key={signal.name}>
                    <div>
                      <strong>{signal.name}</strong>
                      <span>{signal.score}/100</span>
                    </div>
                    <progress value={signal.score} max="100" />
                    <p>{signal.reasons[0]}</p>
                  </div>
                ))}
              </div>

              {risk.otp_required && (
  <div className="action-box">
    <Icon label="!" />

    <div>
      <strong>Was this transfer initiated by you?</strong>

      <p>
        SENTRY detected unusual activity around this transaction.
      </p>

      <div className="inline-action">
        <button
          className="primary"
          type="button"
          onClick={async () => {
            try {
              const challenge = await createOtp(risk.transaction_id);
              setOtpStatus(challenge.code_hint);
            } catch (err) {
              setError(
                err instanceof Error
                  ? err.message
                  : "Could not send OTP"
              );
            }
          }}
        >
          Yes, it's me
        </button>

        <button
          className="secondary"
          type="button"
          onClick={() => setFrozen(true)}
        >
          No, it's not me
        </button>
      </div>

      {otpStatus && (
        <div className="otp-section">
          <strong>OTP verification</strong>

          <p>
            OTP sent to your registered mobile number.
          </p>

          <input
            value={otpCode}
            onChange={(event) => setOtpCode(event.target.value)}
            placeholder="Enter OTP"
          />

          <button
            className="primary"
            type="button"
            onClick={handleOtp}
          >
            Verify OTP
          </button>

          <p>{otpStatus}</p>
        </div>
      )}
    </div>
  </div>
)}

              {(risk.decision === "HOLD_FOR_REVIEW" || risk.decision === "BLOCK") && (
                <div className="action-box">
                  <Icon label="!" />
                  <div>
                    <strong>Manual review</strong>
                    <p>{otpStatus || "Simulated bank officer can record an override for demo purposes."}</p>
                    <textarea value={overrideReason} onChange={(event) => setOverrideReason(event.target.value)} />
                    <button className="secondary" onClick={handleOverride} type="button">
                      <Icon label="O" />
                      Record override
                    </button>
                  </div>
                </div>
              )}
            </>
          )}
        </section>
      </section>
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(<App />);
