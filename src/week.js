// Monday is 0 everywhere in this app. JavaScript's getDay() starts on Sunday.
export const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export const weekdayOf = (date) => (date.getDay() + 6) % 7

export function weekOf(date) {
  return DAYS.map(
    (_, i) => new Date(date.getFullYear(), date.getMonth(), date.getDate() - weekdayOf(date) + i),
  )
}
