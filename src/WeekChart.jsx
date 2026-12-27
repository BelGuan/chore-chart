import { photoUrl } from './api.js'
import Magnet, { Star } from './Magnet.jsx'
import { DAYS, isoDay, weekdayOf, weekOf } from './week.js'

const STATUS = { waiting: 'being checked', approved: 'done', returned: 'sent back' }

// Everyone's week on one calendar, one block per person. It looks the same for everybody.
export default function WeekChart({ now, people, me, chores, proofFor, onEdit, onAdd, onOpenProof }) {
  const today = weekdayOf(now)
  const week = weekOf(now)
  const anyone = { id: null, name: 'Anyone' }
  const blocks = [me, ...people.filter((p) => p.id !== me.id)]
  if (me.is_admin || chores.some((c) => c.person_id === null)) blocks.push(anyone)

  // The backend checks this too. Here it only decides which chores say "Edit".
  const canEdit = (c) =>
    me.is_admin || (c.person_id === me.id && [null, me.id].includes(c.added_by_id))

  function addLabel(person) {
    if (person.id === me.id) return 'Add a chore for yourself'
    return `Add a chore for ${person.id === null ? 'anyone' : person.name}`
  }

  return (
    <section className="paper chart" aria-labelledby="week">
      <h2 id="week">Everyone’s week</h2>
      <table>
        <thead>
          <tr>
            <td />
            {week.map((date, i) => (
              <th key={i} scope="col" className={i === today ? 'now' : ''}>
                <abbr title={DAYS[i]}>{DAYS[i].slice(0, 3)}</abbr>
                <span>{date.getDate()}</span>
              </th>
            ))}
          </tr>
        </thead>
        {blocks.map((person) => {
          const theirs = chores.filter((c) => c.person_id === person.id)
          return (
            <tbody key={person.id ?? 'anyone'}>
              <tr className="who">
                <th scope="rowgroup" colSpan={8}>
                  <Magnet people={people} personId={person.id} />{' '}
                  {person.name}
                  {person.id === me.id && ' (you)'}
                </th>
              </tr>
              {theirs.map((c) => (
                <tr key={c.id}>
                  <th scope="row">
                    {canEdit(c) ? (
                      <button className="line" onClick={() => onEdit(c)}>
                        <span>
                          {c.title}
                          <small>{c.points} points, <u>edit</u></small>
                        </span>
                      </button>
                    ) : (
                      <div className="line">
                        <span>
                          {c.title}
                          <small>{c.points} points</small>
                        </span>
                      </div>
                    )}
                  </th>
                  {week.map((date, i) => (
                    <td key={i} className={i === today ? 'now' : ''}>
                      <Cell
                        chore={c}
                        weekday={i}
                        proof={proofFor(c, isoDay(date))}
                        people={people}
                        onOpen={() => onOpenProof(c, isoDay(date))}
                      />
                    </td>
                  ))}
                </tr>
              ))}
              {(theirs.length === 0 || me.is_admin || person.id === me.id) && (
                <tr className="add">
                  <td colSpan={8}>
                    {theirs.length === 0 && (
                      <span>
                        No chores yet.{' '}
                        {!me.is_admin && person.id !== me.id && 'Only an admin can add one here.'}
                      </span>
                    )}
                    {(me.is_admin || person.id === me.id) && (
                      <button className="quiet" onClick={() => onAdd(person.id)}>
                        {addLabel(person)}
                      </button>
                    )}
                  </td>
                </tr>
              )}
            </tbody>
          )
        })}
      </table>
    </section>
  )
}

// One day of one chore: empty, a magnet when it's due, or the photo once it's sent in.
function Cell({ chore, weekday, proof, people, onOpen }) {
  if (proof && proof.status !== 'started') {
    return (
      <button
        className={`pinned ${proof.status}`}
        onClick={onOpen}
        aria-label={`${chore.title}, ${DAYS[weekday]}: see the photos, ${STATUS[proof.status]}`}
      >
        {proof.status === 'approved' ? (
          <Star />
        ) : (
          <Magnet people={people} personId={proof.person_id} size={12} />
        )}
        <img src={photoUrl(proof.after)} alt="" />
      </button>
    )
  }
  if (!chore.days.includes(weekday)) return null
  return (
    <>
      <Magnet people={people} personId={chore.person_id} size={22} />
      <span className="sr">Due</span>
    </>
  )
}
