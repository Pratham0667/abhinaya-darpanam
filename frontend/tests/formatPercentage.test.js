import test from 'node:test';
import assert from 'node:assert/strict';
import { formatPercentage } from '../src/utils/formatPercentage.js';

test('formats similarity fractions as percentages with two decimals', () => {
  assert.equal(formatPercentage(0.9987), '99.87%');
  assert.equal(formatPercentage(0.9505827), '95.06%');
  assert.equal(formatPercentage(0.5), '50.00%');
});

test('formats percentage-unit values without converting them again', () => {
  assert.equal(formatPercentage(98.765, 'percentage'), '98.77%');
  assert.equal(formatPercentage(99.87), '—');
});

test('returns a placeholder for missing and invalid values', () => {
  assert.equal(formatPercentage(null), '—');
  assert.equal(formatPercentage(undefined), '—');
  assert.equal(formatPercentage(Number.NaN), '—');
  assert.equal(formatPercentage(Infinity), '—');
  assert.equal(formatPercentage(-0.1), '—');
  assert.equal(formatPercentage(1.1), '—');
});
