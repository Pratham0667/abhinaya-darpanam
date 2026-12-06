import api from './api';

const RECOGNITION_REQUEST_TIMEOUT_MS = 30000;

export async function extractHandLandmarks(imageBlob, options = {}) {
  const formData = new FormData();
  formData.append('image', imageBlob, 'webcam-frame.jpg');
  return api.upload('/api/hand-landmarks', formData, options);
}

export async function getMudras() {
  return api.get('/api/mudras');
}

export async function startSession(mode, targetMudraId = null) {
  return api.post('/api/practice/sessions', {
    mode,
    ...(targetMudraId ? { target_mudra_id: targetMudraId } : {}),
  });
}

export async function submitRecognition(
  sessionId,
  landmarks,
  { detectedHandCount = 1, ...options } = {},
) {
  return api.post(
    `/api/practice/sessions/${sessionId}/recognitions`,
    { landmarks, detected_hand_count: detectedHandCount },
    options
  );
}

export async function submitRecognitionWindow(sessionId, frames) {
  const formData = new FormData();
  frames.forEach((frame, index) => {
    formData.append('frames', frame, `webcam-frame-${index + 1}.jpg`);
  });
  return api.upload(
    `/api/practice/sessions/${sessionId}/recognitions/stabilized`,
    formData,
    { timeoutMs: RECOGNITION_REQUEST_TIMEOUT_MS },
  );
}

export async function completeSession(sessionId) {
  return api.patch(`/api/practice/sessions/${sessionId}/complete`);
}

export async function cancelSession(sessionId) {
  return api.patch(`/api/practice/sessions/${sessionId}/cancel`);
}

export async function getSessionRecognitions(sessionId) {
  return api.get(`/api/practice/sessions/${sessionId}/recognitions`);
}

export async function getSessions() {
  return api.get('/api/practice/sessions');
}
