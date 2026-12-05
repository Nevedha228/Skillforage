import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import AuthShell, { AuthField } from "./AuthShell";
import { ErrorMessage } from "../../components/CommonComponents";
import { DEGREES, BRANCHES } from "../../constants/academic";


export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    year: "1",
    degree: "B.Tech.",
    branch: "Computer Science",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function update(e) {
    setForm({ ...form, [e.target.name]: e.target.value });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    if (form.password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setLoading(true);
    try {
      await register({
        ...form,
        year: Number(form.year),
        email: form.email.trim(),
      });
      navigate("/verify-otp", { state: { email: form.email.trim() } });
    } catch (err) {
      setError(err.message || "Unable to register.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell tab="register" title="Create your account" subtitle="Verify your email with a 6-digit code (shown in the backend console if SMTP is unset).">
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label">Username</label>
          <AuthField icon="user"><input className="form-control" name="username" placeholder="Your name" value={form.username} onChange={update} minLength={2} required /></AuthField>
        </div>
        <div className="form-group">
          <label className="form-label">Email</label>
          <AuthField icon="mail"><input className="form-control" type="email" name="email" placeholder="you@college.edu" value={form.email} onChange={update} required /></AuthField>
        </div>
        <div className="form-group">
          <label className="form-label">Password</label>
          <AuthField icon="lock"><input className="form-control" type="password" name="password" placeholder="At least 8 characters" value={form.password} onChange={update} minLength={8} required /></AuthField>
        </div>
        <div className="form-2col">
          <div className="form-group">
            <label className="form-label">Year of study</label>
            <select className="form-select" name="year" value={form.year} onChange={update} style={{ height: 46 }}>
              <option value="1">Year 1</option><option value="2">Year 2</option><option value="3">Year 3</option><option value="4">Year 4</option>
            </select>
          </div>
          <div className="form-group">
            <label className="form-label">Degree</label>
            <select className="form-select" name="degree" value={form.degree} onChange={update} style={{ height: 46 }}>
              {DEGREES.map((d) => <option key={d}>{d}</option>)}
            </select>
          </div>
        </div>
        <div className="form-group">
          <label className="form-label">Branch</label>
          <select className="form-select" name="branch" value={form.branch} onChange={update} style={{ height: 46 }}>
            {BRANCHES.map((d) => <option key={d}>{d}</option>)}
          </select>
        </div>
        {error && <ErrorMessage message={error} />}
        <button className="btn btn-primary btn-lg btn-block" type="submit" disabled={loading}>
          {loading ? "Sending code..." : "Continue to verification"}
        </button>
      </form>
      <p className="auth-foot">Already registered? <Link to="/login">Login</Link></p>
    </AuthShell>
  );
}
