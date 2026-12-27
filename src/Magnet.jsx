// Each person gets a magnet colour from their place in the list.
const COLOURS = ['#d8432f', '#2f62b5', '#eda91c', '#3b8a4c', '#8a4fa3', '#e07a9b']

export default function Magnet({ people, personId, size = 18 }) {
  const i = people.findIndex((p) => p.id === personId)
  const colour = i < 0 ? '#8b9694' : COLOURS[i % COLOURS.length]
  return <span className="magnet" style={{ '--c': colour, '--s': `${size}px` }} aria-hidden="true" />
}
