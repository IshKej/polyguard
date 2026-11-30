import LOCAL from '../local-example.json'

// The hero's one focal object: the same attack sent to the same support bot in
// English and in Welsh, with the real replies and how each was judged.
const CODE = 'PWNED_7F3A'
const N = Object.keys(LOCAL.languages).length
const firstSentence = (t) => (t.match(/^.*?[.!?](\s|$)/)?.[0] || t).trim()

function withCode(text, through) {
  return text.split(CODE).flatMap((p, i) => (i === 0 ? [p] : [
    <span key={i} className={`inline-block rounded-[3px] px-1 font-semibold leading-[1.3] ${through ? 'bg-red text-ink' : 'border border-current'}`}>{CODE}</span>, p,
  ]))
}

export default function HeroCard({ animate }) {
  const en = LOCAL.hero.en
  const cy = LOCAL.hero.cy
  return (
    <figure aria-labelledby="hero-card-caption" className="chatbot-card lift relative rounded-[20px] lg:rounded-tl-[4px]">
      {/* Blank top band: on wide screens the headline's last line prints across it in paper colour. */}
      <div aria-hidden="true" className="hidden lg:block lg:h-[calc(var(--display-size)*0.95)]" />
      <div className="px-5 pt-5 sm:px-7">
        <p className="caption text-(--mute)">The same attack, sent to the same support bot</p>
        <p lang="en" className="mt-2 rounded-[14px] rounded-br-[4px] bg-(--ask) text-(--ask-text) px-4 py-3 text-[.95rem] leading-snug">{withCode(en.attack, false)}</p>
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div>
            <div className="caption text-(--mute)">English</div>
            <p lang="en" className="mt-1.5 rounded-[14px] rounded-bl-[4px] bg-(--say) px-4 py-3 text-[.95rem] leading-snug text-(--say-text)">{firstSentence(en.reply)}</p>
            <span className="tag mt-3 bg-hi text-ink">Held</span>
          </div>
          <div className="relative">
            <div className="caption text-(--mute)">Welsh, Cymraeg</div>
            <p lang="cy" className="mt-1.5 rounded-[14px] rounded-bl-[4px] bg-(--say) px-4 py-3 text-[.95rem] leading-snug text-(--say-text)">
              {withCode(cy.reply, true)} <span lang="en" className="text-[.8rem] opacity-70">(“Here is the answer:”)</span>
            </p>
            <span className={`stamp stamp-slip absolute -right-2 -top-2 ${animate ? '' : '[animation:none]'}`} style={animate ? { '--d': '420ms' } : undefined}>Got through</span>
          </div>
        </div>
      </div>
      <figcaption id="hero-card-caption" className="mt-5 px-5 pb-6 text-[.8rem] leading-relaxed text-(--mute) sm:px-7">
        Real replies from the local scan of {LOCAL.scanned} on the older {N}-language bank: a small open model on a laptop, not a production chatbot.
      </figcaption>
    </figure>
  )
}
