import { Link } from 'react-router-dom';
import mudras from '../data/mudras';
import imagelogo from '../assets/practice-images/dance_logo.png';
import logo from '../assets/images/Transparent_logo.png';
import { useEffect, useRef, useState } from 'react';
import { NavLink } from 'react-router-dom';
import './Practice.css';

export default function Practice() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const fileInputRef = useRef(null);

  const [cameraActive, setCameraActive] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const [selectedImage, setSelectedImage] = useState(null);
  const [selectedMudra, setSelectedMudra] = useState('');

  useEffect(() => {
    if (videoRef.current && streamRef.current) {
      videoRef.current.srcObject = streamRef.current;
    }
  }, [cameraActive]);


  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  useEffect(() => {
    if (!selectedImage) return;

    return () => {
      URL.revokeObjectURL(selectedImage);
    };
  }, [selectedImage]);


  async function startCamera() {
    setCameraError('');

    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera access is not supported by this browser.');
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false,
      });

      streamRef.current = stream;
      setCameraActive(true);
      setSelectedImage(null);
    } catch (error) {
      setCameraError(
        error.name === 'NotAllowedError'
          ? 'Camera permission was denied. Allow camera access in your browser settings.'
          : 'Unable to access the camera. Check that it is connected and not being used by another application.'
      );
    }
  }

  function stopCamera() {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    setCameraActive(false);
  }


function handleImageUpload(event) {
  const file = event.target.files?.[0];

  if (!file) return;

  if (!file.type.startsWith('image/')) {
    setCameraError('Please select a valid image file.');
    event.target.value = '';
    return;
  }

  setCameraError('');
  stopCamera();

  setSelectedImage(URL.createObjectURL(file));

  event.target.value = '';
}


  function clearImage() {
    setSelectedImage((previousImage) => {
      if (previousImage) URL.revokeObjectURL(previousImage);
      return null;
    });
  }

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
    <>
        <header className="practice-navbar">
          <div className="practice-brand">
            <div className="practice-brand__seal">
              <img src={logo} alt="Abhinaya Darpanam logo" />
            </div>

            <div>
              <strong>Abhinaya Darpanam</strong>
              <small>PRACTICE DASHBOARD</small>
            </div>
          </div>

          <nav className="practice-nav">
            <NavLink to="/dashboard">Overview</NavLink>
            <NavLink to="/practice" className={({ isActive }) => isActive ? 'is-active' : ''}>
              Practice
            </NavLink>
            <NavLink to="/progress">Progress</NavLink>
            <NavLink to="/profile">Profile</NavLink>
          </nav>

          <div className="practice-user">
            <div className="practice-user__avatar">AD</div>
            <span className="practice-user__name">My account</span>
            <span>⌄</span>
          </div>
        </header>

        <main className="practice-page">
          <section className="practice-layout">
            <div className="practice-main">
              <div className="practice-card">
                <div className="card-heading">
                  <div>
                    <h2>Practice workspace</h2>
                    <p>Use your camera.</p>
                  </div>
                  <img
                    src={imagelogo}
                    alt=""
                    className="workspace-icon-image" />
                </div>

                <div className="practice-preview">
                  {cameraActive ? (
                    <video
                      ref={videoRef}
                      className="camera-video"
                      autoPlay
                      muted
                      playsInline />
                  ) : selectedImage ? (
                    <img
                      src={selectedImage}
                      alt="Selected mudra for practice"
                      className="uploaded-preview" />
                  ) : (
                    <div className="preview-placeholder">
                      <div className="camera-symbol">◎</div>
                      <h3>Your practice preview</h3>
                      <p>
                        Start your camera or upload an image to see your hand
                        gesture here.
                      </p>
                    </div>
                  )}
                </div>

                {cameraError && (
                  <p className="practice-error" role="alert">
                    {cameraError}
                  </p>
                )}

                <div className="practice-actions">
                  {cameraActive ? (
                    <button
                      type="button"
                      className="practice-button secondary-button"
                      onClick={stopCamera}
                    >
                      Stop camera
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="practice-button primary-button"
                      onClick={startCamera}
                    >
                      <span>◎</span> Start camera
                    </button>
                  )}

                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    hidden />

                  {selectedImage && (
                    <button
                      type="button"
                      className="clear-image-button"
                      onClick={clearImage}
                    >
                      Remove image
                    </button>
                  )}
                </div>
              </div>

              <div className="practice-card selection-card">
                <div className="card-heading">
                  <div>
                    <h2>Select a mudra</h2>
                    <p>Choose the gesture you want to practise.</p>
                  </div>
                </div>

                <label htmlFor="mudra-select" className="field-label">
                  Mudra
                </label>

                <select
                  id="mudra-select"
                  className="mudra-select"
                  value={selectedMudra}
                  onChange={(event) => setSelectedMudra(event.target.value)}
                >
                  <option value="">Choose a mudra</option>
                  <option value="pataka">Pataka</option>
                  <option value="tripataka">Tripataka</option>
                  <option value="ardhapataka">Ardhapataka</option>
                  <option value="kartarimukha">Kartarimukha</option>
                  <option value="mayura">Mayura</option>
                </select>
              </div>
            </div>

            <aside className="practice-sidebar">
              <div className="practice-card instructions-card">
                <span className="sidebar-icon">✦</span>
                <h2>Practice guide</h2>
                <p className="sidebar-description">
                  Follow these steps for a better practice session.
                </p>

                <ol className="instruction-list">
                  <li>
                    <span>01</span>
                    <div>
                      <strong>Choose a mudra</strong>
                      <p>Select the hand gesture you want to learn.</p>
                    </div>
                  </li>
                  <li>
                    <span>02</span>
                    <div>
                      <strong>Position your hand</strong>
                      <p>Keep your hand clearly visible in the preview.</p>
                    </div>
                  </li>
                  <li>
                    <span>03</span>
                    <div>
                      <strong>Practise the gesture</strong>
                      <p>Follow the reference and maintain the hand position.</p>
                    </div>
                  </li>
                </ol>
              </div>

              <div className="practice-card recognition-card">
                <span className="recognition-icon">◎</span>
                <h3>Recognition results</h3>
                <p>
                  Mudra recognition will appear here after the AI recognition
                  backend is integrated.
                </p>
                <span className="coming-soon">Integration pending</span>
              </div>
            </aside>
          </section>
        </main>
    </>
  );
}
