import { useState, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import loginBg from '../../assets/images/login-bg.jpg';
import './Login.css';

/* ─── SVG: Envelope icon ─── */
function IconEnvelope() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true">
      <rect x="2" y="4" width="20" height="16" rx="2"/>
      <polyline points="2,4 12,13 22,4"/>
    </svg>
  );
}

/* ─── SVG: Lock icon ─── */
function IconLock() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true">
      <rect x="3" y="11" width="18" height="11" rx="2"/>
      <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
    </svg>
  );
}

/* ─── SVG: Eye open ─── */
function IconEyeOpen() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
      <circle cx="12" cy="12" r="3"/>
    </svg>
  );
}

/* ─── SVG: Eye closed ─── */
function IconEyeClosed() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"
      strokeLinejoin="round" aria-hidden="true">
      <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8
               a18.45 18.45 0 0 1 5.06-5.94"/>
      <path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8
               a18.5 18.5 0 0 1-2.16 3.19"/>
      <line x1="1" y1="1" x2="23" y2="23"/>
    </svg>
  );
}

/* ─── Validation helpers ─── */
function validateEmail(v) {
  if (!v.trim()) return 'Email address is required.';
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) return 'Enter a valid email address.';
  return '';
}
function validatePassword(v) {
  if (!v) return 'Password is required.';
  if (v.length < 6) return 'Password must be at least 6 characters.';
  return '';
}

/* ─── Forgot-Password Modal ─── */
function ForgotPasswordModal({ onClose }) {
  const [fpEmail, setFpEmail]   = useState('');
  const [fpError, setFpError]   = useState('');
  const [fpStatus, setFpStatus] = useState('idle');

  async function handleSubmit(e) {
    e.preventDefault();
    const err = validateEmail(fpEmail);
    if (err) { setFpError(err); return; }
    setFpError('');
    setFpStatus('loading');
    await new Promise(r => setTimeout(r, 1000));
    setFpStatus('sent');
  }

  return (
    <div
      className="login-modal-overlay"
      role="dialog"
      aria-modal="true"
      aria-label="Forgot Password"
      onClick={e => e.target === e.currentTarget && onClose()}
    >
      <div className="login-modal">
        <h3>🔑 Forgot Password?</h3>

        {fpStatus === 'sent' ? (
          <>
            <div className="login-toast success" style={{ marginBottom: 12 }}>
              <span className="login-toast-icon">✅</span>
              <span>
                A reset link would be sent to <strong>{fpEmail}</strong>.
                <br />
                <em style={{ fontSize: '10.5px', opacity: 0.8 }}>
                  (Backend email service not yet configured — UI placeholder.)
                </em>
              </span>
            </div>
            <div className="login-modal-actions">
              <button className="login-modal-submit" onClick={onClose}>Close</button>
            </div>
          </>
        ) : (
          <form onSubmit={handleSubmit} noValidate>
            <p>Enter your registered email and we'll send you a reset link.</p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div
                className={`login-input-row${fpError ? ' error' : ''}`}
                style={{ marginBottom: 0 }}
              >
                <span className="login-field-icon"><IconEnvelope /></span>
                <input
                  id="fp-email"
                  type="email"
                  className="login-input"
                  value={fpEmail}
                  onChange={e => { setFpEmail(e.target.value); setFpError(''); }}
                  placeholder="your@email.com"
                  autoFocus
                />
              </div>
              {fpError && <span className="login-error-msg">⚠ {fpError}</span>}
            </div>
            <div className="login-modal-actions">
              <button type="button" className="login-modal-cancel" onClick={onClose}>
                Cancel
              </button>
              <button
                type="submit"
                className="login-modal-submit"
                disabled={fpStatus === 'loading'}
              >
                {fpStatus === 'loading'
                  ? <span style={{ display:'flex', alignItems:'center', gap:6 }}>
                      <span className="login-spinner"/> Sending…
                    </span>
                  : 'Send Reset Link'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

/* ═══════════════════════════════════════════════════
   Main Login Page
═══════════════════════════════════════════════════ */
export default function Login() {
  const navigate = useNavigate();

  /* form state */
  const [email, setEmail]           = useState('');
  const [password, setPassword]     = useState('');
  const [showPwd, setShowPwd]       = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  /* validation */
  const [emailErr, setEmailErr] = useState('');
  const [pwdErr,   setPwdErr]   = useState('');

  /* UI state */
  const [loading,     setLoading]     = useState(false);
  const [toast,       setToast]       = useState(null);
  const [showFpModal, setShowFpModal] = useState(false);

  /* blur-time validation */
  const handleEmailBlur = () => setEmailErr(validateEmail(email));
  const handlePwdBlur   = () => setPwdErr(validatePassword(password));

  /* form submit */
  const handleSubmit = useCallback(async (e) => {
    e.preventDefault();
    const eErr = validateEmail(email);
    const pErr = validatePassword(password);
    setEmailErr(eErr);
    setPwdErr(pErr);
    if (eErr || pErr) return;

    setLoading(true);
    setToast(null);

    try {
      const { authService } = await import('../../services/authService');
      await authService.login(email, password);
      setToast({ type: 'success', msg: 'Login successful! Redirecting…' });
      setTimeout(() => navigate('/dashboard'), 1200);
    } catch (err) {
      const status = err?.status;
      let msg = err?.message || 'Login failed. Please try again.';

      if (status === 501) {
        msg = 'Backend authentication is not yet implemented. The form and API layer are ready for integration.';
      } else if (status === 401) {
        msg = 'Invalid email or password. Please try again.';
      } else if (status === 404) {
        msg = 'No account found with this email address.';
      } else if (!navigator.onLine) {
        msg = 'No internet connection. Please check your network.';
      }
      setToast({ type: 'error', msg });
    } finally {
      setLoading(false);
    }
  }, [email, password, navigate]);

  return (
    <>
      <div className="login-page" aria-label="Login page">

        {/* ── Real photo background ── */}
        <div
          className="login-bg"
          aria-hidden="true"
          style={{
            backgroundImage: `url(${loginBg})`,
            backgroundSize: 'cover',
            backgroundPosition: 'center center',
            backgroundRepeat: 'no-repeat',
          }}
        />

        {/* ── Centred login card ── */}
        <div className="login-card-wrapper">
          <main className="login-card" role="main">

            {/* ── BRANDING ── */}
            <span className="login-lotus-top" role="img" aria-label="Lotus">🪷</span>

            <div className="login-brand-name">Abhinaya Darpanam</div>
            <div className="login-tagline">WHERE TRADITION MEETS TECHNOLOGY</div>
            <span className="login-ornament" aria-hidden="true">❖</span>

            <div className="login-hairline" aria-hidden="true" />

            {/* ── HEADINGS ── */}
            <div className="login-heading">
              <h2>Welcome Back</h2>
              <p>Continue your dance journey</p>
            </div>

            {/* ── TOAST ── */}
            {toast && (
              <div
                className={`login-toast ${toast.type}`}
                role={toast.type === 'error' ? 'alert' : 'status'}
                aria-live="polite"
                style={{ marginBottom: 10 }}
              >
                <span className="login-toast-icon">
                  {toast.type === 'success' ? '✅' : '⚠️'}
                </span>
                <span>{toast.msg}</span>
              </div>
            )}

            {/* ── FORM ── */}
            <form
              className="login-form"
              onSubmit={handleSubmit}
              noValidate
              aria-label="Login form"
            >
              {/* Email */}
              <div>
                <div className={`login-input-row${emailErr ? ' error' : ''}`}>
                  <span className="login-field-icon" aria-hidden="true">
                    <IconEnvelope />
                  </span>
                  <input
                    id="login-email"
                    type="email"
                    className="login-input"
                    value={email}
                    onChange={e => { setEmail(e.target.value); if (emailErr) setEmailErr(''); }}
                    onBlur={handleEmailBlur}
                    placeholder="Email Address"
                    autoComplete="email"
                    aria-describedby={emailErr ? 'email-err' : undefined}
                    aria-invalid={Boolean(emailErr)}
                    disabled={loading}
                  />
                </div>
                {emailErr && (
                  <span id="email-err" className="login-error-msg" role="alert">
                    ⚠ {emailErr}
                  </span>
                )}
              </div>

              {/* Password */}
              <div>
                <div className={`login-input-row${pwdErr ? ' error' : ''}`}>
                  <span className="login-field-icon" aria-hidden="true">
                    <IconLock />
                  </span>
                  <input
                    id="login-password"
                    type={showPwd ? 'text' : 'password'}
                    className="login-input"
                    value={password}
                    onChange={e => { setPassword(e.target.value); if (pwdErr) setPwdErr(''); }}
                    onBlur={handlePwdBlur}
                    placeholder="Password"
                    autoComplete="current-password"
                    aria-describedby={pwdErr ? 'pwd-err' : undefined}
                    aria-invalid={Boolean(pwdErr)}
                    disabled={loading}
                  />
                  <button
                    type="button"
                    className="login-eye-btn"
                    onClick={() => setShowPwd(v => !v)}
                    aria-label={showPwd ? 'Hide password' : 'Show password'}
                    disabled={loading}
                    tabIndex={0}
                  >
                    {showPwd ? <IconEyeOpen /> : <IconEyeClosed />}
                  </button>
                </div>
                {pwdErr && (
                  <span id="pwd-err" className="login-error-msg" role="alert">
                    ⚠ {pwdErr}
                  </span>
                )}
              </div>

              {/* Remember me + Forgot password */}
              <div className="login-options-row">
                <label className="login-remember">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={e => setRememberMe(e.target.checked)}
                    disabled={loading}
                    aria-label="Remember me"
                  />
                  Remember me
                </label>
                <button
                  type="button"
                  className="login-forgot"
                  onClick={() => setShowFpModal(true)}
                  disabled={loading}
                >
                  Forgot password?
                </button>
              </div>

              {/* Submit */}
              <button
                type="submit"
                className="login-btn"
                disabled={loading}
                aria-busy={loading}
              >
                <span className="login-btn-inner">
                  {loading && <span className="login-spinner" aria-hidden="true" />}
                  {loading ? 'Signing in…' : 'LOGIN'}
                </span>
              </button>
            </form>

            {/* ── FOOTER ── */}
            <footer className="login-card-footer">
              <div className="login-register-row">
                New here?{' '}
                <Link to="/register" className="login-register-link">
                  Create an account
                </Link>
              </div>
              <Link to="/" className="login-back-home" aria-label="Back to home page">
                ← Back to Home
              </Link>
              <span className="login-lotus-bottom" role="img" aria-label="Lotus">🪷</span>
            </footer>

          </main>
        </div>
      </div>

      {/* Forgot Password Modal */}
      {showFpModal && (
        <ForgotPasswordModal onClose={() => setShowFpModal(false)} />
      )}
    </>
  );
}
