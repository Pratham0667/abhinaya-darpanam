import test from 'node:test';
import assert from 'node:assert/strict';
import { getRecognitionRequestErrorMessage } from '../src/utils/recognitionRequestError.js';

test('formats timeout, network, authentication, payload, session and server errors distinctly', () => {
  assert.match(
    getRecognitionRequestErrorMessage({ name: 'TimeoutError' }),
    /timed out/i,
  );
  assert.match(
    getRecognitionRequestErrorMessage(new TypeError('Failed to fetch')),
    /Could not reach the recognition server/i,
  );
  assert.match(
    getRecognitionRequestErrorMessage({ status: 401 }),
    /Authentication failed or expired/i,
  );
  assert.match(
    getRecognitionRequestErrorMessage({ status: 422, message: 'Bad landmarks' }),
    /rejected as invalid.*Bad landmarks/i,
  );
  assert.match(
    getRecognitionRequestErrorMessage({ status: 404 }),
    /session is missing or no longer active/i,
  );
  assert.match(
    getRecognitionRequestErrorMessage({ status: 503 }),
    /server returned an error/i,
  );
});
