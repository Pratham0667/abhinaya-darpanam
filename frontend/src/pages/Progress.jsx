import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getProgress } from '../services/progressService';
import logo from '../assets/images/Transparent_logo.png';
import accuracyImages from '../assets/progress_images/accuracy.png';
import averageImages from '../assets/progress_images/average.png';
import mudraImages from '../assets/progress_images/mudras.png';
import practiceImages from '../assets/progress_images/practice.png';
import sessionImages from '../assets/progress_images/session.png';
import { formatPercentage } from '../utils/formatPercentage';
import './Progress.css';

// Summary cards and chart data shown in the progress overview.
const overviewItems = [
  {
    label: 'Mudras practised',
    icon: mudraImages,
    tone: 'gold',
  },
  {
    label: 'Total attempts',
    icon: averageImages,
    tone: 'blue',
  },
  {
    label: 'Learning accuracy',
    icon: accuracyImages,
    tone: 'green',
  },
  {
    label: 'Average similarity',
    icon: averageImages,
    tone: 'blue',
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
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    getProgress()
      .then((data) => {
        if (active) setProgress(data.progress);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message || 'Unable to load progress.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  const summary = progress?.summary || {};
  const learning = progress?.learning_accuracy || {};
  const overviewValues = [
    summary.mudras_practised ?? 0,
    summary.total_attempts ?? 0,
    learning.accuracy_percentage == null
      ? 'Not enough data yet'
      : formatPercentage(learning.accuracy_percentage, 'percentage'),
    summary.average_similarity_score == null
      ? 'Not enough data yet'
      : formatPercentage(summary.average_similarity_score),
    summary.practice_streak_days ?? 0,
    summary.total_sessions ?? 0,
  ];
  const accuracyOverTime = (progress?.accuracy_over_time || [])
    .filter((entry) => entry.evaluable_attempts > 0);
  const recentAttempts = progress?.recent_attempts || [];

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
          {error && <p role="alert">{error}</p>}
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
            {overviewItems.map((item, index) => (
              <article className="progress-metric" key={item.label}>
                <div className={`metric-icon metric-icon--${item.tone}`}>
                  <img
                    src={item.icon}
                    alt=""
                    className="metric-icon__image"
                  />
                </div>
                <span className="metric-label">{item.label}</span>
                <strong className="metric-value">{loading ? '...' : overviewValues[index]}</strong>
                <span className="metric-detail">
                  {item.label === 'Average similarity'
                    ? 'All valid scores; not recognition accuracy'
                    : summary.total_sessions
                      ? 'Based on recorded practice'
                      : 'No practice data yet'}
                </span>
              </article>
            ))}
          </div>
        </section>

        <div className="progress-analytics-grid">
          <section className="progress-panel accuracy-panel" aria-labelledby="accuracy-heading">
            <div className="progress-section-heading">
              <div>
                <h2 id="accuracy-heading">Learning accuracy over time</h2>
                <p>Your Learning Mode accuracy trend</p>
              </div>
            </div>
            {accuracyOverTime.length ? (
              <div className="accuracy-history">
                {accuracyOverTime.map((entry) => (
                  <div className="accuracy-history__row" key={entry.date}>
                    <span>{new Date(`${entry.date}T00:00:00`).toLocaleDateString()}</span>
                    <div className="accuracy-history__track" aria-label={`${formatPercentage(entry.accuracy_percentage, 'percentage')} Learning accuracy`}>
                      <span style={{ width: `${entry.accuracy_percentage}%` }} />
                    </div>
                    <strong>{formatPercentage(entry.accuracy_percentage, 'percentage')}</strong>
                    <small>{entry.evaluable_attempts} attempts</small>
                  </div>
                ))}
              </div>
            ) : (
              <div className="progress-empty-state">
                <span className="progress-empty-state__icon" aria-hidden="true">↗</span>
                <strong>Not enough data yet</strong>
                <p>Learning accuracy appears after a confidently identified target attempt. Uncertain and no-hand attempts are excluded.</p>
              </div>
            )}
          </section>

          <section className="progress-panel errors-panel" aria-labelledby="errors-heading">
            <div className="progress-section-heading">
              <div>
                <h2 id="errors-heading">Practice outcomes</h2>
                <p>Counts come from persisted attempts. Only correct and incorrect Learning Mode attempts determine accuracy.</p>
              </div>
            </div>
            <div className="attempt-breakdown">
              <div className="attempt-breakdown__correct"><span>Correct</span><strong>{loading ? '...' : summary.correct_attempts ?? 0}</strong></div>
              <div className="attempt-breakdown__incorrect"><span>Incorrect</span><strong>{loading ? '...' : summary.incorrect_attempts ?? 0}</strong></div>
              <div className="attempt-breakdown__uncertain"><span>Uncertain</span><strong>{loading ? '...' : summary.uncertain_attempts ?? 0}</strong></div>
              <div className="attempt-breakdown__no-hand"><span>No hand detected</span><strong>{loading ? '...' : summary.no_hand_detected_attempts ?? 0}</strong></div>
            </div>
          </section>
        </div>

        <section className="progress-panel recent-practice-panel" aria-labelledby="recent-practice-heading">
          <div className="progress-section-heading">
            <div>
              <h2 id="recent-practice-heading">Practice attempt history</h2>
              <p>Latest persisted outcomes, scores and session associations</p>
            </div>
          </div>
          {recentAttempts.length ? (
            <div className="recent-practice-list">
              {recentAttempts.map((item) => (
                <article className="recent-practice-row" key={item.id}>
                  <div className="recent-practice-row__main">
                    <strong>{item.target_mudra_name || 'Free Practice'}</strong>
                    <span>{new Date(item.created_at).toLocaleString()}</span>
                    <span>{item.mode === 'learning' ? 'Learning Mode' : 'Free Practice'}</span>
                  </div>
                  <div className="recent-practice-row__result">
                    <span>Target: {item.target_mudra_name || '—'}</span>
                    <span>Detected: {item.detected_mudra_name || (item.outcome === 'uncertain' ? 'Uncertain' : item.outcome === 'no_hand_detected' ? 'No hand detected' : '—')}</span>
                    <span>Similarity: {formatPercentage(item.similarity_score)}</span>
                    <strong className={`practice-outcome practice-outcome--${item.outcome}`}>
                      {item.outcome === 'no_hand_detected'
                        ? 'NO HAND DETECTED'
                        : item.outcome.toUpperCase()}
                    </strong>
                    <small>Session {item.session_id.slice(0, 8)} · {item.session_status}</small>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="progress-empty-state">
              <strong>{loading ? 'Loading practice history...' : 'No practice data yet'}</strong>
              <p>Saved practice attempts will appear here after recognition.</p>
            </div>
          )}
        </section>

        <footer className="progress-footer">
          <span>Abhinaya Darpanam</span>
          <span>Rooted in tradition. Exploring through technology.</span>
        </footer>
      </div>
    </main>
  );
}