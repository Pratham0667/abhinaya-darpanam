import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import authService from '../services/authService';

import logo from '../assets/images/Transparent_logo.png';
import dancerIllustration from '../assets/register_images/dancer.png';
import templeIllustration from '../assets/register_images/temple.png';

import './Register.css';

// Reusable lotus ornament used to give the registration page a traditional visual accent.
function Lotus({ className = '' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 60 50"
      fill="none"
      aria-hidden="true"
    >
      <path d="M30 42C22 32 10 28 8 18c10 2 18 10 22 24Z" fill="currentColor" opacity=".6" />
      <path d="M30 42c8-10 20-14 22-24-10 2-18 10-22 24Z" fill="currentColor" opacity=".6" />
      <path d="M30 42c-10-12-10-28 0-32 10 4 10 20 0 32Z" fill="currentColor" opacity=".82" />
      <path d="M30 42C14 36 6 22 14 12c6 8 10 20 16 30Z" fill="currentColor" opacity=".42" />
      <path d="M30 42c16-6 24-20 16-30-6 8-10 20-16 30Z" fill="currentColor" opacity=".42" />
      <circle cx="30" cy="40" r="4.5" fill="currentColor" />
    </svg>
  );
}

function FieldIcon({ type }) {
  const paths = {
    name: (
      <>
        <circle cx="10" cy="6.5" r="3" />
        <path d="M4.5 17v-1.5a5.5 5.5 0 0 1 11 0V17Z" />
      </>
    ),
    email: (
      <>
        <rect x="2.5" y="4" width="15" height="12" rx="2" />
        <path d="m3.5 5.5 6.5 5 6.5-5" />
      </>
    ),
    lock: (
      <>
        <rect x="3.5" y="8.5" width="13" height="9" rx="2" />
        <path d="M6.5 8.5V6a3.5 3.5 0 0 1 7 0v2.5M10 12v2" />
      </>
    ),
    home: (
      <path d="m2.5 9 7.5-6 7.5 6v8H12v-5H8v5H2.5Z" />
    ),
  };

  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <g
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        {paths[type]}
      </g>
    </svg>
  );
}

function EyeIcon({ visible }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      {visible ? (
        <>
          <path d="M3 3l14 14M8.6 8.7a2 2 0 0 0 2.7 2.7" />
          <path d="M6.2 5.2A9.7 9.7 0 0 1 10 4.5c4.2 0 7 3.7 7.8 5.5a9.5 9.5 0 0 1-2.2 3.1M4.3 7.1A10.7 10.7 0 0 0 2.2 10c.8 1.8 3.6 5.5 7.8 5.5 1 0 1.9-.2 2.7-.6" />
        </>
      ) : (
        <>
          <path d="M2.2 10S5 4.5 10 4.5s7.8 5.5 7.8 5.5-2.8 5.5-7.8 5.5S2.2 10 2.2 10Z" />
          <circle cx="10" cy="10" r="2.2" />
        </>
      )}
    </svg>
  );
}

function Field({ icon, error, children }) {
  return (
    <div className={`rg-field${error ? ' rg-field--error' : ''}`}>
      <span className="rg-field-icon" aria-hidden="true">
        <FieldIcon type={icon} />
      </span>

      {children}

      {error && (
        <span className="rg-field-error" role="alert">
          {error}
        </span>
      )}
    </div>
  );
}

export default function Register() {
  const navigate = useNavigate();

  // Form fields and password visibility are maintained as separate pieces of UI state.
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    confirm: '',
  });

  const [visible, setVisible] = useState({
    password: false,
    confirm: false,
  });

  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [loading, setLoading] = useState(false);

  // Validate all fields and terms acceptance before sending the account to the backend.
  const validate = () => {
    const nextErrors = {};

    if (!form.name.trim()) {
      nextErrors.name = 'Full name is required.';
    }

    if (!form.email.trim()) {
      nextErrors.email = 'Email address is required.';
    } else if (
      !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())
    ) {
      nextErrors.email = 'Enter a valid email address.';
    }

    if (!form.password) {
      nextErrors.password = 'Password is required.';
    } else if (form.password.length < 8) {
      nextErrors.password = 'Password must be at least 8 characters.';
    }

    if (!form.confirm) {
      nextErrors.confirm = 'Please confirm your password.';
    } else if (form.confirm !== form.password) {
      nextErrors.confirm = 'Passwords do not match.';
    }

    if (!acceptedTerms) {
      nextErrors.terms = 'Please accept the Terms and Conditions.';
    }

    return nextErrors;
  };

  const handleChange = (event) => {
    const { name, value } = event.target;

    // Update only the field named by the input, preserving the other form values.
    setForm((current) => ({
      ...current,
      [name]: value,
    }));

    // Clear field-specific errors as soon as the user edits that field.
    setErrors((current) => ({
      ...current,
      [name]: '',
    }));

    setApiError('');
  };

  const togglePassword = (field) => {
    // Switch the selected password field between visible text and masked input.
    setVisible((current) => ({
      ...current,
      [field]: !current[field],
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    // Stop submission when client-side validation identifies invalid fields.
    const nextErrors = validate();

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setLoading(true);
    setApiError('');

    try {
      await authService.register(
        form.name.trim(),
        form.email.trim(),
        form.password
      );

      navigate('/login');
    } catch (error) {
      setApiError(
        error.message || 'Registration failed. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rg-page">

      {/* HEADER */}
      <header className="rg-topbar">
        <Link
          to="/"
          className="rg-brand-lockup"
          aria-label="Abhinaya Darpanam home"
        >
          <img
            className="rg-logo"
            src={logo}
            alt="Abhinaya Darpanam logo"
          />

          <span className="rg-brand-copy">
            <span className="rg-brand-name">
              Abhinaya Darpanam
            </span>

            <span className="rg-brand-caption">
              AI-POWERED BHARATANATYAM MUDRA RECOGNITION SYSTEM
            </span>
          </span>
        </Link>

        <Link to="/" className="rg-home-link">
          <FieldIcon type="home" />
          <span>Back to Home</span>
        </Link>
      </header>

      {/* LEFT PNG ILLUSTRATION */}
      <div className="rg-side-art rg-side-art--left" aria-hidden="true">
        <img src={dancerIllustration} alt="" />
      </div>

      {/* RIGHT PNG ILLUSTRATION */}
      <div className="rg-side-art rg-side-art--right" aria-hidden="true">
        <img src={templeIllustration} alt="" />
      </div>

      {/* MAIN CONTENT */}
      <main className="rg-main">
        <section className="rg-card" aria-labelledby="register-title">

          <div className="rg-card-heading">
            <Lotus className="rg-card-lotus" />

            <h1 className="rg-card-brand">
              Abhinaya Darpanam
            </h1>

            <p className="rg-tagline">
              WHERE TRADITION MEETS TECHNOLOGY
            </p>
          </div>

          <h2 className="rg-title" id="register-title">
            Create Account
          </h2>

          <p className="rg-intro">
            Begin your Bharatanatyam journey
          </p>

          {apiError && (
            <p className="rg-api-error" role="alert">
              {apiError}
            </p>
          )}

          <form
            className="rg-form"
            onSubmit={handleSubmit}
            noValidate
          >

            <Field icon="name" error={errors.name}>
              <input
                id="register-name"
                name="name"
                type="text"
                autoComplete="name"
                placeholder="Full Name"
                value={form.name}
                onChange={handleChange}
                aria-label="Full Name"
                aria-invalid={Boolean(errors.name)}
              />
            </Field>

            <Field icon="email" error={errors.email}>
              <input
                id="register-email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="Email Address"
                value={form.email}
                onChange={handleChange}
                aria-label="Email Address"
                aria-invalid={Boolean(errors.email)}
              />
            </Field>

            <Field icon="lock" error={errors.password}>
              <input
                id="register-password"
                name="password"
                type={visible.password ? 'text' : 'password'}
                autoComplete="new-password"
                placeholder="Password"
                value={form.password}
                onChange={handleChange}
                aria-label="Password"
                aria-invalid={Boolean(errors.password)}
              />

              <button
                type="button"
                className="rg-password-toggle"
                onClick={() => togglePassword('password')}
                aria-label={
                  visible.password ? 'Hide password' : 'Show password'
                }
                aria-pressed={visible.password}
              >
                <EyeIcon visible={visible.password} />
              </button>
            </Field>

            <Field icon="lock" error={errors.confirm}>
              <input
                id="register-confirm"
                name="confirm"
                type={visible.confirm ? 'text' : 'password'}
                autoComplete="new-password"
                placeholder="Confirm Password"
                value={form.confirm}
                onChange={handleChange}
                aria-label="Confirm Password"
                aria-invalid={Boolean(errors.confirm)}
              />

              <button
                type="button"
                className="rg-password-toggle"
                onClick={() => togglePassword('confirm')}
                aria-label={
                  visible.confirm
                    ? 'Hide confirm password'
                    : 'Show confirm password'
                }
                aria-pressed={visible.confirm}
              >
                <EyeIcon visible={visible.confirm} />
              </button>
            </Field>

            {/* REGISTER BUTTON */}
            <button
              type="submit"
              className="rg-submit"
              disabled={loading}
            >
              {loading ? (
                <span
                  className="rg-spinner"
                  aria-label="Registering"
                />
              ) : (
                'Register'
              )}
            </button>
          </form>

          <p className="rg-login-prompt">
            Already have an account?{' '}
            <Link to="/login" className="rg-login-link">
              Login
            </Link>
          </p>

          <div className="rg-card-ornament" aria-hidden="true">
            <span />
            <Lotus />
            <span />
          </div>

        </section>
      </main>

      <div className="rg-bottom-wave" aria-hidden="true" />
    </div>
  );
}
