import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ErrorNote } from "../components/ErrorNote";
import { Icon } from "../components/Icon";
import { LanguageSwitch, useT } from "../i18n";

export function LoginPage() {
  const { user, login } = useAuth();
  const t = useT();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to={from} replace />;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(username.trim(), password);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <section className="login-hero">
        <span className="brand-mark lg"><Icon name="cabinet" size={28} /></span>
        <h1>{t("app.name")}</h1>
        <p>{t("login.hero")}</p>
        <ul>
          <li><Icon name="sparkle" /> {t("login.f1")}</li>
          <li><Icon name="cabinet" /> {t("login.f2")}</li>
          <li><Icon name="usb" /> {t("login.f3")}</li>
        </ul>
      </section>
      <form className="login-form" onSubmit={onSubmit}>
        <div className="row between"><h2>{t("login.title")}</h2><LanguageSwitch /></div>
        <p className="hint">{t("login.hint")}</p>
        <label>{t("login.username")}
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required autoFocus />
        </label>
        <label>{t("login.password")}
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </label>
        <ErrorNote error={error} />
        <button className="btn primary block" disabled={busy}>{t(busy ? "login.submitting" : "login.submit")}</button>
      </form>
    </div>
  );
}
