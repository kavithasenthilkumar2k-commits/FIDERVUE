import React from "react";
import { signInWithEmailAndPassword } from "firebase/auth";
import { auth } from "../firebase";

type LoginPageProps = {
  onLogin: (firebaseUser: {
    uid: string;
    email: string | null;
    displayName: string | null;
  }) => void;
};

export default function LoginPage({ onLogin }: LoginPageProps) {
  const [email, setEmail] = React.useState("rahul@sentry.demo");
  const [password, setPassword] = React.useState("Sentry@123");
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState("");

  async function handleLogin(event: React.FormEvent) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      const result = await signInWithEmailAndPassword(
        auth,
        email,
        password
      );

      onLogin({
        uid: result.user.uid,
        email: result.user.email,
        displayName: result.user.displayName,
      });
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to sign in. Please check your credentials."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-brand">
          <div className="login-logo">S</div>

          <div>
            <h1>SENTRY</h1>
            <p>Pre-Commitment Risk Intelligence</p>
          </div>
        </div>

        <div className="login-heading">
          <h2>Welcome back</h2>
          <p>Sign in to monitor your financial activity.</p>
        </div>

        <form onSubmit={handleLogin} className="login-form">
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              required
            />
          </label>

          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Enter your password"
              required
            />
          </label>

          {error && <p className="error">{error}</p>}

          <button
            className="primary login-button"
            type="submit"
            disabled={loading}
          >
            {loading ? "Signing in..." : "Login"}
          </button>
        </form>

        <div className="demo-login">
          <span>Hackathon Demo</span>
          <p>Rahul's demo account is pre-filled.</p>
        </div>

        <footer className="login-footer">
          SENTRY Demo Environment · Synthetic Financial Data
        </footer>
      </section>
    </main>
  );
}