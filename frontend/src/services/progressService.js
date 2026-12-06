import api from './api';

export async function getProgress() {
  return api.get('/api/progress');
}
