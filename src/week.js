// Monday is 0 everywhere in this app. JavaScript's getDay() starts on Sunday.
export const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export const weekdayOf = (date) => (date.getDay() + 6) % 7

export function weekOf(date) {
  return DAYS.map(
    (_, i) => new Date(date.getFullYear(), date.getMonth(), date.getDate() - weekdayOf(date) + i),
  )
}

// "2026-01-31" in local time. toISOString() would give the UTC day, wrong in the evening.
export const isoDay = (date) =>
  [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map((n) => String(n).padStart(2, '0'))
    .join('-')

export const addDays = (date, n) =>
  new Date(date.getFullYear(), date.getMonth(), date.getDate() + n)

// Turns "2026-01-31" into words like "Saturday, January 31".
export const dayName = (iso, options = { weekday: 'long', month: 'long', day: 'numeric' }) =>
  new Date(`${iso}T00:00`).toLocaleDateString('en-CA', options)

export const REPEATS = { weekly: 'Every week', biweekly: 'Every 2 weeks', monthly: 'Every month' }
