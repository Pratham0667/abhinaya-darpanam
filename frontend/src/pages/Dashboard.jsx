import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import logo from '../assets/images/Transparent_logo.png';
import dashboardMark from '../assets/dashboard_images/logo.png';
import MudraReferenceImage from '../components/MudraReferenceImage';
import authService from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import { getProgress } from '../services/progressService';
import { getMudras } from '../services/recognitionService';
import { formatPercentage } from '../utils/formatPercentage';
import './Dashboard.css';

// Inline icon component keeps small navigation and status icons independent of an icon package.
function Icon({ name, size = 20 }) {
  const paths = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
    practice: <><path d="m8 5 11 7-11 7z"/></>,
    progress: <><path d="M4 19V5m0 14h17"/><path d="m7 15 4-4 3 2 6-7"/></>,
    profile: <><circle cx="12" cy="8" r="3.5"/><path d="M4.5 20a7.5 7.5 0 0 1 15 0"/></>,
    login: <><path d="m10 17 5-5-5-5"/><path d="M15 12H3"/><path d="M12 3h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7"/></>,
    register: <><circle cx="9" cy="8" r="3.5"/><path d="M3 20a6 6 0 0 1 12 0m4-12v6m-3-3h6"/></>,
    book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v17H6.5A2.5 2.5 0 0 1 4 17.5z"/><path d="M4 17.5A2.5 2.5 0 0 1 6.5 15H20M8 7h8"/></>,
    sessions: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h3m-3 3h7"/></>,
    accuracy: <><path d="M12 3 4.5 6v5.5c0 4.5 3.2 7.6 7.5 9.5 4.3-1.9 7.5-5 7.5-9.5V6z"/><path d="m8.5 12 2.3 2.3 4.8-5"/></>,
    streak: <><path d="M12 22c4.4 0 7-3 7-6.7 0-2.8-1.5-5-4-7.3.1 2.1-.6 3.3-1.7 4.2C13.6 8.3 11 4.9 7.4 2.5c.6 4.6-.4 6.5-1.9 8.6C4.4 12.7 4 14 4 15.4 4 19.2 7 22 12 22Z"/><path d="M12 22c-2 0-3.5-1.5-3.5-3.3 0-1.2.6-2.2 1.8-3.5.1 1.3.7 1.8 1.4 2.2.5-1.1.5-2.1.3-3.1 2 1.3 3.5 2.8 3.5 4.5S14 22 12 22Z"/></>,
    arrow: <><path d="M5 12h14m-6-6 6 6-6 6"/></>,
  };

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

function LotusMark({ size = 40 }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 48"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M32 37C23 29 21 15 32 5c11 10 9 24 0 32Z" fill="currentColor" fillOpacity=".14"/>
      <path d="M31 37C19 34 8 25 9 15c11 1 19 10 22 22Z" fill="currentColor" fillOpacity=".1"/>
      <path d="M33 37c12-3 23-12 22-22-11 1-19 10-22 22Z" fill="currentColor" fillOpacity=".1"/>
      <path d="M32 38C21 31 12 30 4 33c5 8 15 11 28 8 13 3 23 0 28-8-8-3-17-2-28 5Z" fill="currentColor" fillOpacity=".12"/>
      <path d="M32 37v7m-20 1h40"/>
    </svg>
  );
}

const navigation = [
  { label: 'Overview', to: '/dashboard', icon: 'overview' },
  { label: 'Practice', to: '/practice', icon: 'practice' },
  { label: 'Progress', to: '/progress', icon: 'progress' },
  { label: 'Profile', to: '/profile', icon: 'profile' },
];


export default function Dashboard() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  // Account-menu state and refs support outside-click and Escape-key dismissal.
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const accountMenuRef = useRef(null);
  const mudraGalleryRef = useRef(null);
  const [backendMudras, setBackendMudras] = useState([]);
  const [progress, setProgress] = useState(null);

  useEffect(() => {
    let active = true;
    getMudras()
      .then((data) => { if (active) setBackendMudras(data.mudras || []); })
      .catch(() => {});
    getProgress()
      .then((data) => { if (active) setProgress(data.progress); })
      .catch(() => {});
    return () => { active = false; };
  }, []);
  // Read the logged-in user once on render so names and initials come from saved account data.
  const user = authService.getUser();
  const savedName = [
    user?.name,
    user?.username,
    user?.userName,
    user?.fullName,
    user?.displayName,
  ].find((value) => typeof value === 'string' && value.trim());
  const emailName = typeof user?.email === 'string' ? user.email.split('@')[0].trim() : '';
  const displayName = savedName?.trim() || emailName || 'there';
  const accountDisplayName = savedName?.trim() || emailName || 'My account';
  const initials = (savedName || emailName)
    ? displayName
        .split(/\s+/)
        .map((part) => part[0])
        .join('')
        .slice(0, 2)
        .toUpperCase()
    : 'AD';

  useEffect(() => {
    // Register dismissal listeners only while the account menu is open.
    if (!accountMenuOpen) return undefined;

    const closeOnOutsideClick = (event) => {
      if (!accountMenuRef.current?.contains(event.target)) {
        setAccountMenuOpen(false);
      }
    };
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setAccountMenuOpen(false);
    };

    document.addEventListener('pointerdown', closeOnOutsideClick);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsideClick);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, [accountMenuOpen]);

  const handleLogout = () => {
    // Clear stored authentication and replace the route so users cannot go back to the dashboard.
    logout();
    setAccountMenuOpen(false);
    navigate('/login', { replace: true });
  };

  return (
    <div className="db-page">
      <header className="db-header">
        <Link className="db-brand" to="/dashboard" aria-label="Abhinaya Darpanam dashboard">
          <span className="db-brand-seal">
            <img src={logo} alt="Abhinaya Darpanam logo" className="db-logo"/>
          </span>
          <span className="db-brand-copy">
            <span className="db-brand-name">Abhinaya Darpanam</span>
            <span className="db-brand-subtitle">Practice dashboard</span>
          </span>
        </Link>

        <nav className="db-nav" aria-label="Dashboard navigation">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/dashboard'}
              className={({ isActive }) => `db-nav-link${isActive ? ' is-active' : ''}`}
              aria-label={item.label}
            >
              <span className="db-nav-icon"><Icon name={item.icon} size={17}/></span>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="db-account-wrap" ref={accountMenuRef}>
          <button
            className="db-account"
            type="button"
            aria-haspopup="menu"
            aria-expanded={accountMenuOpen}
            aria-label={`Account menu for ${accountDisplayName}`}
            onClick={() => setAccountMenuOpen((open) => !open)}
          >
            <span className="db-avatar">{initials}</span>
            <span className="db-account-label" title="My account">My account</span>
            <span className="db-account-chevron" aria-hidden="true">⌄</span>
          </button>
          {accountMenuOpen && (
            <div className="db-account-dropdown" role="menu">
              <span className="db-dropdown-name">{accountDisplayName}</span>
              <Link role="menuitem" to="/profile" onClick={() => setAccountMenuOpen(false)}>My Profile</Link>
              <Link role="menuitem" to="/profile" onClick={() => setAccountMenuOpen(false)}>My Account</Link>
              <button role="menuitem" type="button" onClick={handleLogout}>Logout</button>
            </div>
          )}
        </div>
      </header>

      <main className="db-main">
        <section className="db-welcome">
          <div>
            <p className="db-eyebrow">YOUR LEARNING JOURNEY</p>
            <h1>Hello, {displayName}!</h1>
            <p className="db-welcome-subtitle">Keep practising to perfect your mudras!</p>
          </div>
          <div className="db-welcome-flower"><img src={dashboardMark} alt="" /></div>
        </section>

        <Link className="db-practice-banner" to="/practice">
          <span className="db-banner-copy">
            <span className="db-banner-kicker">YOUR NEXT SESSION</span>
            <span className="db-banner-title">Practice · Learn · Perfect</span>
            <span className="db-banner-subtitle">Explore Bharatanatyam gestures in the mudra library.</span>
          </span>
          <span className="db-banner-action">
            <span className="db-play-icon"><Icon name="practice" size={17}/></span>
            Continue Practice
            <Icon name="arrow" size={18}/>
          </span>
        </Link>

        <div className="db-content-grid">
          <section className="db-panel db-explore">
            <div className="db-section-heading">
              <div>
                <p className="db-eyebrow">LEARN THE LANGUAGE OF HANDS</p>
                <h2>Practice Mudras</h2>
              </div>
              <div className="db-mudra-actions">
                <button className="db-text-link" type="button" onClick={() => mudraGalleryRef.current?.showModal()}>
                  Explore All <Icon name="arrow" size={16}/>
                </button>
              </div>
            </div>
            <div className="db-mudra-grid">
              {backendMudras.slice(0, 4).map((mudra) => (
                <article className="db-mudra-card" key={mudra.slug}>
                  <div className="db-mudra-icon">
                    <MudraReferenceImage
                      mudra={mudra}
                      className="db-mudra-reference-img"
                      fallbackClassName="db-mudra-reference-fallback"
                      fallback={<span aria-hidden="true">◎</span>}
                    />
                  </div>
                  <h3>{mudra.name}</h3>
                  <Link
                    className="db-mudra-learn"
                    to={`/practice/learning/${mudra.id}`}
                    state={{ targetMudraId: mudra.id, targetMudraName: mudra.name }}
                    aria-label={`Learn ${mudra.name} in the mudra library`}
                  >
                    Learn <Icon name="arrow" size={14}/>
                  </Link>
                </article>
              ))}
            </div>
          </section>

          <dialog className="db-gallery-dialog" ref={mudraGalleryRef} aria-labelledby="db-gallery-title">
            <div className="db-gallery-header">
              <div>
                <p className="db-eyebrow">CLASSICAL HAND GESTURES</p>
                <h2 id="db-gallery-title">Explore All Mudras</h2>
              </div>
              <button
                className="db-gallery-close"
                type="button"
                aria-label="Close mudra gallery"
                onClick={() => mudraGalleryRef.current?.close()}
              >
                ×
              </button>
            </div>
            <div className="db-gallery-grid">
              {backendMudras.map((mudra) => (
                <article className="db-gallery-card" key={mudra.slug}>
                  <div className="db-mudra-icon">
                    <MudraReferenceImage
                      mudra={mudra}
                      className="db-mudra-reference-img"
                      fallbackClassName="db-mudra-reference-fallback"
                      fallback={<span aria-hidden="true">◎</span>}
                    />
                  </div>
                  <h3>{mudra.name}</h3>
                  <Link
                    className="db-mudra-learn"
                    to={`/practice/learning/${mudra.id}`}
                    state={{ targetMudraId: mudra.id, targetMudraName: mudra.name }}
                    aria-label={`Learn ${mudra.name} in the mudra library`}
                  >
                    Learn <Icon name="arrow" size={14}/>
                  </Link>
                </article>
              ))}
            </div>
          </dialog>

          <aside className="db-side-column">
            <section className="db-panel db-progress">
              <div className="db-section-heading">
                <div>
                  <p className="db-eyebrow">AT A GLANCE</p>
                  <h2>Your Progress</h2>
                </div>
                <span className="db-progress-flower"><img src={dashboardMark} alt="" /></span>
              </div>
              <div className="db-progress-empty">
                <span className="db-progress-ring">
                  <span>{progress?.learning_accuracy?.accuracy_percentage == null
                    ? 'Not enough data yet'
                    : formatPercentage(progress.learning_accuracy.accuracy_percentage, 'percentage')}</span>
                </span>
                <span className="db-progress-copy">
                  <strong>{progress?.summary?.total_sessions ? 'Learning summary' : 'No practice data yet'}</strong>
                  <span>{progress?.summary?.completed_sessions ?? 0} completed sessions</span>
                </span>
              </div>
              <Link className="db-outline-link" to="/progress">View Progress <Icon name="arrow" size={16}/></Link>
            </section>


          </aside>
        </div>

        <section className="db-panel db-history" aria-labelledby="db-history-title">
          <div className="db-section-heading">
            <div>
              <p className="db-eyebrow">THE CLASSICAL DANCE TRADITION</p>
              <h2 id="db-history-title">History of Bharatanatyam</h2>
            </div>
          </div>
          <p>
            Bharatanatyam is one of India’s oldest classical dance traditions, rooted in the
            temples and cultural life of Tamil Nadu. Its foundations are traditionally associated
            with the <em>Natya Shastra</em>, an ancient Sanskrit treatise on performance.
            The dance brings together precise footwork, expressive gestures (mudras), facial
            expression and rhythmic movement to communicate stories and ideas. Over generations,
            it has evolved from temple performance into a widely practised classical art form,
            while continuing to preserve its distinctive vocabulary of movement and expression.
          </p>
        </section>
      </main>
    </div>
  );
}
