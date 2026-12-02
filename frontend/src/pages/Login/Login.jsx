import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import './Login.css';

/* ── small lotus SVG for card header ── */
function Lotus({ w = 38, h = 32 }) {
  return (
    <svg width={w} height={h} viewBox="0 0 60 50" fill="none" aria-hidden="true">
      <path d="M30 42 C22 32 10 28  8 18 C18 20 26 28 30 42Z" fill="#C69A4B" opacity=".6"/>
      <path d="M30 42 C38 32 50 28 52 18 C42 20 34 28 30 42Z" fill="#C69A4B" opacity=".6"/>
      <path d="M30 42 C20 30 20 14 30 10 C40 14 40 30 30 42Z" fill="#C69A4B" opacity=".78"/>
      <path d="M30 42 C14 36  6 22 14 12 C20 20 24 32 30 42Z" fill="#C69A4B" opacity=".42"/>
      <path d="M30 42 C46 36 54 22 46 12 C40 20 36 32 30 42Z" fill="#C69A4B" opacity=".42"/>
      <circle cx="30" cy="40" r="5" fill="#C69A4B"/>
    </svg>
  );
}

export default function Login() {
  const navigate = useNavigate();
  const [form,       setForm]       = useState({ email: '', password: '', remember: false });
  const [showPass,   setShowPass]   = useState(false);
  const [errors,     setErrors]     = useState({});
  const [loading,    setLoading]    = useState(false);
  const [apiError,   setApiError]   = useState('');
  const [forgotOpen, setForgotOpen] = useState(false);
  const [forgotEmail,setForgotEmail]= useState('');
  const [forgotMsg,  setForgotMsg]  = useState('');

  const validate = () => {
    const e = {};
    if (!form.email.trim()) e.email = 'Email is required.';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = 'Enter a valid email.';
    if (!form.password) e.password = 'Password is required.';
    else if (form.password.length < 6) e.password = 'Minimum 6 characters.';
    return e;
  };

  const handleChange = e => {
    const { name, value, type, checked } = e.target;
    setForm(f => ({ ...f, [name]: type === 'checkbox' ? checked : value }));
    setErrors(er => ({ ...er, [name]: '' }));
    setApiError('');
  };

  const handleSubmit = async e => {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }
    setLoading(true);
    try {
      const res = await fetch(
        `${import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000'}/auth/login`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: form.email, password: form.password }) }
      );
      if (res.status === 501) { setApiError('Backend not yet implemented. Coming soon!'); return; }
      if (!res.ok) { const d = await res.json(); setApiError(d.message || 'Login failed.'); return; }
      const data = await res.json();
      localStorage.setItem('ad_token', data.token || '');
      localStorage.setItem('ad_user',  JSON.stringify(data.user || {}));
      navigate('/dashboard');
    } catch { setApiError('Could not connect to server.'); }
    finally { setLoading(false); }
  };

  const handleForgot = e => {
    e.preventDefault();
    if (!forgotEmail.trim()) { setForgotMsg('Please enter your email.'); return; }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(forgotEmail)) {
      setForgotMsg('Enter a valid email.');
      return;
    }
    setForgotMsg('If this email exists, a reset link will be sent shortly.');
  };

  return (
    <div className="lp-page">
      <div className="lp-frame" aria-hidden="true"/>
      <div className="lp-mandala lp-mandala--top" aria-hidden="true"/>
      <div className="lp-mandala lp-mandala--bottom" aria-hidden="true"/>
      <div className="lp-corner lp-corner--tl" aria-hidden="true"/>
      <div className="lp-corner lp-corner--tr" aria-hidden="true"/>
      <div className="lp-corner lp-corner--bl" aria-hidden="true"/>
      <div className="lp-corner lp-corner--br" aria-hidden="true"/>

      <section className="lp-left" aria-label="Nataraja artwork">
        <img
          src="/images/nataraja-login.jpg"
          alt="Antique bronze Nataraja dancing within an intricate circular aureole"
          className="lp-artwork"
          draggable="false"
        />
        <div className="lp-left-overlay" aria-hidden="true"/>
        <div className="lp-lotus-garden" aria-hidden="true">
          <Lotus w={84} h={70}/>
          <Lotus w={48} h={40}/>
        </div>
      </section>

      <main className="lp-right">
        <div className="lp-card-wrap">
          <div className="lp-card">
            <div className="lp-card-head">
              <div className="lp-brand-row">
                <img
                  className="lp-logo"
                  src="/images/abhinaya-darpanam-logo.png"
                  alt="Abhinaya Darpanam logo"
                />
                <h1 className="lp-brand">Abhinaya Darpanam</h1>
              </div>
              <p  className="lp-tagline">WHERE TRADITION MEETS TECHNOLOGY</p>
            </div>

            <h2 className="lp-welcome">Welcome Back!</h2>
            <p  className="lp-sub">Explore the art of Bharatanatyam.</p>

            {apiError && <p className="lp-api-err" role="alert">{apiError}</p>}

            <form onSubmit={handleSubmit} noValidate className="lp-form">
              <div className={`lp-field ${errors.email ? 'lp-field--err' : ''}`}>
                <span className="lp-fi" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <rect x="2.5" y="4" width="15" height="12" rx="2" stroke="currentColor" strokeWidth="1.7"/>
                    <path d="m3.5 5.5 6.5 5 6.5-5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </span>
                <input id="login-email" type="email" name="email" value={form.email}
                       placeholder="Email Address" autoComplete="email" required
                       onChange={handleChange} aria-label="Email Address"
                       aria-invalid={Boolean(errors.email)}
                       aria-describedby={errors.email ? 'login-email-error' : undefined}/>
                {errors.email && <span className="lp-err-tip">{errors.email}</span>}
                {errors.email && <span className="lp-sr-only" id="login-email-error">{errors.email}</span>}
              </div>

              <div className={`lp-field ${errors.password ? 'lp-field--err' : ''}`}>
                <span className="lp-fi" aria-hidden="true">
                  <svg viewBox="0 0 20 20" fill="none">
                    <rect x="3.5" y="8.5" width="13" height="9" rx="2" stroke="currentColor" strokeWidth="1.7"/>
                    <path d="M6.5 8.5V6a3.5 3.5 0 0 1 7 0v2.5M10 12v2" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"/>
                  </svg>
                </span>
                <input id="login-password" type={showPass ? 'text' : 'password'} name="password" value={form.password}
                       placeholder="Password" autoComplete="current-password" required
                       onChange={handleChange} aria-label="Password"
                       aria-invalid={Boolean(errors.password)}
                       aria-describedby={errors.password ? 'login-password-error' : undefined}/>
                <button type="button" className="lp-eye"
                        onClick={() => setShowPass(v => !v)}
                        aria-label={showPass ? 'Hide password' : 'Show password'}
                        aria-pressed={showPass}>
                  <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
                    {showPass ? (
                      <>
                        <path d="M3 3l14 14M8.6 8.7a2 2 0 0 0 2.7 2.7" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"/>
                        <path d="M6.2 5.2A9.7 9.7 0 0 1 10 4.5c4.2 0 7 3.7 7.8 5.5a9.5 9.5 0 0 1-2.2 3.1M4.3 7.1A10.7 10.7 0 0 0 2.2 10c.8 1.8 3.6 5.5 7.8 5.5 1 0 1.9-.2 2.7-.6" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"/>
                      </>
                    ) : (
                      <>
                        <path d="M2.2 10S5 4.5 10 4.5s7.8 5.5 7.8 5.5-2.8 5.5-7.8 5.5S2.2 10 2.2 10Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round"/>
                        <circle cx="10" cy="10" r="2.2" stroke="currentColor" strokeWidth="1.6"/>
                      </>
                    )}
                  </svg>
                </button>
                {errors.password && <span className="lp-err-tip">{errors.password}</span>}
                {errors.password && <span className="lp-sr-only" id="login-password-error">{errors.password}</span>}
              </div>

              <div className="lp-remforg">
                <label className="lp-remember">
                  <input type="checkbox" name="remember" checked={form.remember}
                         onChange={handleChange}/>
                  <span>Remember Me</span>
                </label>
                <button type="button" className="lp-forgot"
                        onClick={() => { setForgotOpen(true); setForgotMsg(''); }}>
                  Forgot Password?
                </button>
              </div>

              <button type="submit" className="lp-btn" disabled={loading}>
                {loading ? <span className="lp-spinner"/> : 'Login'}
              </button>
            </form>

            <p className="lp-switch">
              New here?{' '}
              <Link to="/register" className="lp-link">Create Account</Link>
            </p>
          </div>
        </div>
      </main>

      <div className="lp-bottom-wave" aria-hidden="true"/>
      {forgotOpen && (
        <div className="lp-modal-bg" onClick={() => setForgotOpen(false)}>
          <div className="lp-modal" onClick={e => e.stopPropagation()}
               role="dialog" aria-modal="true" aria-labelledby="lp-modal-title">
            <button type="button" className="lp-modal-x"
                    onClick={() => setForgotOpen(false)} aria-label="Close dialog">×</button>
            <Lotus w={28} h={24}/>
            <h3 id="lp-modal-title">Reset Password</h3>
            <p>Enter your registered email to receive a reset link.</p>
            <form onSubmit={handleForgot} noValidate className="lp-modal-form">
              <input type="email" value={forgotEmail} autoComplete="email"
                     onChange={e => { setForgotEmail(e.target.value); setForgotMsg(''); }}
                     placeholder="Your email address" aria-label="Your email address"/>
              <button type="submit">Send Reset Link</button>
            </form>
            {forgotMsg && <p className="lp-modal-msg" role="status">{forgotMsg}</p>}
          </div>
        </div>
      )}
    </div>
  );
}
