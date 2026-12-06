export function getRecognitionRequestErrorMessage(error) {
  if (error?.name === 'TimeoutError') {
    return 'Recognition timed out while waiting for the server. It may still finish processing; check practice history before trying again. Your camera is still active.';
  }

  if (error?.name === 'AbortError') {
    return 'The recognition request was cancelled. Your camera is still active.';
  }

  if (error?.status === 401 || error?.status === 403) {
    return 'Authentication failed or expired. Sign in again before practising.';
  }

  if (error?.status === 400 || error?.status === 413 || error?.status === 422) {
    return `The recognition request was rejected as invalid: ${
      error.message || `HTTP ${error.status}`
    }`;
  }

  if (error?.status === 404 || error?.status === 409) {
    return 'This practice session is missing or no longer active. Start a new practice session.';
  }

  if (error?.status >= 500) {
    return `The recognition server returned an error (HTTP ${error.status}). Your camera is still active; press Continue to retry once.`;
  }

  if (
    error?.name === 'TypeError' ||
    /failed to fetch|networkerror|load failed/i.test(error?.message || '')
  ) {
    return 'Could not reach the recognition server. Check your connection, API URL and backend availability. Your camera is still active; retry only after checking whether the attempt was saved.';
  }

  return error?.message || 'Recognition failed. Your camera is still active.';
}
