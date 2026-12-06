const DISPLAY_PLACEHOLDER = '—';

export function formatPercentage(value, scale = 'fraction') {
  if (typeof value !== 'number' || !Number.isFinite(value)) {
    return DISPLAY_PLACEHOLDER;
  }

  if (scale === 'fraction') {
    if (value < 0 || value > 1) return DISPLAY_PLACEHOLDER;
    return `${(value * 100).toFixed(2)}%`;
  }

  if (scale === 'percentage') {
    if (value < 0 || value > 100) return DISPLAY_PLACEHOLDER;
    return `${value.toFixed(2)}%`;
  }

  return DISPLAY_PLACEHOLDER;
}
