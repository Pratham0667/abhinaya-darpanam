import authService from '../services/authService';

export default function Profile() {
  const user = authService.getUser();
  const name = [
    user?.name,
    user?.username,
    user?.userName,
    user?.fullName,
    user?.displayName,
  ].find((value) => typeof value === 'string' && value.trim())?.trim();
  const email = typeof user?.email === 'string' ? user.email.trim() : '';

  return (
    <div style={{ padding: '30px', fontFamily: 'Arial' }}>
      <h1>My Profile</h1>
      <p>Manage your Abhinaya Darpanam account.</p>

      <p>Name: {name || 'Not set'}</p>
      <p>Email: {email || 'Not set'}</p>
    </div>
  );
}
