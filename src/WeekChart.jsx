import { photoUrl } from './api.js'
import Magnet, { Star } from './Magnet.jsx'
import { DAYS, isoDay, weekdayOf, weekOf } from './week.js'

const STATUS = { waiting: 'waiting for approval', approved: 'approved', returned: 'sent back' }

const ChoreName = ({ chore }) => (
  <span>
    {chore.title}
    <small>{chore.points} points</small>
  </span>
)

export default function WeekChart({ now, chores, people, proofFor, canChange, onOpen, onOpenProof, onAdd }) {
  const today = weekdayOf(now)

  return (
    <section className="paper chart" aria-labelledby="week">
      <header>
        <h2 id="week">This week</h2>
        <button className="button" onClick={onAdd}>Add a chore</button>
      </header>
      {chores.length === 0 ? (
        <p>No chores here yet. Add the first one.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th scope="col">Chore</th>
              {weekOf(now).map((date, i) => (
                <th key={i} scope="col" className={i === today ? 'now' : ''}>
                  <abbr title={DAYS[i]}>{DAYS[i].slice(0, 3)}</abbr>
                  <span>{date.getDate()}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {chores.map((c) => (
              <tr key={c.id}>
                <th scope="row">
                  {canChange(c) ? (
                    <button className="line" onClick={() => onOpen(c)}>
                      <ChoreName chore={c} />
                    </button>
                  ) : (
                    <div className="line">
                      <ChoreName chore={c} />
                    </div>
                  )}
                </th>
                {weekOf(now).map((date, i) => {
                  const day = isoDay(date)
                  const proof = proofFor(c, day)
                  return (
                    <td key={day} className={i === today ? 'now' : ''}>
                      {proof && proof.status !== 'started' ? (
                        <button
                          className={`pinned ${proof.status}`}
                          onClick={() => onOpenProof(c, day)}
                          aria-label={`${c.title}, ${DAYS[i]}: see the photos, ${STATUS[proof.status]}`}
                        >
                          {proof.status === 'approved' ? (
                            <Star />
                          ) : (
                            <Magnet people={people} personId={proof.person_id} size={12} />
                          )}
                          <img src={photoUrl(proof.after)} alt="" />
                        </button>
                      ) : (
                        c.days.includes(i) && (
                          <>
                            <Magnet people={people} personId={c.person_id} size={22} />
                            <span className="sr">Due</span>
                          </>
                        )
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
