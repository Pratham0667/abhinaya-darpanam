import test from 'node:test';
import assert from 'node:assert/strict';
import { drawCameraFrame } from '../src/utils/cameraFrame.js';

test('camera capture preserves source orientation for landmark extraction', () => {
  const calls = [];
  const context = {
    drawImage: (...args) => calls.push(['drawImage', ...args]),
  };
  const video = {};
  const sourceRect = { x: 8, y: 0, width: 624, height: 480 };

  drawCameraFrame(context, video, sourceRect, 624, 480);

  assert.deepEqual(calls, [
    ['drawImage', video, 8, 0, 624, 480, 0, 0, 624, 480],
  ]);
});
