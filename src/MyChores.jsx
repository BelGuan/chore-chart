import OwedNotes from './OwedNotes.jsx'
import ProofNote from './ProofNote.jsx'
import { dayName, isoDay } from './week.js'

// The first screen: what I need to do right now, and nothing about anyone else.
export default function MyChores({
  now, board, me, balance, proofFor, isLate, onOpenChore, onOpenProof, onSeeWeek, onSaved,
}) {
  const { people, proofs } = board
  const today = isoDay(now)
  const mine = board.chores.filter((c) => c.person_id === me.id || c.person_id === null)
  // Everything due today, after any big chores still open from the last few days.
  const todo = mine
    .flatMap((chore) => chore.due.map((day) => ({ chore, day, proof: proofFor(chore, day) })))
    .filter(
      ({ chore, day, proof }) =>
        day === today || (isLate(chore, day) && proof?.status !== 'approved'),
    )
    .sort((a, b) => a.day.localeCompare(b.day))

  const toCheck = proofs.filter(
    (p) => me.is_admin && p.status === 'waiting' && p.person_id !== me.id,
  )
  // Leaves out any already in the list below, marked "Fix it".
  const sentBack = proofs.filter(
    (p) =>
      p.status === 'returned' && p.person_id === me.id && p.chore_id !== null &&
      !todo.some((t) => t.proof?.id === p.id),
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
        {todo.length === 0 ? (
          <p>{nextUp(mine, today, me)}</p>
        ) : (
          <ul>
            {todo.map(({ chore, day, proof }) => (
              <ChoreRow
                key={`${chore.id}-${day}`}
                chore={chore}
                lateFrom={day === today ? null : day}
                proof={proof}
                people={people}
                me={me}
                onOpen={() => onOpenChore(chore, day)}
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
            <li>Do the chore.</li>
            <li>Take a photo of the result and send it in.</li>
            <li>An admin checks it and you get points to spend on rewards.</li>
          </ol>
        </section>
      )}
    </>
  )
}

function ChoreRow({ chore, lateFrom, proof, people, me, onOpen }) {
  const status = proof?.status
  const byOther = proof?.person_id && proof.person_id !== me.id
  const who = byOther && people.find((p) => p.id === proof.person_id)?.name

  let label = 'Add photo'
  if (status === 'approved') label = 'Done'
  else if (status === 'waiting') label = 'Being checked'
  else if (status === 'returned') label = byOther ? 'Sent back' : 'Fix it'
  else if (proof?.photo) label = 'Send it in'
  const finished = status === 'approved' || status === 'waiting' || byOther

  return (
    <li>
      <button className="line" onClick={onOpen}>
        <span>
          {chore.title}
          <small>
            {proof?.points ?? chore.points} points
            {lateFrom && `, was due ${dayName(lateFrom, { weekday: 'long' })}`}
            {who ? `, ${who} did it` : chore.person_id === null && ', anyone can do it'}
          </small>
        </span>
        <span className={finished ? 'step finished' : 'step'}>{label}</span>
      </button>
    </li>
  )
}

function nextUp(chores, today, me) {
  if (chores.length === 0) {
    return me.is_admin
      ? 'You have no chores yet. You can add some under This week.'
      : 'You have no chores yet. An admin can give you some.'
  }
  const next = chores
    .flatMap((c) => c.due.filter((day) => day > today).map((day) => ({ day, title: c.title })))
    .sort((a, b) => a.day.localeCompare(b.day))[0]
  return next
    ? `Nothing for you today. Next: ${next.title}, ${dayName(next.day)}.`
    : 'Nothing for you today.'
}
