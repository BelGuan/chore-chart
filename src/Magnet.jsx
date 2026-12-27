// Each person gets a magnet colour from their place in the list.
const COLOURS = ['#d8432f', '#2f62b5', '#eda91c', '#3b8a4c', '#8a4fa3', '#e07a9b']

export default function Magnet({ people, personId, size = 18 }) {
  const i = people.findIndex((p) => p.id === personId)
  const colour = i < 0 ? '#8b9694' : COLOURS[i % COLOURS.length]
  return <span className="magnet" style={{ '--c': colour, '--s': `${size}px` }} aria-hidden="true" />
}

// The gold star an approved chore gets.
export function Star() {
  return (
    <svg className="star" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 1.8l3 6.6 7.2.8-5.4 4.9 1.5 7.1L12 17.6l-6.3 3.6 1.5-7.1L1.8 9.2 9 8.4z" />
    </svg>
  )
}
