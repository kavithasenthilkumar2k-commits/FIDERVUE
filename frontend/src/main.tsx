import { onAuthStateChanged, signOut } from "firebase/auth";
import { auth } from "./firebase";
import LoginPage from "./pages/LoginPage";

import React from "react";
import ReactDOM from "react-dom/client";

import {
  assessTransfer,
  createOtp,
  dashboard,
  freezeAccount,
  login,
  overrideTransfer,
  reportUnauthorized,
  scenarios,
  verifyOtp,
} from "./api/client";

import type {
  Beneficiary,
  RiskResult,
  Scenario,
  TransactionRequest,
  User,
} from "./types/contracts";

import "./styles.css";


function Icon({ label }: { label: string }) {
  return (
    <span className="icon" aria-hidden="true">
      {label}
    </span>
  );
}


function riskTone(level: string) {
  if (level === "LOW") return "low";
  if (level === "MEDIUM") return "medium";
  if (level === "HIGH") return "high";
  return "critical";
}


function App() {
  const [user, setUser] = React.useState<User | null>(null);
  const [profileOpen, setProfileOpen] = React.useState(false);

  const [beneficiaries, setBeneficiaries] = React.useState<
    Beneficiary[]
  >([]);

  const [demoScenarios, setDemoScenarios] = React.useState<
    Scenario[]
  >([]);

  const [form, setForm] =
    React.useState<TransactionRequest | null>(null);

  const [risk, setRisk] =
    React.useState<RiskResult | null>(null);

  const [otpStatus, setOtpStatus] = React.useState("");
  const [otpCode, setOtpCode] = React.useState("123456");

  const [overrideReason, setOverrideReason] =
    React.useState(
      "Customer confirmed identity at branch desk."
    );

  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState("");

  // Controls whether the simulated Bank Security Center
  // is currently being displayed.
  const [securityCenter, setSecurityCenter] =
    React.useState(false);

  // Represents the REAL account status returned by the backend.
  const [accountFrozen, setAccountFrozen] =
    React.useState(false);

  // ------------------------------------------------------------
  // FIREBASE AUTH STATE
  // ------------------------------------------------------------

  React.useEffect(() => {
    const unsubscribe = onAuthStateChanged(
      auth,
      async (firebaseUser) => {
        if (!firebaseUser) {
          setUser(null);
          setAccountFrozen(false);
          return;
        }

        try {
          setError("");

          const email = firebaseUser.email;

          if (!email) {
            throw new Error(
              "Authenticated Firebase account has no email."
            );
          }

          // Map Firebase account to the existing SENTRY
          // demo account.
          const sentryAuth = await login(email);

          setUser(sentryAuth.user);

          const [dash, scenarioResponse] =
            await Promise.all([
              dashboard(sentryAuth.user.id),
              scenarios(),
            ]);

          setBeneficiaries(dash.beneficiaries);
          setDemoScenarios(
            scenarioResponse.scenarios
          );

          setForm(
            scenarioResponse.scenarios[0].request
          );

          // Load the real account status from SQLite.
          setAccountFrozen(
            dash.user.account_status === "FROZEN"
          );
        } catch (err) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not load SENTRY account"
          );
        }
      }
    );

    return () => unsubscribe();
  }, []);


  // ------------------------------------------------------------
  // LOGOUT
  // ------------------------------------------------------------

  async function handleLogout() {
    try {
      await signOut(auth);

      setUser(null);
      setRisk(null);
      setForm(null);
      setBeneficiaries([]);
      setDemoScenarios([]);
      setOtpStatus("");
      setOtpCode("123456");
      setError("");
      setProfileOpen(false);
      setSecurityCenter(false);
      setAccountFrozen(false);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not log out"
      );
    }
  }


  // ------------------------------------------------------------
  // TRANSACTION ASSESSMENT
  // ------------------------------------------------------------

  async function submitTransfer() {
    if (!form) return;

    setLoading(true);
    setError("");
    setOtpStatus("");

    try {
      const result = await assessTransfer(form);

      setRisk(result);

      // If the backend says the transaction was blocked
      // because the account is frozen, make sure the
      // frontend also reflects that state.
      if (
        result.decision === "BLOCK" &&
        result.explanation
          .toLowerCase()
          .includes("account is frozen")
      ) {
        setAccountFrozen(true);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Transfer assessment failed"
      );
    } finally {
      setLoading(false);
    }
  }


  // ------------------------------------------------------------
  // YES, IT'S ME -> OTP
  // ------------------------------------------------------------

  async function handleYesItsMe() {
    if (!risk) return;

    setError("");
    setOtpStatus("");

    try {
      const challenge = await createOtp(
        risk.transaction_id
      );

      setOtpStatus(challenge.code_hint);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not send OTP"
      );
    }
  }


  // ------------------------------------------------------------
  // VERIFY OTP
  // ------------------------------------------------------------

  async function handleOtp() {
    if (!risk) return;

    setError("");

    try {
      const response = await verifyOtp(
        risk.transaction_id,
        otpCode
      );

      setOtpStatus(response.message);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "OTP verification failed"
      );
    }
  }


  // ------------------------------------------------------------
  // USER REPORTS UNAUTHORIZED TRANSACTION
  // ------------------------------------------------------------

  async function handleNotMe() {
    if (!risk) return;

    setError("");
    setOtpStatus("");

    try {
      await reportUnauthorized(
        risk.transaction_id
      );

      // The backend has now permanently marked this
      // transaction as BLOCKED.
      //
      // Now redirect the user to the simulated
      // bank security center.
      setSecurityCenter(true);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not report unauthorized transaction"
      );
    }
  }


  // ------------------------------------------------------------
  // FREEZE ACCOUNT
  // ------------------------------------------------------------

  async function handleFreezeAccount() {
    if (!user) return;

    setError("");

    try {
      const response = await freezeAccount(
        user.id
      );

      if (response.frozen) {
        // The backend has now persisted:
        //
        // account_status = FROZEN
        //
        setAccountFrozen(true);

        // Return from the simulated bank security
        // center to SENTRY.
        setSecurityCenter(false);

        setRisk(null);
        setOtpStatus("");
        setOtpCode("123456");

        // Update the local user object too.
        setUser((currentUser) =>
          currentUser
            ? {
                ...currentUser,
                account_status: "FROZEN",
              }
            : currentUser
        );
      } else {
        setError(
          response.message ||
            "Account could not be frozen."
        );
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not freeze account"
      );
    }
  }


  // ------------------------------------------------------------
  // MANUAL OVERRIDE
  // ------------------------------------------------------------

  async function handleOverride() {
    if (!risk) return;

    try {
      const response = await overrideTransfer(
        risk.transaction_id,
        overrideReason
      );

      setOtpStatus(response.message);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not record override"
      );
    }
  }


  // ------------------------------------------------------------
  // LOAD DEMO SCENARIO
  // ------------------------------------------------------------

  function loadScenario(
    scenario: Scenario
  ) {
    setForm(scenario.request);
    setRisk(null);
    setOtpStatus("");
    setOtpCode("123456");
    setError("");
  }


  const selectedBeneficiary =
    beneficiaries.find(
      (beneficiary) =>
        beneficiary.id ===
        form?.beneficiary_id
    );


  // ------------------------------------------------------------
  // BANK SECURITY CENTER
  // ------------------------------------------------------------

  if (securityCenter) {
    return (
      <main className="login-page">
        <section className="login-card">

          <div className="login-brand">
            <div className="login-logo">
              🏦
            </div>

            <div>
              <h1>Bank Security Center</h1>
              <p>
                Secure account protection
              </p>
            </div>
          </div>


          <div className="login-heading">
            <h2>
              Suspicious transaction stopped
            </h2>

            <p>
              You reported this transaction as
              unauthorized. SENTRY has stopped the
              transaction and redirected you to your
              bank's security center.
            </p>
          </div>


          <div className="action-box">
            <Icon label="!" />

            <div>
              <strong>
                Transaction blocked
              </strong>

              <p>
                No funds have been transferred.
                Your bank recommends freezing the
                account if you believe your
                credentials may be compromised.
              </p>


              <button
                className="primary"
                type="button"
                onClick={handleFreezeAccount}
              >
                🔒 Freeze Account
              </button>

            </div>
          </div>


          <button
            className="secondary"
            type="button"
            onClick={() => {
              setSecurityCenter(false);
              setRisk(null);
              setOtpStatus("");
              setOtpCode("123456");
            }}
          >
            ← Return to SENTRY
          </button>


          {error && (
            <p className="error">
              {error}
            </p>
          )}


          <footer className="login-footer">
            Simulated Bank Security Environment
          </footer>

        </section>
      </main>
    );
  }


  // ------------------------------------------------------------
  // LOGIN PAGE
  // ------------------------------------------------------------

  if (!user) {
    return (
      <LoginPage
        onLogin={() => {
          // Firebase's onAuthStateChanged listener
          // loads the SENTRY dashboard.
        }}
      />
    );
  }


  // ------------------------------------------------------------
  // MAIN SENTRY DASHBOARD
  // ------------------------------------------------------------

  return (
    <main className="shell">

      <header className="topbar">

        <div className="brand">
          <Icon label="S" />

          <div>
            <strong>
              SENTRY Demo Bank
            </strong>

            <span>
              Simulated fraud-risk prototype
            </span>
          </div>
        </div>


        <div className="profile-menu">

          <button
            className="profile"
            type="button"
            onClick={() =>
              setProfileOpen(
                (value) => !value
              )
            }
          >
            <Icon label="U" />
            <span>
              {user.name}
            </span>
          </button>


          {profileOpen && (
            <div className="profile-dropdown">

              <strong>
                {user.name}
              </strong>

              <span>
                {user.email}
              </span>

              <hr />


              <button
                type="button"
                onClick={handleLogout}
              >
                Logout
              </button>


              <button
                type="button"
                className="danger"
                onClick={() => {
                  setProfileOpen(false);

                  setError(
                    "Account deletion will be added after the core security flow."
                  );
                }}
              >
                Delete SENTRY Account
              </button>

            </div>
          )}

        </div>

      </header>


      {/* ----------------------------------------------------
          FROZEN ACCOUNT BANNER
      ----------------------------------------------------- */}

      {accountFrozen && (
        <div
          style={{
            background: "#fff4e5",
            borderBottom:
              "1px solid #f0c36a",
            padding: "14px 28px",
            color: "#7a4b00",
          }}
        >
          <strong>
            🔒 ACCOUNT FROZEN
          </strong>

          <span
            style={{
              marginLeft: "12px",
            }}
          >
            Outgoing transactions are disabled
            because an unauthorized transaction
            was reported.
          </span>
        </div>
      )}


      <section className="workspace">

        {/* ------------------------------------------------
            SIDEBAR
        ------------------------------------------------- */}

        <aside className="sidebar">

          <h2>
            Demo scenarios
          </h2>


          {demoScenarios.map(
            (scenario) => (
              <button
                className={
                  form &&
                  scenario.request
                    .beneficiary_id ===
                    form.beneficiary_id &&
                  scenario.request.amount ===
                    form.amount
                    ? "scenario active"
                    : "scenario"
                }
                key={scenario.id}
                onClick={() =>
                  loadScenario(
                    scenario
                  )
                }
                type="button"
              >
                <strong>
                  {scenario.name}
                </strong>

                <span>
                  {scenario.description}
                </span>
              </button>
            )
          )}

        </aside>


        {/* ------------------------------------------------
            TRANSFER
        ------------------------------------------------- */}

        <section className="transfer">

          <div className="section-title">
            <Icon label="T" />

            <h1>
              Transfer review
            </h1>
          </div>


          {form && (
            <div className="form-grid">

              <label>
                Beneficiary

                <select
                  value={
                    form.beneficiary_id
                  }
                  onChange={(event) =>
                    setForm({
                      ...form,
                      beneficiary_id:
                        event.target.value,
                    })
                  }
                >
                  {beneficiaries.map(
                    (beneficiary) => (
                      <option
                        key={
                          beneficiary.id
                        }
                        value={
                          beneficiary.id
                        }
                      >
                        {beneficiary.name} -{" "}
                        {beneficiary.bank}
                      </option>
                    )
                  )}
                </select>
              </label>


              <label>
                Amount

                <input
                  min="1"
                  type="number"
                  value={form.amount}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      amount: Number(
                        event.target.value
                      ),
                    })
                  }
                />
              </label>


              <label>
                Channel

                <select
                  value={form.channel}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      channel:
                        event.target
                          .value as TransactionRequest["channel"],
                    })
                  }
                >
                  <option value="imps">
                    IMPS
                  </option>

                  <option value="upi">
                    UPI
                  </option>

                  <option value="neft">
                    NEFT
                  </option>

                  <option value="card">
                    Card
                  </option>
                </select>
              </label>


              <label>
                Device

                <input
                  value={
                    form.device_id
                  }
                  onChange={(event) =>
                    setForm({
                      ...form,
                      device_id:
                        event.target.value,
                    })
                  }
                />
              </label>


              <label>
                City

                <input
                  value={
                    form.ip_city
                  }
                  onChange={(event) =>
                    setForm({
                      ...form,
                      ip_city:
                        event.target.value,
                    })
                  }
                />
              </label>


              <label>
                Hour

                <input
                  max="23"
                  min="0"
                  type="number"
                  value={
                    form.hour_of_day
                  }
                  onChange={(event) =>
                    setForm({
                      ...form,
                      hour_of_day:
                        Number(
                          event.target.value
                        ),
                    })
                  }
                />
              </label>


              <label className="wide">
                Note

                <input
                  value={form.note}
                  onChange={(event) =>
                    setForm({
                      ...form,
                      note:
                        event.target.value,
                    })
                  }
                />
              </label>

            </div>
          )}


          <div className="beneficiary-strip">

            <span>
              {selectedBeneficiary
                ?.account_hint ??
                "No account selected"}
            </span>

            <span>
              {selectedBeneficiary
                ?.risk_tag.replace(
                  "_",
                  " "
                ) ?? ""}
            </span>

            <span>
              No real banking rails connected
            </span>

          </div>


          <button
            className="primary"
            disabled={
              loading || !form
            }
            onClick={
              submitTransfer
            }
            type="button"
          >
            <Icon label="R" />

            {loading
              ? "Assessing"
              : "Assess transfer"}
          </button>


          {error && (
            <p className="error">
              {error}
            </p>
          )}

        </section>


        {/* ------------------------------------------------
            RISK RESULT
        ------------------------------------------------- */}

        <section className="result">

          {!risk && (
            <div className="empty-state">

              <Icon label="!" />

              <h2>
                {accountFrozen
                  ? "Account frozen"
                  : "Risk decision appears here"}
              </h2>

              <p>
                {accountFrozen
                  ? "Outgoing transactions are blocked until the account is unfrozen by the bank."
                  : "Pick a scenario or edit the transfer, then assess it."}
              </p>

            </div>
          )}


          {risk && (
            <>

              <div
                className={`score-panel ${riskTone(
                  risk.level
                )}`}
              >

                <div>

                  <span className="eyebrow">
                    Decision
                  </span>

                  <h2>
                    {risk.decision.replace(
                      /_/g,
                      " "
                    )}
                  </h2>

                  <p>
                    {risk.explanation}
                  </p>

                </div>


                <div className="score">
                  {risk.score}
                </div>

              </div>


              <div className="signals">

                {risk.engine_signals.map(
                  (signal) => (
                    <div
                      className="signal"
                      key={signal.name}
                    >

                      <div>
                        <strong>
                          {signal.name}
                        </strong>

                        <span>
                          {signal.score}/100
                        </span>
                      </div>


                      <progress
                        value={
                          signal.score
                        }
                        max="100"
                      />


                      <p>
                        {
                          signal
                            .reasons[0]
                        }
                      </p>

                    </div>
                  )
                )}

              </div>


              {/* ----------------------------------------
                  YES / NO SECURITY DECISION
              ----------------------------------------- */}

              {risk.otp_required && (
                <div className="action-box">

                  <Icon label="!" />

                  <div>

                    <strong>
                      Was this transfer initiated by you?
                    </strong>

                    <p>
                      SENTRY detected unusual activity
                      around this transaction.
                    </p>


                    <div className="inline-action">

                      {/* YES */}

                      <button
                        className="primary"
                        type="button"
                        onClick={
                          handleYesItsMe
                        }
                      >
                        Yes, it's me
                      </button>


                      {/* NO */}

                      <button
                        className="secondary"
                        type="button"
                        onClick={
                          handleNotMe
                        }
                      >
                        No, it's not me
                      </button>

                    </div>


                    {/* OTP */}

                    {otpStatus && (
                      <div className="otp-section">

                        <strong>
                          Verify it's really you
                        </strong>


                        <p>
                          A one-time password has
                          been sent to Rahul's
                          registered mobile number
                          ending in ••42.
                        </p>


                        <input
                          value={
                            otpCode
                          }
                          onChange={(
                            event
                          ) =>
                            setOtpCode(
                              event.target
                                .value
                            )
                          }
                          placeholder="Enter OTP"
                          inputMode="numeric"
                          maxLength={6}
                        />


                        <button
                          className="primary"
                          type="button"
                          onClick={
                            handleOtp
                          }
                        >
                          Verify OTP
                        </button>


                        <p>
                          {otpStatus}
                        </p>

                      </div>
                    )}

                  </div>

                </div>
              )}


              {/* ----------------------------------------
                  MANUAL REVIEW
              ----------------------------------------- */}

              {(risk.decision ===
                "HOLD_FOR_REVIEW" ||
                risk.decision ===
                  "BLOCK") && (
                <div className="action-box">

                  <Icon label="!" />

                  <div>

                    <strong>
                      Manual review
                    </strong>


                    <p>
                      {otpStatus ||
                        "Simulated bank officer can record an override for demo purposes."}
                    </p>


                    <textarea
                      value={
                        overrideReason
                      }
                      onChange={(
                        event
                      ) =>
                        setOverrideReason(
                          event.target
                            .value
                        )
                      }
                    />


                    <button
                      className="secondary"
                      onClick={
                        handleOverride
                      }
                      type="button"
                    >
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


ReactDOM.createRoot(
  document.getElementById("root")!
).render(<App />);