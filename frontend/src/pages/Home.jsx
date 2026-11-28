import { Link } from 'react-router-dom';
import logo from '../assets/images/Transparent_logo.png';
import './Home.css';

const steps = [
  {
    number: '01',
    title: 'Position your hand',
    description: 'Follow the reference and place your hand clearly in front of the camera.',
  },
  {
    number: '02',
    title: 'Capture the gesture',
    description: 'The experience is designed to use hand landmarks to understand your mudra.',
  },
  {
    number: '03',
    title: 'Learn and refine',
    description: 'Review the recognition result and continue practicing at your own pace.',
  },
];

const benefits = [
  {
    title: 'Practice at your pace',
    description: 'Return to gestures whenever you need a little more time and repetition.',
    mark: '↻',
  },
  {
    title: 'Learn with visual guidance',
    description: 'Explore hand shapes and their traditional names in one learning space.',
    mark: '⌁',
  },
  {
    title: 'Bring tradition and technology together',
    description: 'AI-assisted learning for classical dance.',
    mark: '✧',
  },
];

function BrandMark() {
  return (
    <span className="brand-mark" aria-hidden="true">
      <span className="brand-mark__sun" />
      <span className="brand-mark__letters">AD</span>
    </span>
  );
}

export default function Home() {
  return (
    <main className="landing-page">
      <header className="site-header">
        <Link className="brand" to="/" aria-label="Abhinaya Darpanam home">
          <img
            src={logo}
            alt="Abhinaya Darpanam"
            className="header-logo"
          />

          <span className="brand-copy">
            <span className="brand-copy__name">Abhinaya Darpanam</span>
              <span className="brand-copy__tag">
                AI-powered Bharatanatyam Mudra Recognition System
            </span>
          </span>
        </Link>

        <nav className="main-nav" aria-label="Main navigation">
          <a href="#about">About</a>
          <a href="#how-it-works">How it works</a>
        </nav>

        <div className="header-actions">
          <Link className="nav-signin" to="/login">Sign in</Link>
          <Link className="button button--nav" to="/register">Get started <span aria-hidden="true">↗</span></Link>
        </div>
      </header>

      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-copy">
          <p className="eyebrow"><span className="eyebrow-line" /> Classical art, thoughtfully explored</p>
          <h1 id="hero-title">Every gesture<br />tells a <em>story.</em></h1>
          <p className="hero-description">
            Discover the language of Bharatanatyam hand gestures with Abhinaya Darpanam,
            an AI-assisted learning companion for exploring and practicing bharatanatyam mudras.
          </p>
          <div className="hero-actions">
            <Link className="button button--primary" to="/register">Begin your practice <span aria-hidden="true">↗</span></Link>
            <a className="text-link" href="#how-it-works">Discover how it works <span aria-hidden="true">↓</span></a>
          </div>
          <div className="hero-note">
            <span className="hero-note__dot" />
            <span>Created to support the learning of classical dance</span>
          </div>
        </div>

        <div className="hero-art" aria-label="Decorative classical dance inspired artwork">
          <div className="art-orbit art-orbit--outer" />
          <div className="art-orbit art-orbit--inner" />
          <div className="art-disc">
            <img
              src={logo}
              alt="Abhinaya Darpanam logo"
              className="art-disc__logo"
              />
          </div>
          <div className="art-label art-label--top">
            <span className="art-label__small">Explore</span>
            <strong>Classical mudras</strong>
          </div>
          <div className="art-label art-label--bottom">
            <span className="art-label__icon">✦</span>
            <span><strong>Learn through practice</strong><small>One gesture at a time</small></span>
          </div>
          <span className="hero-art__spark hero-art__spark--one">✦</span>
          <span className="hero-art__spark hero-art__spark--two">✧</span>
        </div>
      </section>

      <div className="page-ribbon" aria-hidden="true">
      </div>

      <section className="intro-section section-wrap" id="about">
        <div className="section-heading">
          <p className="eyebrow">A little about us</p>
          <h2>Where tradition<br />meets <em>discovery.</em></h2>
        </div>
        <div className="intro-text">
          <p>
            In Bharatanatyam, a hand gesture can express an idea, a feeling or a whole
            story. Abhinaya Darpanam brings this rich
            vocabulary into a digital learning experience.
          </p>
          <p>
            Our goal is to make mudra exploration more approachable through clear
            references.
          </p>
          <a className="text-link text-link--gold" href="#mudras">Explore the journey <span aria-hidden="true">→</span></a>
        </div>
      </section>

      <section className="how-section" id="how-it-works">
        <div className="section-wrap">
          <div className="section-title-row">
            <div>
              <p className="eyebrow">Your practice, step by step</p>
              <h2>How it <em>works.</em></h2>
            </div>
            <p className="section-side-note">A simple path from observing<br />a gesture to practicing it.</p>
          </div>
          <div className="steps-grid">
            {steps.map((step) => (
              <article className="step-card" key={step.number}>
                <span className="step-number">{step.number}</span>
                <span className="step-rule" />
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="benefits-section section-wrap" id="why-us">
        <div className="benefits-heading">
          <p className="eyebrow">Why Abhinaya Darpanam</p>
          <h2>Made for curious<br /><em>learners.</em></h2>
          <p>Respecting the roots of the art while exploring how technology can support practice.</p>
        </div>
        <div className="benefits-list">
          {benefits.map((benefit, index) => (
            <article className="benefit-item" key={benefit.title}>
              <span className="benefit-mark" aria-hidden="true">{benefit.mark}</span>
              <div>
                <span className="benefit-index">0{index + 1}</span>
                <h3>{benefit.title}</h3>
                <p>{benefit.description}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="closing-section section-wrap">
        <div className="closing-decoration" aria-hidden="true">✧</div>
        <p className="eyebrow">Your learning journey begins here</p>
        <h2>Preserve the art.<br /><em>Perfect the gesture.</em></h2>
        <p>Take your first step into the world of bharatanatyam.</p>
        <div className="closing-actions">
          <Link className="button button--primary" to="/register">Create your account <span aria-hidden="true">↗</span></Link>
          <Link className="text-link" to="/login">Already a member? Sign in</Link>
        </div>
      </section>

      <footer className="site-footer">
        <Link className="brand brand--footer" to="/">
          <img
            src={logo}
            alt="Abhinaya Darpanam logo"
            className="footer-logo"
          />

          <span className="brand-copy">
            <span className="brand-copy__name">Abhinaya Darpanam</span>
            <span className="brand-copy__tag">A journey through mudras</span>
          </span>
        </Link>
          
        <p>Rooted in tradition.</p>
        <span className="footer-copy">© Abhinaya Darpanam</span>
      </footer>
    </main>
  );
}
