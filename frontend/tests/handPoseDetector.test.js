import test from 'node:test';
import assert from 'node:assert/strict';
import { isStablePose, poseFingerprint } from '../src/utils/handPoseDetector.js';

const hand = (x, handedness = 'left') => ({
  handedness,
  landmarks: Array.from({ length: 21 }, () => [x, 0.5, 0]),
});

test('stable pose detection requires matching hand count and a low landmark delta', () => {
  assert.equal(isStablePose([hand(0.5)], [hand(0.51)]), true);
  assert.equal(isStablePose([hand(0.5)], [hand(0.6)]), false);
  assert.equal(isStablePose([hand(0.5)], [hand(0.5), hand(0.8, 'right')]), false);
});

test('stable fingerprints distinguish hands and pose changes', () => {
  assert.notEqual(poseFingerprint([hand(0.5)]), poseFingerprint([hand(0.6)]));
  assert.notEqual(poseFingerprint([hand(0.5)]), poseFingerprint([hand(0.5, 'right')]));
});
