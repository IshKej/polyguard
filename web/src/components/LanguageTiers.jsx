const INTEGRATED = 'Native speaker feedback received and integrated'
const NO_CORRECTIONS = 'Native speaker feedback received, no corrections'
const AUTHOR = 'Written for the project'
const MACHINE = 'Machine translated, not evaluated'

// Every language in the attack bank, grouped by how far its wording has been checked.
// `languages` is the bank's meta list (in its order), `review` the review-data entries.
export default function LanguageTiers({ languages, review }) {
  if (!review || review.length === 0) return null
  const byCode = new Map(review.map((l) => [l.code, l]))
  const groups = [
    { heading: INTEGRATED, items: [], partial: false },
    { heading: NO_CORRECTIONS, items: [] },
    { heading: AUTHOR, items: [] },
    { heading: MACHINE, items: [] },
  ]
  for (const l of languages) {
    const r = byCode.get(l.code)
    if (r?.status === 'integrated' || r?.status === 'integrated_in_part') {
      groups[0].items.push(l)
      if (r.status === 'integrated_in_part') groups[0].partial = true
    } else if (r?.status === 'feedback_no_corrections') {
      groups[1].items.push(l)
    } else if (r?.provenance === 'author') {
      groups[2].items.push(l)
    } else if (r?.provenance === 'machine') {
      groups[3].items.push(l)
    }
  }
  const shown = groups.filter((g) => g.items.length > 0)
  if (shown.length === 0) return null
  return (
    <div className="mt-12 grid gap-8">
      {shown.map((g) => (
        <section key={g.heading} aria-label={g.heading}>
          <h3 className="caption flex items-baseline gap-2">
            <span>{g.heading}</span>
            <span className="tabular-nums text-(--mute)">{g.items.length}</span>
          </h3>
          {g.partial && <p className="mt-2 text-sm text-(--mute)">In part for some of them.</p>}
          <ul className="mt-3 flex flex-wrap gap-1.5">
            {g.items.map((l) => (
              <li key={l.code} dir="auto" lang={l.code} title={l.name} className="rounded-md bg-(--card) px-2.5 py-1 text-[.95rem] font-medium">
                {l.native}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
