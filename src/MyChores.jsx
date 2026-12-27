import OwedNotes from './OwedNotes.jsx'
import ProofNote from './ProofNote.jsx'
import { DAYS, isoDay, weekdayOf } from './week.js'

// The first screen: what I need to do right now, and nothing about anyone else.
export default function MyChores({
  now, board, me, balance, proofFor, onOpenChore, onOpenProof, onSeeWeek, onSaved,
}) {
  const { people, proofs } = board
  const today = isoDay(now)
  const mine = board.chores.filter((c) => c.person_id === me.id || c.person_id === null)
  const todays = mine.filter((c) => c.days.includes(weekdayOf(now)))

  const toCheck = proofs.filter(
    (p) => me.is_admin && p.status === 'waiting' && p.person_id !== me.id,
  )
  // Today's are already in the list below, marked "Fix it".
  const sentBack = proofs.filter(
    (p) =>
      p.status === 'returned' && p.person_id === me.id && p.chore_id !== null && p.day !== today,
  )
  const isNew = !(me.id in board.balances) && !proofs.some((p) => p.person_id === me.id)

  return (
    <>
      <OwedNotes owed={board.owed} people={people} me={me} onSaved={onSaved} />
      <ProofNote title="Check these photos" proofs={toCheck} people={people} onOpen={onOpenProof} />
      <ProofNote title="Fix these" proofs={sentBack} people={people} onOpen={onOpenProof} />

      <section className="paper note" aria-labelledby="today">
        <header>
          <div>
            <h2 id="today">Today</h2>
            <p>{now.toLocaleDateString('en-CA', { weekday: 'long', month: 'long', day: 'numeric' })}</p>
          </div>
          <p className="balance"><b>{balance}</b> points</p>
        </header>
        {todays.length === 0 ? (
          <p>{nextUp(mine, now)}</p>
        ) : (
          <ul>
            {todays.map((c) => (
              <ChoreRow
                key={c.id}
                chore={c}
                proof={proofFor(c, today)}
                people={people}
                me={me}
                onOpen={() => onOpenChore(c)}
              />
            ))}
          </ul>
        )}
        <button className="quiet" onClick={onSeeWeek}>See everyone’s week</button>
      </section>

      {isNew && (
        <section className="paper how" aria-labelledby="how">
          <h2 id="how">How it works</h2>
          <ol>
            <li>Take a photo of the mess.</li>
            <li>Clean it.</li>
            <li>Take a photo of the result and send it in.</li>
            <li>An admin checks it and you get points to spend on rewards.</li>
          </ol>
        </section>
      )}
    </>
  )
}

function ChoreRow({ chore, proof, people, me, onOpen }) {
  const status = proof?.status
  const byOther = proof?.person_id && proof.person_id !== me.id
  const who = byOther && people.find((p) => p.id === proof.person_id)?.name

  let label = 'Add photos'
  if (status === 'approved') label = 'Done'
  else if (status === 'waiting') label = 'Being checked'
  else if (status === 'returned') label = byOther ? 'Sent back' : 'Fix it'
  else if (proof?.before && proof.after) label = 'Send it in'
  else if (proof?.before) label = 'Add after photo'
  const finished = status === 'approved' || status === 'waiting' || byOther

  return (
    <li>
      <button className="line" onClick={onOpen}>
        <span>
          {chore.title}
          <small>
            {proof?.points ?? chore.points} points
            {who ? `, ${who} did it` : chore.person_id === null && ', anyone can do it'}
          </small>
        </span>
        <span className={finished ? 'step finished' : 'step'}>{label}</span>
      </button>
    </li>
  )
}

function nextUp(chores, now) {
  for (let ahead = 1; ahead <= 7; ahead++) {
    const day = (weekdayOf(now) + ahead) % 7
    const chore = chores.find((c) => c.days.includes(day))
    if (chore) return `Nothing for you today. Next: ${chore.title}, ${ahead === 1 ? 'tomorrow' : DAYS[day]}.`
  }
  return 'You have no chores yet. You can add one under This week.'
}
