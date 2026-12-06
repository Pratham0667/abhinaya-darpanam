import { Link } from 'react-router-dom';
import logo from '../assets/images/Transparent_logo.png';
import accuracyImages from '../assets/progress_images/accuracy.png';
import averageImages from '../assets/progress_images/average.png';
import mudraImages from '../assets/progress_images/mudras.png';
import practiceImages from '../assets/progress_images/practice.png';
import sessionImages from '../assets/progress_images/session.png';
import './Progress.css';

// Summary cards and chart data shown in the progress overview.
const overviewItems = [
  {
    label: 'Mudras learned',
    icon: mudraImages,
    tone: 'gold',
  },
  {
    label: 'Average score',
    icon: averageImages,
    tone: 'gold',
  },
  {
    label: 'Recognition accuracy',
    icon: accuracyImages,
    tone: 'gold',
  },
  {
    label: 'Practice streak',
    icon: practiceImages,
    tone: 'gold',
  },
  {
    label: 'Practice sessions',
    icon: sessionImages,
    tone: 'gold',
  },
];

export default function Progress() {
  return (
    <main className="progress-page">
      <header className="progress-header">
        <Link to="/dashboard" className="progress-brand" aria-label="Abhinaya Darpanam dashboard">
          <div className="art-disc">
            <img
              src={logo}
              alt="Abhinaya Darpanam logo"
              className="art-disc__logo"
              />
          </div>
          <span>
            <strong>Abhinaya Darpanam</strong>
            <small>Practice dashboard</small>
          </span>
        </Link>

        <nav className="progress-nav" aria-label="Dashboard navigation">
          <Link to="/dashboard">Overview</Link>
          <Link to="/practice">Practice</Link>
          <Link to="/progress" className="is-active" aria-current="page">Progress</Link>
          <Link to="/profile">Profile</Link>
        </nav>

        <Link to="/profile" className="progress-user" aria-label="Open profile">
          <span className="progress-user__avatar">AD</span>
          <span className="progress-user__name">My account</span>
          <span aria-hidden="true">⌄</span>
        </Link>
      </header>

      <div className="progress-content">
        <div className="progress-page-heading">
          <div>
            <p className="progress-eyebrow">Your learning journey</p>
            <h1>Your <em>Progress</em></h1>
            <p className="progress-intro">
              Track your learning journey as you explore and practice mudras.
            </p>
          </div>
          <Link to="/practice" className="progress-primary-button">
            Start a practice <span aria-hidden="true">↗</span>
          </Link>
        </div>

        <section className="progress-overview" aria-labelledby="overview-heading">
          <div className="progress-section-heading">
            <div>
              <h2 id="overview-heading">Overview</h2>
              <p>Your practice at a glance</p>
            </div>
          </div>

          <div className="progress-metrics">
            {/* Render each metric from shared overview data instead of duplicating markup. */}
            {overviewItems.map((item) => (
              <article className="progress-metric" key={item.label}>
                <div className={`metric-icon metric-icon--${item.tone}`}>
                  <img
                    src={item.icon}
                    alt=""
                    className="metric-icon__image"
                  />
                </div>
                <span className="metric-label">{item.label}</span>
                <strong className="metric-value" aria-label={`${item.label}: no data yet`}>—</strong>
                <span className="metric-detail">No practice data yet</span>
              </article>
            ))}
          </div>
        </section>

        <div className="progress-analytics-grid">
          {/* Empty states keep the chart areas visible until real session data is available. */}
          <section className="progress-panel accuracy-panel" aria-labelledby="accuracy-heading">
            <div className="progress-section-heading">
              <div>
                <h2 id="accuracy-heading">Accuracy over time</h2>
                <p>Your recognition practice trend</p>
              </div>
            </div>
            <div className="progress-empty-state">
              <span className="progress-empty-state__icon" aria-hidden="true">↗</span>
              <strong>Your accuracy chart will appear here</strong>
              <p>Complete practice sessions to see your recognition accuracy over time.</p>
            </div>
          </section>

          <section className="progress-panel errors-panel" aria-labelledby="errors-heading">
            <div className="progress-section-heading">
              <div>
                <h2 id="errors-heading">Common errors</h2>
                <p>Areas to focus on during practice</p>
              </div>
            </div>
            <div className="progress-empty-state">
              <span className="progress-empty-state__icon" aria-hidden="true">◎</span>
              <strong>No error patterns yet</strong>
              <p>Once you complete recognition attempts, recurring errors will be shown here.</p>
            </div>
          </section>
        </div>

        <footer className="progress-footer">
          <span>Abhinaya Darpanam</span>
          <span>Rooted in tradition. Exploring through technology.</span>
        </footer>
      </div>
    </main>
  );
}