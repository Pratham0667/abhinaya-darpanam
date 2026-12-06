import test from 'node:test';
import assert from 'node:assert/strict';
import { withRequestTimeout } from '../src/utils/requestTimeout.js';

test('passes through successful request results', async () => {
  const result = await withRequestTimeout(100, async () => 'response');
  assert.equal(result, 'response');
});

test('rejects a slow request with a distinct timeout error', async () => {
  await assert.rejects(
    withRequestTimeout(
      5,
      (signal) => new Promise((resolve, reject) => {
        signal.addEventListener('abort', () => reject(new Error('aborted')));
      }),
    ),
    (error) => error.name === 'TimeoutError',
  );
});
