import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import './Feedback.css';

// Feedback form validates the selected rating before showing a submission confirmation.
export default function Feedback() {
  const navigate = useNavigate();

  const [rating, setRating] = useState(0);
  const [category, setCategory] = useState('');
  const [message, setMessage] = useState('');
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = (event) => {
    event.preventDefault();

    // Require a rating, category and written message before submitting.
    if (!rating) {
      setError('Please select a rating.');
      return;
    }

    if (!category) {
      setError('Please select a feedback category.');
      return;
    }

    if (!message.trim()) {
      setError('Please enter your feedback.');
      return;
    }

    // Frontend-only submission for now.
    
    setError('');
    setSubmitted(true);
  };

  return (
    <div className="feedback-page">
      <header className="feedback-header">
        <button
          className="feedback-back-btn"
          onClick={() => navigate(-1)}
          type="button"
        >
          ← Back
        </button>

        <span className="feedback-brand">ABHINAYA DARPANAM</span>
      </header>

      <main className="feedback-container">
        <div className="feedback-heading">
          <span className="feedback-eyebrow">YOUR VOICE MATTERS</span>
          <h1>Share Your Feedback</h1>
          <p>
            Help us improve your Bharatanatyam learning experience.
            Your suggestions help us make Abhinaya Darpanam better.
          </p>
        </div>

        {submitted ? (
          <div className="feedback-success">
            <div className="success-icon">✓</div>
            <h2>Thank You!</h2>
            <p>Your feedback has been recorded in this session.</p>

            <button
              className="feedback-submit-btn"
              onClick={() => {
                setRating(0);
                setCategory('');
                setMessage('');
                setSubmitted(false);
              }}
            >
              Submit Another Feedback
            </button>
          </div>
        ) : (
          <form className="feedback-card" onSubmit={handleSubmit}>
            <section className="feedback-section">
              <h2>How was your experience?</h2>
              <p className="feedback-hint">
                Select a rating that describes your experience.
              </p>

              <div className="rating-container">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    className={`rating-star ${
                      rating >= star ? 'active' : ''
                    }`}
                    onClick={() => setRating(star)}
                    aria-label={`Rate ${star} out of 5`}
                    aria-pressed={rating === star}
                  >
                    ★
                  </button>
                ))}
              </div>

              <div className="rating-label">
                {rating === 0 && 'Select your rating'}
                {rating === 1 && 'Poor'}
                {rating === 2 && 'Fair'}
                {rating === 3 && 'Good'}
                {rating === 4 && 'Very Good'}
                {rating === 5 && 'Excellent'}
              </div>
            </section>

            <div className="feedback-divider" />

            <section className="feedback-section">
              <label htmlFor="feedback-category">
                Feedback Category
              </label>

              <select
                id="feedback-category"
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              >
                <option value="">Select a category</option>
                <option value="Overall Experience">Overall Experience</option>
                <option value="Mudra Recognition">Mudra Recognition Accuracy</option>
                <option value="AI Feedback">AI Corrective Feedback</option>
                <option value="Practice">Practice Sessions</option>
                <option value="UI/UX">UI/UX and Design</option>
                <option value="Bug Report">Report a Bug</option>
                <option value="Suggestion">Suggestions</option>
              </select>
            </section>

            <section className="feedback-section">
              <label htmlFor="feedback-message">
                Tell us more
              </label>

              <textarea
                id="feedback-message"
                placeholder="Share your thoughts, suggestions or issues..."
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                maxLength={1000}
                rows={6}
              />

              <div className="feedback-character-count">
                {message.length}/1000 characters
              </div>
            </section>

            {error && (
              <p className="feedback-error" role="alert">
                {error}
              </p>
            )}

            <button type="submit" className="feedback-submit-btn">
              Submit Feedback <span>→</span>
            </button>
          </form>
        )}
      </main>
    </div>
  );
}

