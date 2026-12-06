import { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import './Login.css';
import dancerImage from '../assets/register_images/dancer.png';
import templeImage from '../assets/register_images/temple.png';
import logo from '../assets/images/logo.png';

// Login page for returning users; form state is local until backend authentication is completed.
export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login: setAuthenticatedSession } = useAuth();
  // Track whether the password is visible and hold the submitted credentials.
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      await setAuthenticatedSession(email.trim(), password);
      navigate(location.state?.from || '/dashboard', { replace: true });
    } catch (requestError) {
      setError(requestError.message || 'Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="lg-page">

      {/* HEADER */}
      <header className="lg-topbar">
        <Link to="/" className="lg-brand-lockup">
          <img
            src={logo}
            alt="Abhinaya Darpanam logo"
            className="lg-logo"
          />

          <div className="lg-brand-copy">
            <span className="lg-brand-name">Abhinaya Darpanam</span>
            <span className="lg-brand-caption">
              AI-POWERED BHARATANATYAM MUDRA RECOGNITION SYSTEM
            </span>
          </div>
        </Link>

        <Link to="/" className="lg-home-link">
          <span>⌂</span>
          Back to Home
        </Link>
      </header>

      {/* SIDE ILLUSTRATIONS */}
      <div className="lg-side-art lg-side-art--left">
        <img
          src={dancerImage}
          alt="Bharatanatyam dancer illustration"
        />
      </div>

      <div className="lg-side-art lg-side-art--right">
        <img
          src={templeImage}
          alt="Temple illustration"
        />
      </div>

      {/* MAIN CONTENT */}
      <main className="lg-main">
        <section className="lg-card">

          {/* BRANDING */}
          <div className="lg-card-heading">
            <svg
              className="lg-lotus"
              viewBox="0 0 64 54"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M32 45C18 35 14 22 25 9C31 17 33 28 32 45Z"
                fill="#B88B3D"
              />
              <path
                d="M32 45C46 35 50 22 39 9C33 17 31 28 32 45Z"
                fill="#D1B36F"
              />
              <path
                d="M32 45C21 40 7 31 13 19C23 22 30 32 32 45Z"
                fill="#C5A45D"
              />
              <path
                d="M32 45C43 40 57 31 51 19C41 22 34 32 32 45Z"
                fill="#B88B3D"
              />
              <path
                d="M32 45V51"
                stroke="#9D793A"
                strokeWidth="2"
                strokeLinecap="round"
              />
            </svg>

            <h1 className="lg-card-brand">Abhinaya Darpanam</h1>

            <p className="lg-tagline">
              WHERE TRADITION MEETS TECHNOLOGY
            </p>
          </div>

          {/* TITLE */}
          <h2 className="lg-title">Welcome Back</h2>

          <p className="lg-intro">
            Continue your Bharatanatyam journey
          </p>

          {/* FORM */}
          <form className="lg-form" onSubmit={handleSubmit}>
            {error && <p className="lg-intro" role="alert">{error}</p>}

            {/* EMAIL */}
            <div className="lg-field">
              <span className="lg-field-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <rect
                    x="3"
                    y="5"
                    width="18"
                    height="14"
                    rx="2"
                    stroke="currentColor"
                    strokeWidth="1.8"
                  />
                  <path
                    d="M4 7L12 13L20 7"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                  />
                </svg>
              </span>

              <input
                type="email"
                placeholder="Email Address"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                required
              />
            </div>

            {/* PASSWORD */}
            <div className="lg-field">
              <span className="lg-field-icon" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <rect
                    x="4"
                    y="10"
                    width="16"
                    height="11"
                    rx="2"
                    stroke="currentColor"
                    strokeWidth="1.8"
                  />
                  <path
                    d="M8 10V7a4 4 0 018 0v3"
                    stroke="currentColor"
                    strokeWidth="1.8"
                    strokeLinecap="round"
                  />
                  <circle cx="12" cy="15.5" r="1.2" fill="currentColor" />
                </svg>
              </span>

              <input
                type={showPassword ? 'text' : 'password'}
                placeholder="Password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
              />

              <button
                type="button"
                className="lg-password-toggle"
                onClick={() => setShowPassword((previous) => !previous)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </div>

            <div className="lg-forgot">
              <Link to="/forgot-password">Forgot Password?</Link>
            </div>

            <button type="submit" className="lg-submit" disabled={loading}>
              {loading ? 'Signing in...' : 'Login'}
            </button>
          </form>

          {/* REGISTER LINK */}
          <p className="lg-register-prompt">
            Don't have an account?{' '}
            <Link to="/register" className="lg-register-link">
              Register
            </Link>
          </p>

          {/* LOTUS ORNAMENT */}
          <div className="lg-card-ornament" aria-hidden="true">
            <span />
            <svg viewBox="0 0 64 54" fill="none">
              <path d="M32 45C18 35 14 22 25 9C31 17 33 28 32 45Z" fill="#B88B3D" />
              <path d="M32 45C46 35 50 22 39 9C33 17 31 28 32 45Z" fill="#D1B36F" />
              <path d="M32 45C21 40 7 31 13 19C23 22 30 32 32 45Z" fill="#C5A45D" />
              <path d="M32 45C43 40 57 31 51 19C41 22 34 32 32 45Z" fill="#B88B3D" />
            </svg>
            <span />
          </div>

        </section>
      </main>

      {/* FOOTER WAVE */}
      <div className="lg-bottom-wave" aria-hidden="true" />
    </div>
  );
}
