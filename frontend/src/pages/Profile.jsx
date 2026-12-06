import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import logo from '../assets/images/Transparent_logo.png';
import authService from '../services/authService';
import { useAuth } from '../hooks/useAuth';
import {
  getProfile,
  removeProfilePhoto,
  updatePassword,
  updateProfile,
  uploadProfilePhoto,
} from '../services/profileService';
import './Profile.css';

export default function Profile() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const fileRef = useRef(null);
  const [profile, setProfile] = useState(null);
  const [fullName, setFullName] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [photoPreview, setPhotoPreview] = useState('');
  const [photoFile, setPhotoFile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    getProfile()
      .then((data) => {
        if (!active) return;
        setProfile(data.profile);
        setFullName(data.profile.full_name || '');
        setPhotoPreview(data.profile.avatar_url || '');
      })
      .catch((requestError) => {
        if (active) setError(requestError.message || 'Unable to load profile.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    return () => {
      if (photoPreview?.startsWith('blob:')) URL.revokeObjectURL(photoPreview);
    };
  }, [photoPreview]);

  function handleLogout() {
    logout();
    navigate('/login', { replace: true });
  }

  function handlePhotoSelection(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      setError('Only JPEG, PNG and WebP photos are allowed.');
      event.target.value = '';
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setError('Profile photo must be 5 MB or smaller.');
      event.target.value = '';
      return;
    }
    setError('');
    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));
  }

  async function saveProfile(event) {
    event.preventDefault();
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const response = await updateProfile(fullName);
      authService.updateCachedUser(response.profile);
      setProfile(response.profile);

      if (photoFile) {
        const photoResponse = await uploadProfilePhoto(photoFile);
        const updatedProfile = {
          ...response.profile,
          avatar_url: photoResponse.avatar_url,
        };
        authService.updateCachedUser(updatedProfile);
        setProfile(updatedProfile);
        setPhotoPreview(photoResponse.avatar_url);
        setPhotoFile(null);
      }
      setMessage('Profile updated successfully.');
    } catch (requestError) {
      setError(requestError.message || 'Unable to update profile.');
    } finally {
      setSaving(false);
    }
  }

  async function removePhoto() {
    setSaving(true);
    setError('');
    setMessage('');
    try {
      const response = await removeProfilePhoto();
      const updatedProfile = { ...profile, avatar_url: response.avatar_url };
      authService.updateCachedUser(updatedProfile);
      setProfile(updatedProfile);
      setPhotoPreview('');
      setPhotoFile(null);
      setMessage('Profile photo removed.');
    } catch (requestError) {
      setError(requestError.message || 'Unable to remove profile photo.');
    } finally {
      setSaving(false);
    }
  }

  async function savePassword(event) {
    event.preventDefault();
    setError('');
    setMessage('');
    if (newPassword.length < 8) {
      setError('Password must contain at least 8 characters.');
      return;
    }
    if (newPassword !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }
    setSaving(true);
    try {
      const response = await updatePassword(newPassword);
      setNewPassword('');
      setConfirmPassword('');
      setMessage(response.message || 'Password updated successfully.');
    } catch (requestError) {
      setError(requestError.message || 'Unable to update password.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="profile-page">
      <header className="profile-header">
        <div className="profile-brand">
          <img src={logo} alt="Abhinaya Darpanam" className="profile-logo" />
          <div className="profile-brand-text">
            <h2>Abhinaya Darpanam</h2>
            <span>PROFILE DASHBOARD</span>
          </div>
        </div>
        <button className="profile-dashboard-btn" type="button" onClick={() => navigate('/dashboard')}>
          Overview
        </button>
      </header>

      <main className="profile-main">
        <div className="profile-title-area">
          <span className="profile-eyebrow">YOUR ACCOUNT</span>
          <h1 className="profile-heading">My <span>Profile</span></h1>
        </div>

        {loading ? (
          <p role="status">Loading profile...</p>
        ) : (
          <div className="profile-layout">
            <aside className="profile-sidebar">
              <button className="profile-menu-item active" type="button">Profile Page</button>
              <button className="profile-menu-item" type="button" onClick={() => navigate('/progress')}>Practice Progress</button>
              <button className="profile-menu-item" type="button" onClick={() => navigate('/feedback')}>Feedback</button>
              <button className="profile-menu-item logout-item" type="button" onClick={handleLogout}>Logout</button>
            </aside>

            <section className="profile-content">
              {message && <p className="profile-success" role="status">{message}</p>}
              {error && <p className="profile-error" role="alert">{error}</p>}

              <div className="profile-user-card">
                <div className="profile-avatar-wrapper">
                  <div className="profile-avatar">
                    {photoPreview ? (
                      <img src={photoPreview} alt="Profile" className="profile-avatar-image" />
                    ) : (
                      <span className="profile-avatar-placeholder">
                        {(fullName || 'A').slice(0, 1).toUpperCase()}
                      </span>
                    )}
                  </div>
                  <input
                    ref={fileRef}
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    onChange={handlePhotoSelection}
                    hidden
                  />
                  <button type="button" className="profile-upload-btn" onClick={() => fileRef.current?.click()}>
                    Change Photo
                  </button>
                  {photoPreview && (
                    <button type="button" className="profile-remove-btn" onClick={removePhoto} disabled={saving}>
                      Remove Photo
                    </button>
                  )}
                </div>
                <div className="profile-user-details">
                  <h2>{profile?.full_name || 'Authenticated user'}</h2>
                  <p>{profile?.email || 'No email available'}</p>
                  {profile?.email_verified && <span className="profile-verified">Email verified</span>}
                </div>
              </div>

              <form className="profile-section" onSubmit={saveProfile}>
                <h2>Personal Information</h2>
                <label htmlFor="profile-full-name">Full name</label>
                <input
                  id="profile-full-name"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  minLength={1}
                  maxLength={100}
                  autoComplete="name"
                />
                <label htmlFor="profile-email">Email</label>
                <input id="profile-email" value={profile?.email || ''} readOnly />
                <div className="profile-form-actions">
                  <button type="button" className="profile-secondary-btn" onClick={() => {
                    setFullName(profile.full_name || '');
                    setPhotoPreview(profile.avatar_url || '');
                    setPhotoFile(null);
                  }}>
                    Cancel
                  </button>
                  <button type="submit" className="profile-primary-btn" disabled={saving}>
                    {saving ? 'Saving...' : 'Save Changes'}
                  </button>
                </div>
              </form>

              <form className="profile-section" onSubmit={savePassword}>
                <h2>Password</h2>
                <label htmlFor="profile-new-password">New password</label>
                <input
                  id="profile-new-password"
                  type="password"
                  value={newPassword}
                  onChange={(event) => setNewPassword(event.target.value)}
                  autoComplete="new-password"
                  minLength={8}
                />
                <label htmlFor="profile-confirm-password">Confirm new password</label>
                <input
                  id="profile-confirm-password"
                  type="password"
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  autoComplete="new-password"
                  minLength={8}
                />
                <button type="submit" className="profile-primary-btn" disabled={saving}>
                  Update Password
                </button>
              </form>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
