import api from './api';

export async function getProfile() {
  return api.get('/api/auth/profile');
}

export async function updateProfile(fullName) {
  return api.patch('/api/auth/profile', { full_name: fullName });
}

export async function updatePassword(newPassword) {
  return api.patch('/api/auth/password', { new_password: newPassword });
}

export async function uploadProfilePhoto(file) {
  const formData = new FormData();
  formData.append('photo', file);
  return api.upload('/api/auth/profile/photo', formData);
}

export async function removeProfilePhoto() {
  return api.delete('/api/auth/profile/photo');
}
