import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import AuthShell, { AuthField } from "./AuthShell";
import { ErrorMessage } from "../../components/CommonComponents";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState(location.state?.email || "");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await login(email.trim(), password);
      const next = location.state?.from || "/dashboard";
      navigate(next, { replace: true });
    } catch (err) {
      if (err.status === 403) {
        navigate("/verify-otp", { state: { email: email.trim() } });
        return;
      }
      setError(err.message || "Unable to sign in.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell tab="login" title={<>Welcome Back! <span aria-hidden="true">👋</span></>} subtitle="Sign in to continue your journey">
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label" htmlFor="email">Email</label>
          <AuthField icon="mail">
            <input id="email" className="form-control" type="email" placeholder="Enter your email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </AuthField>
        </div>
        <div className="form-group">
          <div className="field-row">
            <label className="form-label" htmlFor="password">Password</label>
            <button type="button" className="link-btn" onClick={() => setError("Password reset isn't available yet. Contact your administrator.")}>Forgot password?</button>
          </div>
          <AuthField icon="lock">
            <input id="password" className="form-control" type="password" placeholder="Enter your password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required />
          </AuthField>
        </div>
        {error && <ErrorMessage message={error} />}
        <button className="btn btn-primary btn-lg btn-block" type="submit" disabled={loading}>
          {loading ? "Signing in..." : "Login"}
        </button>
      </form>
      <div className="auth-or">or continue with</div>
      <div className="social">
        <button type="button" onClick={() => setError("Google sign-in isn't set up yet. Use your email and password.")}>
          <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#FFC107" d="M43.6 20.1H42V20H24v8h11.3A12 12 0 1 1 24 12c3.1 0 5.8 1.2 8 3l5.7-5.7A20 20 0 1 0 44 24c0-1.3-.1-2.6-.4-3.9z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8A12 12 0 0 1 24 12c3.1 0 5.8 1.2 8 3l5.7-5.7A20 20 0 0 0 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2A12 12 0 0 1 12.700 28l-6.500 5C9.500 39.600 16.200 44 24 44z"/><path fill="#1976D2" d="M43.600 20.100H42V20H24v8h11.300a12 12 0 0 1-4.100 5.600l6.200 5.200C37 39.200 44 34 44 24c0-1.300-.1-2.600-.4-3.900z"/></svg>
          Google
        </button>
        <button type="button" onClick={() => setError("GitHub sign-in isn't set up yet. Use your email and password.")}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="#151a3d" aria-hidden="true"><path d="M12 .5a11.5 11.5 0 0 0-3.6 22.4c.6.1.8-.3.8-.6v-2c-3.200.7-3.900-1.500-3.900-1.500-.5-1.300-1.300-1.700-1.300-1.700-1-.7.1-.7.1-.7 1.200.1 1.800 1.200 1.800 1.200 1 1.800 2.700 1.300 3.400 1 .1-.8.4-1.300.7-1.600-2.600-.3-5.300-1.300-5.300-5.700 0-1.300.5-2.300 1.200-3.100-.1-.3-.5-1.500.1-3.100 0 0 1-.3 3.200 1.200a11 11 0 0 1 5.800 0c2.200-1.500 3.200-1.200 3.200-1.200.6 1.600.2 2.800.1 3.100.8.800 1.200 1.800 1.200 3.100 0 4.400-2.700 5.400-5.300 5.700.4.400.8 1.100.8 2.200v3.200c0 .3.2.7.8.6A11.500 11.500 0 0 0 12 .5z"/></svg>
          GitHub
        </button>
      </div>
      <p className="auth-foot">Don't have an account? <Link to="/register">Register</Link></p>
    </AuthShell>
  );
}
