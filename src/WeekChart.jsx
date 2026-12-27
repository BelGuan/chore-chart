import Magnet from './Magnet.jsx'
import { DAYS, weekdayOf, weekOf } from './week.js'

export default function WeekChart({ now, chores, people, onOpen, onAdd }) {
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
                  <button className="line" onClick={() => onOpen(c)}>
                    <span>
                      {c.title}
                      <small>{c.points} points</small>
                    </span>
                  </button>
                </th>
                {DAYS.map((day, i) => (
                  <td key={day} className={i === today ? 'now' : ''}>
                    {c.days.includes(i) && (
                      <>
                        <Magnet people={people} personId={c.person_id} size={22} />
                        <span className="sr">Due</span>
                      </>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
