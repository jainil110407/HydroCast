export function formatLocalTime(value, options = {}) {
  if (!value) return 'Unavailable'
  return new Intl.DateTimeFormat('en-IN', {
    dateStyle: 'medium',
    timeStyle: 'short',
    timeZone: 'Asia/Kolkata',
    ...options,
  }).format(new Date(value))
}

export function formatTime(value) {
  if (!value) return 'Unavailable'
  return new Intl.DateTimeFormat('en-IN', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Kolkata',
  }).format(new Date(value))
}

export function formatNumber(value, options = {}) {
  return typeof value === 'number'
    ? new Intl.NumberFormat('en-IN', options).format(value)
    : 'Unavailable'
}
