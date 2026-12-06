import logo from '../assets/images/Transparent_logo.png';
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import './Profile.css';

// Profile page combines account details with editable profile preferences.
function Profile() {
  const navigate = useNavigate();

  const [activeSection, setActiveSection] = useState('overview');
  const [isEditing, setIsEditing] = useState(false);

  // Profile information
  const [profile, setProfile] = useState({
    fullName: '',
    email: '',
    danceForm: '',
    experienceLevel: '',
    yearsOfPractice: '',
  });

  const [savedProfile, setSavedProfile] = useState({ ...profile });

  // Profile image
  const [profileImage, setProfileImage] = useState('');
  const [savedProfileImage, setSavedProfileImage] = useState('');

  const [savedMessage, setSavedMessage] = useState('');

  // Password state
  const [passwords, setPasswords] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  });

  const [showPasswords, setShowPasswords] = useState({
    current: false,
    new: false,
    confirm: false,
  });

  const [passwordMessage, setPasswordMessage] = useState('');
  const [passwordError, setPasswordError] = useState('');

  // Privacy preferences
  const [privacy, setPrivacy] = useState({
    profileVisibility: false,
    practiceHistory: false,
    emailNotifications: true,
  });

  // Profile form
  const handleChange = (event) => {
    const { name, value } = event.target;

    // Update the in-progress profile copy without changing the saved copy.
    setProfile((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  // Profile image upload
  const handleImageUpload = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!file.type.startsWith('image/')) {
      alert('Please select a valid image.');
      event.target.value = '';
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      alert('Image size must be less than 5 MB.');
      event.target.value = '';
      return;
    }

    const reader = new FileReader();

    reader.onload = () => {
      setProfileImage(reader.result);
    };

    reader.onerror = () => {
      alert('Unable to read the selected image.');
    };

    reader.readAsDataURL(file);
    event.target.value = '';
  };

  // Save profile
  const handleSave = (event) => {
    event.preventDefault();

    // Copy the edit form into saved state so cancel can restore the last saved values.
    setSavedProfile({ ...profile });
    setSavedProfileImage(profileImage);

    setIsEditing(false);
    setSavedMessage('Changes saved in this session.');

  };

  // Cancel profile editing
  const handleCancel = () => {
    // Revert unsaved edits and return the profile to read-only mode.
    setProfile({ ...savedProfile });
    setProfileImage(savedProfileImage);

    setIsEditing(false);
    setSavedMessage('');
  };

  // Password fields
  const handlePasswordChange = (event) => {
    const { name, value } = event.target;

    setPasswords((previous) => ({
      ...previous,
      [name]: value,
    }));

    setPasswordError('');
    setPasswordMessage('');
  };

  // Show or hide password
  const togglePasswordVisibility = (field) => {
    setShowPasswords((previous) => ({
      ...previous,
      [field]: !previous[field],
    }));
  };

  // Password validation
  const handlePasswordSubmit = (event) => {
    event.preventDefault();

    // Validate required fields before checking password length and matches.
    const {
      currentPassword,
      newPassword,
      confirmPassword,
    } = passwords;

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError('Please fill in all password fields.');
      return;
    }

    if (newPassword.length < 8) {
      setPasswordError(
        'New password must contain at least 8 characters.'
      );
      return;
    }

    if (newPassword === currentPassword) {
      setPasswordError(
        'New password must be different from your current password.'
      );
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError('New passwords do not match.');
      return;
    }

    // Backend password endpoint has not yet been connected.
    setPasswordError(
      'Password validation passed. Connect the backend to update your password.'
    );
  };

  // Privacy preferences
  const handlePrivacyChange = (event) => {
    const { name, checked } = event.target;

    // Update one privacy option while preserving every other preference.
    setPrivacy((previous) => ({
      ...previous,
      [name]: checked,
    }));
  };

  // Navigation
  const handleMenuClick = (section) => {
    // Feedback is routed to a separate page; other menu items switch local sections.
    if (section === 'feedback') {
      navigate('/feedback');
      return;
    }

    setActiveSection(section);
    setIsEditing(false);
    setSavedMessage('');
  };

  // Logout
  const handleLogout = () => {
    const confirmed = window.confirm(
      'Are you sure you want to logout?'
    );

    if (confirmed) {
      // Replace with your existing authentication logout logic
      // when backend integration is completed.
      navigate('/login');
    }
  };

  const menuItems = [
    { id: 'overview', label: 'Profile Page', icon: '♙' },
    { id: 'personal', label: 'Personal Information', icon: '♙' },
    { id: 'settings', label: 'Account Settings', icon: '⚙' },
    { id: 'feedback', label: 'Feedback & Suggestions', icon: '◯' },
  ];

  const passwordFields = [
    {
      name: 'currentPassword',
      label: 'Current Password',
      visibility: 'current',
    },
    {
      name: 'newPassword',
      label: 'New Password',
      visibility: 'new',
    },
    {
      name: 'confirmPassword',
      label: 'Confirm New Password',
      visibility: 'confirm',
    },
  ];

  return (
    <div className="profile-page">

      {/* HEADER */}
      <header className="profile-header">

        <div className="profile-brand">
          <img
            src={logo}
            alt="Abhinaya Darpanam"
            className="profile-logo"
          />

          <div className="profile-brand-text">
            <h2>Abhinaya Darpanam</h2>
            <span>PROFILE DASHBOARD</span>
          </div>
        </div>

        <button
          className="profile-dashboard-btn"
          onClick={() => navigate('/dashboard')}
        >
          Overview
        </button>

      </header>

      {/* MAIN */}
      <main className="profile-main">

        <div className="profile-title-area">
          <span className="profile-eyebrow">
            YOUR ACCOUNT
          </span>

          <h1 className="profile-heading">
            My <span>Profile</span>
          </h1>

          <p>Manage your personal information and account settings.</p>
        </div>

        <div className="profile-layout">

          {/* SIDEBAR */}
          <aside className="profile-sidebar">

            {menuItems.map((item) => (
              <button
                key={item.id}
                className={`profile-menu-item ${
                  activeSection === item.id ? 'active' : ''
                }`}
                onClick={() => handleMenuClick(item.id)}
              >
                <span className="profile-menu-icon">
                  {item.icon}
                </span>

                {item.label}
              </button>
            ))}

            <button
              className="profile-menu-item logout-item"
              onClick={handleLogout}
            >
              <span className="profile-menu-icon">⇥</span>
              Logout
            </button>

          </aside>

          {/* CONTENT */}
          <section className="profile-content">

            {/* USER HEADER */}
            <div className="profile-user-card">

              <div className="profile-avatar-wrapper">

                <label
                  className="profile-avatar-upload"
                  title="Upload profile picture"
                >
                  <div className="profile-avatar">

                    {profileImage ? (
                      <img
                        src={profileImage}
                        alt="User profile"
                        className="profile-avatar-image"
                      />
                    ) : (
                      <span className="profile-avatar-placeholder">
                        <span>+</span>
                        Add Photo
                      </span>
                    )}

                  </div>

                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    hidden
                  />
                </label>

                <label className="profile-upload-btn">
                  Change Photo

                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    hidden
                  />
                </label>

              </div>

              <div className="profile-user-details">
                <h2>{profile.fullName || 'Your Profile'}</h2>
                <p>{profile.email || 'Add your email address'}</p>
              </div>

              {activeSection !== 'settings' && (
                <button
                  className="profile-edit-btn"
                  onClick={() => {
                    setActiveSection('personal');
                    setIsEditing(true);
                  }}
                >
                  ✎ Edit Profile
                </button>
              )}

            </div>

            {/* OVERVIEW */}
            {activeSection === 'overview' && (
              <div className="profile-section">

                <h2>Profile Overview</h2>

                <p className="profile-description">
                  Your personal and dance practice information.
                </p>

                <div className="profile-overview-grid">

                  <div className="profile-info-card">
                    <span>Dance Form</span>
                    <strong>{profile.danceForm || 'Not added yet'}</strong>
                  </div>

                  <div className="profile-info-card">
                    <span>Experience Level</span>
                    <strong>
                      {profile.experienceLevel || 'Not added yet'}
                    </strong>
                  </div>

                  <div className="profile-info-card">
                    <span>Years of Practice</span>
                    <strong>
                      {profile.yearsOfPractice || 'Not added yet'}
                    </strong>
                  </div>

                </div>

                <button
                  className="profile-primary-btn"
                  onClick={() => {
                    setActiveSection('personal');
                    setIsEditing(true);
                  }}
                >
                  Complete Your Profile
                </button>

              </div>
            )}

            {/* PERSONAL INFORMATION */}
            {activeSection === 'personal' && (
              <div className="profile-section">

                <h2>Personal Information</h2>

                <p className="profile-description">
                  Update your personal and dance-related details.
                </p>

                <form onSubmit={handleSave}>

                  <div className="profile-form-grid">

                    <div className="profile-form-group">
                      <label htmlFor="fullName">Full Name</label>

                      <input
                        id="fullName"
                        name="fullName"
                        type="text"
                        value={profile.fullName}
                        onChange={handleChange}
                        placeholder="Enter your full name"
                        disabled={!isEditing}
                        required
                      />
                    </div>

                    <div className="profile-form-group">
                      <label htmlFor="email">Email Address</label>

                      <input
                        id="email"
                        name="email"
                        type="email"
                        value={profile.email}
                        onChange={handleChange}
                        placeholder="Enter your email address"
                        disabled={!isEditing}
                        required
                      />
                    </div>

                    <div className="profile-form-group">
                      <label htmlFor="danceForm">Dance Form</label>

                      <input
                        id="danceForm"
                        name="danceForm"
                        type="text"
                        value={profile.danceForm}
                        onChange={handleChange}
                        placeholder="Enter your dance form"
                        disabled={!isEditing}
                      />
                    </div>

                    <div className="profile-form-group">
                      <label htmlFor="experienceLevel">
                        Experience Level
                      </label>

                      <select
                        id="experienceLevel"
                        name="experienceLevel"
                        value={profile.experienceLevel}
                        onChange={handleChange}
                        disabled={!isEditing}
                      >
                        <option value="">Select experience level</option>
                        <option value="Beginner">Beginner</option>
                        <option value="Intermediate">Intermediate</option>
                        <option value="Advanced">Advanced</option>
                      </select>
                    </div>

                    <div className="profile-form-group">
                      <label htmlFor="yearsOfPractice">
                        Years of Practice
                      </label>

                      <select
                        id="yearsOfPractice"
                        name="yearsOfPractice"
                        value={profile.yearsOfPractice}
                        onChange={handleChange}
                        disabled={!isEditing}
                      >
                        <option value="">Select years of practice</option>
                        <option value="Less than 1 year">Less than 1 year</option>
                        <option value="1 - 2 years">1 - 2 years</option>
                        <option value="3 - 5 years">3 - 5 years</option>
                        <option value="5 - 10 years">5 - 10 years</option>
                        <option value="More than 10 years">
                          More than 10 years
                        </option>
                      </select>
                    </div>

                  </div>

                  {savedMessage && (
                    <p className="profile-success-message">
                      {savedMessage}
                    </p>
                  )}

                  {isEditing && (
                    <div className="profile-form-actions">

                      <button
                        type="button"
                        className="profile-cancel-btn"
                        onClick={handleCancel}
                      >
                        Cancel
                      </button>

                      <button
                        type="submit"
                        className="profile-save-btn"
                      >
                        Save Changes
                      </button>

                    </div>
                  )}

                </form>

              </div>
            )}

            {/* ACCOUNT SETTINGS */}
            {activeSection === 'settings' && (
              <div className="profile-section">

                <h2>Account Settings</h2>

                <p className="profile-description">
                  Manage your password and privacy preferences.
                </p>

                {/* PASSWORD */}
                <div className="profile-settings-block">

                  <div className="profile-settings-heading">
                    <span className="profile-settings-icon">♧</span>

                    <div>
                      <h3>Password & Security</h3>
                      <p>Update your account password.</p>
                    </div>
                  </div>

                  <form
                    className="profile-password-form"
                    onSubmit={handlePasswordSubmit}
                  >

                    {passwordFields.map((field) => (
                      <div
                        className="profile-form-group"
                        key={field.name}
                      >
                        <label htmlFor={field.name}>
                          {field.label}
                        </label>

                        <div className="profile-password-input">
                          <input
                            id={field.name}
                            type={
                              showPasswords[field.visibility]
                                ? 'text'
                                : 'password'
                            }
                            name={field.name}
                            value={passwords[field.name]}
                            onChange={handlePasswordChange}
                            placeholder={`Enter ${field.label.toLowerCase()}`}
                            autoComplete="off"
                            required
                          />

                          <button
                            type="button"
                            className="password-toggle"
                            onClick={() =>
                              togglePasswordVisibility(field.visibility)
                            }
                            aria-label={
                              showPasswords[field.visibility]
                                ? 'Hide password'
                                : 'Show password'
                            }
                          >
                            {showPasswords[field.visibility] ? 'Hide' : 'Show'}
                          </button>
                        </div>
                      </div>
                    ))}

                    <p className="profile-password-hint">
                      Use at least 8 characters for your new password.
                    </p>

                    {passwordError && (
                      <p className="profile-error-message">
                        {passwordError}
                      </p>
                    )}

                    {passwordMessage && (
                      <p className="profile-success-message">
                        {passwordMessage}
                      </p>
                    )}

                    <button
                      type="submit"
                      className="profile-save-btn"
                    >
                      Update Password
                    </button>

                  </form>

                </div>

                {/* PRIVACY */}
                <div className="profile-settings-block">

                  <div className="profile-settings-heading">
                    <span className="profile-settings-icon">◉</span>

                    <div>
                      <h3>Privacy Settings</h3>
                      <p>Manage your account preferences.</p>
                    </div>
                  </div>

                  <div className="profile-privacy-list">

                    <label className="profile-privacy-item">
                      <div>
                        <strong>Profile Visibility</strong>
                        <p>Allow your profile to be visible to others.</p>
                      </div>

                      <input
                        type="checkbox"
                        name="profileVisibility"
                        checked={privacy.profileVisibility}
                        onChange={handlePrivacyChange}
                      />

                    </label>

                    <label className="profile-privacy-item">
                      <div>
                        <strong>Practice History</strong>
                        <p>Allow your practice activity to be visible.</p>
                      </div>

                      <input
                        type="checkbox"
                        name="practiceHistory"
                        checked={privacy.practiceHistory}
                        onChange={handlePrivacyChange}
                      />

                    </label>

                    <label className="profile-privacy-item">
                      <div>
                        <strong>Email Notifications</strong>
                        <p>Receive account-related email notifications.</p>
                      </div>

                      <input
                        type="checkbox"
                        name="emailNotifications"
                        checked={privacy.emailNotifications}
                        onChange={handlePrivacyChange}
                      />

                    </label>

                  </div>

                </div>

              </div>
            )}

          </section>

        </div>

      </main>

    </div>
  );
}

export default Profile;
