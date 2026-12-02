import { Link } from 'react-router-dom';
import mudras from '../data/mudras';
import './Practice.css';

export default function Practice() {
  return (
    <main className="practice-page">
      <header className="practice-header">
        <Link className="practice-back" to="/dashboard">← Dashboard</Link>
        <p className="practice-eyebrow">ABHINAYA DARPANAM</p>
        <h1>Mudra Library</h1>
        <p className="practice-intro">
          Explore the 28 traditional Asamyuta Hastas — the single-hand gestures
          of Bharatanatyam.
        </p>
      </header>

      <section className="practice-library" id="mudra-library" aria-labelledby="mudra-library-title">
        <div className="practice-section-heading">
          <div>
            <p className="practice-eyebrow">CLASSICAL HAND GESTURES</p>
            <h2 id="mudra-library-title">Asamyuta Hastas</h2>
          </div>
          <span className="practice-count">{mudras.length} mudras</span>
        </div>

        <ol className="practice-mudra-grid">
          {mudras.map((mudra, index) => (
            <li className="practice-mudra-card" id={`mudra-${mudra.slug}`} key={mudra.slug}>
              <span className="practice-mudra-number">{String(index + 1).padStart(2, '0')}</span>
              <h3>{mudra.name}</h3>
            </li>
          ))}
        </ol>
      </section>

      <p className="practice-note">
        Guided camera-based recognition is not available yet. The library is
        provided as a reference and does not start a practice session.
      </p>
    </main>
  );
}
