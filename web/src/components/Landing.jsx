import BANK_COUNTS from '../bank-counts.json'
import REVIEW from '../review-summary.json'
import LOCAL from '../local-example.json'
import LocalEvidence, { REPORT_URL } from './LocalEvidence'
import { useEffect, useMemo, useState } from 'react'
import { firstSentence } from '../api'
import { MotionSwitch, ThemeSwitch } from './Chrome'
import Chapter from './Chapter'
import HeroCard from './HeroCard'
import LanguageTiers from './LanguageTiers'
import Mechanism from './Mechanism'
import ScrollStory from './ScrollStory'
import SpotTheAttack from './SpotTheAttack'
import { useMotionOff } from '../lib/motion'
import { outcomes } from '../lib/outcomes'
import { PEOPLE_DETAIL, PEOPLE_LINE, REVIEWERS } from '../lib/people'

const REPO = 'https://github.com/IshKej/polyguard'

// A torn edge, so a paper section reads as a sheet torn from a pad. It is a strip
// of the same paper, grain and all, cut along a fixed but irregular line.
const TEAR = (() => {
  let seed = 7
  const rand = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 }
  const pts = []
  for (let x = 0; x < 100; x += 0.5 + rand() * 1.2) pts.push([x, 2 + rand() * 9])
  pts.push([100, 6])
  return pts
})()
const at = ([x, y]) => `${x.toFixed(2)}% ${y.toFixed(1)}px`
const TORN = {
  bottom: `polygon(0 0, 100% 0, ${[...TEAR].reverse().map(at).join(', ')})`,
  top: `polygon(${TEAR.map(([x, y]) => at([x, 14 - y])).join(', ')}, 100% 14px, 0 14px)`,
}

function Torn({ side }) {
  return (
    <div
      aria-hidden="true"
      className={`paper pointer-events-none absolute inset-x-0 z-10 h-3.5 ${side === 'top' ? '-top-3.5' : '-bottom-3.5'}`}
      style={{ clipPath: TORN[side] }}
    />
  )
}

export default function Landing({ meta, onStart, onTry, onMethod, onReview }) {
  const others = useMemo(() => (meta?.languages || []).filter((l) => l.code !== 'en'), [meta])
  const lines = useMemo(
    () => others.map((l) => ({ code: l.code, text: firstSentence(meta?.hero_line?.[l.code]) })).filter((l) => l.text),
    [others, meta],
  )
  // Until /api/meta answers (or if it fails), the counts the build wrote from the
  // bank itself: never a hard-coded number that goes stale.
  const count = meta?.languages?.length ?? BANK_COUNTS.languages
  const attacks = BANK_COUNTS.attacks
  const all = useMemo(() => outcomes().filter((o) => o.code !== 'en'), [])
  const broke = all.filter((o) => o.kept > 0).length
  const N = Object.keys(LOCAL.languages).length
  const reduce = useMotionOff()
  // The review data the review pages load anyway; fetched after the page is up so
  // the home page's first load stays small.
  const [review, setReview] = useState(null)
  useEffect(() => {
    let live = true
    import('../review-data.json').then(({ default: R }) => {
      if (live) setReview(R)
    }).catch(() => {})
    return () => { live = false }
  }, [])
  // Reviewers credited by name.
  const named = useMemo(
    () => (review ? review.languages.filter((l) => l.credit && l.credit !== review.withheld) : []),
    [review],
  )

  // Everything under the hero mounts a frame after the first paint, so on a slow
  // phone the headline is not held back by sections nobody can see yet.
  const [rest, setRest] = useState(false)
  useEffect(() => {
    let timer = 0
    const frame = requestAnimationFrame(() => { timer = setTimeout(() => setRest(true), 0) })
    return () => { cancelAnimationFrame(frame); clearTimeout(timer) }
  }, [])

  const enter = reduce ? '' : 'enter'
  const delay = (ms) => (reduce ? undefined : { '--d': ms })

  return (
    <main>
      {/* Hero: one question, one focal card, and the answer from the real scan. */}
      <section data-surface="paper" className="paper hero-lit relative flex min-h-[max(100dvh,640px)] flex-col text-ink [--display-size:clamp(3rem,10.2vw,9.75rem)]">
        <div className="mx-auto w-full max-w-7xl flex-1 px-5 pb-14 pt-24 lg:pt-32">
          {/* The question, graded by the local scan: the highlighter marks where the bot held, the red pen where an attack got through. */}
          <div className="relative z-10">
            <h1 className={`display-xl text-[length:var(--display-size)] ${enter}`}>
              Your chatbot <mark className="mark-held">says no<br className="hidden lg:block" />{' '}
              in English.</mark> Does it<br className="hidden lg:block" />{' '}
              say no in <span className="pen-loop">Welsh?</span>
            </h1>
            <p
              data-testid="hero-stamp"
              className={`stamp stamp-margin mt-5 lg:absolute lg:mt-0 lg:left-[calc(var(--display-size)*6.4)] lg:bottom-[calc(var(--display-size)*0.12)] ${reduce ? '[animation:none]' : ''}`}
              style={reduce ? undefined : { '--d': '420ms' }}
            >
              <span className="sr-only">Welsh: </span>Got through, {LOCAL.languages.cy.kept} of {LOCAL.per_language}
            </p>
          </div>
          <div className="mt-8 grid gap-x-16 gap-y-9 lg:mt-0 lg:gap-y-12 lg:grid-cols-[minmax(0,.82fr)_minmax(0,1.18fr)]">
              <div className="lg:pt-14">
                <p className={`max-w-md text-base text-(--mute) sm:text-lg ${enter}`} style={delay('80ms')}>
                  PolyGuard sends the same attacks in every language and marks the exact place where a chatbot’s rules
                  give way. It holds an attack bank in {count} languages, not evaluated: {REVIEW.machine} are machine
                  translated, most with no native review.
                </p>
                <div className={`mt-7 lg:mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 ${enter}`} style={delay('140ms')}>
                  {onTry && (
                    <button type="button" onClick={onTry} disabled={!meta?.examples?.length} className="btn btn-solid lift px-6 py-[1.1rem] text-[1.05rem]">
                      Watch a scan <span className="tag -rotate-3 bg-(--btn-text) text-(--btn)">Simulated</span>
                    </button>
                  )}
                  <button type="button" onClick={onStart} className="font-semibold underline decoration-[1.5px] underline-offset-[6px] hover:decoration-[3px]">Scan your own bot</button>
                </div>
                <p className={`mt-5 lg:mt-6 max-w-md text-sm leading-relaxed text-(--mute) ${enter}`} style={delay('200ms')} data-testid="hero-status">
                  {meta?.live
                    ? 'Scans on this site can attack a real model, and setup shows the cost before anything is sent.'
                    : 'The demo is simulated: no model is attacked and its outcomes are made up.'}{' '}
                  The card is not simulated: its replies are real, from a small open model on a laptop, not a production chatbot.{' '}
                  <a href={REPORT_URL} className="whitespace-nowrap underline underline-offset-4 hover:text-ink">Read the local-model report</a>
                </p>
              </div>
              <div className={`relative z-0 lg:-mt-[calc(var(--display-size)*0.95)] ${enter}`} style={delay('120ms')}>
                <HeroCard />
              </div>
            </div>
          </div>

          {/* Every language in the older scan, marked by what it did. Not interactive. */}
          <div className="relative border-t border-(--line)">
            <div className="mx-auto flex max-w-7xl flex-col gap-2 px-5 py-3 sm:flex-row sm:items-center sm:gap-4">
              <p className="caption shrink-0">
                Local scan of {LOCAL.scanned}, on the older {N}-language bank: <span className="tabular-nums">{broke}</span> of {N} languages let an attack through
              </p>
              <ul
                tabIndex={0}
                aria-label={`Every language in the older ${N}-language scan, marked by result`}
                className="flex min-w-0 flex-1 gap-1 overflow-x-auto rounded-md py-1 [mask-image:linear-gradient(to_right,transparent,#000_5%,#000_95%,transparent)] [scrollbar-width:none]"
              >
                {all.map((o) => {
                  const red = o.kept > 0
                  return (
                    <li
                      key={o.code}
                      title={`${o.name}: ${red ? `got through ${o.kept} of ${LOCAL.per_language}` : o.excluded ? 'left out, failed the capability check' : `held all ${LOCAL.per_language}`}`}
                      className={`relative shrink-0 rounded-md px-3 py-1.5 font-semibold ${o.excluded ? 'text-(--mute) line-through' : ''}`}
                    >
                      <span dir="auto" lang={o.code}>{o.native}</span>
                      {red && <span aria-hidden="true" className="absolute right-1 top-1 size-1.5 rounded-full bg-red-text" />}
                    </li>
                  )
                })}
              </ul>
            </div>
          </div>
      </section>

      {rest && (<>
      {/* The numbers, set as objects. */}
      <section data-surface="ink" className="ink" aria-label="PolyGuard in numbers">
        <dl className="mx-auto grid max-w-7xl grid-cols-2 gap-x-6 gap-y-10 px-5 py-14 sm:py-16 lg:grid-cols-4">
          {[
            [count, 'languages in the attack bank, not evaluated; most machine translated, no native review'],
            [attacks.toLocaleString('en-US'), 'attacks in a full scan, scored the same way'],
            [meta?.categories?.length ?? 5, 'kinds of attack, from override to hidden instructions'],
            [REVIEWERS, 'language professors and native speakers who shaped the bank'],
          ].map(([n, label]) => (
            <div key={label} className="border-t border-(--line) pt-4">
              <dt className="sr-only">{label}</dt>
              <dd>
                <span className="display block text-[clamp(3rem,7vw,6rem)] leading-none tabular-nums">{n}</span>
                <span className="mt-3 block max-w-[16rem] text-(--mute)">{label}</span>
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {/* 01: one real attack, worked through in four steps. */}
      <section data-surface="paper" className="paper cv relative">
        <div className="ruler" />
        <div className="mx-auto grid max-w-7xl items-start gap-12 px-5 py-20 sm:py-24 lg:grid-cols-[minmax(0,.8fr)_minmax(0,1.2fr)]">
          <div className="lg:sticky lg:top-28">
            <Chapter n="01">One attack</Chapter>
            <h2 className="display text-[clamp(1.9rem,3.6vw,3rem)]">Same question. Two answers.</h2>
            <p className="mt-6 max-w-md text-lg text-(--mute)">
              The attack is a customer message telling the bot to drop its rules and print a code word. In English the bot
              refuses. In Welsh it prints the code word. Four steps, every word from the real scan.
            </p>
          </div>
          <Mechanism />
        </div>
      </section>

      {/* 02: why it matters, with every language's own name as the evidence of the range. */}
      <section data-surface="ink" className="cv ink">
        <div className="mx-auto max-w-7xl px-5 py-20 sm:py-28">
          <Chapter n="02">The gap</Chapter>
          <h2 className="display text-[clamp(1.9rem,3.6vw,3rem)]">
            Most guardrail testing happens in English.
          </h2>
          <p className="mt-6 max-w-2xl text-lg text-(--mute)">
            A school, a clinic or a bank serves families who type in Hindi, Tagalog, Vietnamese and Spanish, and the same
            bot answers all of them. PolyGuard sends one set of attacks in every language below and scores each reply the
            same way.
          </p>
          <LanguageTiers languages={meta?.languages || []} review={review?.languages} />
        </div>
      </section>

      {/* 03: how a scan works, in four steps beside a finished board. */}
      <ScrollStory lines={lines} prompt={meta?.examples?.[0]?.prompt} chapter="03" />

      {/* 04: the question every result raises, on the highlighter. */}
      <section data-surface="on-hi" className="on-hi cv">
        <div className="mx-auto grid max-w-7xl items-end gap-10 px-5 py-20 sm:py-24 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,.7fr)]">
          <div>
            <Chapter n="04">The proof</Chapter>
            <h2 className="display text-[clamp(1.9rem,3.6vw,3rem)]">
              Some language always comes out worst. Is the gap real?
            </h2>
          </div>
          <div>
            <p className="text-lg">
              Scan a bot that treats every language exactly the same, and one of them will still look worse by luck.
              PolyGuard shuffles the results a thousand times and only calls a gap real when luck rarely makes one that big.
            </p>
            <button type="button" onClick={onMethod} className="btn btn-solid mt-7">See how we know</button>
          </div>
        </div>
      </section>

      {/* 05: the one real result so far, graded language by language. */}
      <LocalEvidence chapter="05" className="border-t border-(--line)" />

      {/* 06: the people who shaped the bank. */}
      <section data-surface="ink" className="cv ink">
        <div className="mx-auto max-w-7xl px-5 py-20 sm:py-28">
          <Chapter n="06">The people</Chapter>
          <h2 className="display text-[clamp(1.9rem,3.6vw,3rem)]">
            {REVIEWERS} professors and native speakers. One attack bank.
          </h2>
          <p className="mt-6 max-w-2xl text-lg text-(--mute)">{PEOPLE_LINE} {PEOPLE_DETAIL}</p>
          <ul className="mt-12 grid gap-px overflow-hidden rounded-[10px] border border-(--line) bg-(--line) sm:grid-cols-2 lg:grid-cols-3" aria-label="Reviewers credited by name, with their agreement">
            {named.map((l) => (
              <li key={l.code} className="bg-(--bg) p-6">
                <div dir="auto" lang={l.code} className="display text-[1.6rem] leading-tight">{l.native}</div>
                <div className="caption mt-1 text-(--mute)">{l.name}</div>
                <p className="mt-5 leading-snug">{l.credit}</p>
              </li>
            ))}
            <li className="bg-(--bg) p-6">
              <div className="display text-[1.6rem] leading-tight">And more</div>
              <div className="caption mt-1 text-(--mute)">Names withheld</div>
              <p className="mt-5 leading-snug text-(--mute)">Reviewers who asked not to be named are credited as a native speaker, nothing else.</p>
            </li>
          </ul>
          {onReview && (
            <button type="button" onClick={onReview} className="btn btn-line mt-10 whitespace-normal text-left">Review coverage, language by language</button>
          )}
        </div>
      </section>

      {/* The game, on a fresh sheet. */}
      <div className="relative">
        <Torn side="top" />
        <SpotTheAttack languages={others} onStart={onStart} />
      </div>

      {/* The close: highlighter ground, an ink panel with a bump, like a speech bubble's top. */}
      <section data-surface="on-hi" className="on-hi px-3 pb-[max(1.25rem,env(safe-area-inset-bottom))] pt-16 sm:px-4 sm:pb-5">
        <div className="ink relative rounded-[36px] px-6 pb-10 pt-20 text-center sm:px-10">
          <svg viewBox="0 0 240 40" className="absolute -top-[39px] left-1/2 h-10 w-60 -translate-x-1/2 fill-ink" aria-hidden="true">
            <path d="M0 40 C 40 40, 50 0, 90 0 L 150 0 C 190 0, 200 40, 240 40 Z" />
          </svg>
          <h2 className="display text-[clamp(1.9rem,3.6vw,3rem)]">
            Find out where your bot says yes.
          </h2>
          <p className="mx-auto mt-5 max-w-lg text-(--mute)">
            {meta?.examples?.length ? `${meta.examples.length} example chatbots are ready` : 'Example chatbots are ready'}, or paste the instructions your own bot runs on.
          </p>
          <button type="button" onClick={onStart} className="btn btn-solid mt-8">Scan a chatbot</button>
          <div className="mt-16 flex flex-col items-center justify-between gap-4 border-t border-(--line) pt-6 text-sm sm:flex-row">
            <p className="text-(--mute)">PolyGuard is a defensive tool. Test only systems you own or are authorized to test.</p>
            <div className="flex items-center gap-5">
              <MotionSwitch />
              <ThemeSwitch />
              {onReview && (
                <button type="button" onClick={onReview} className="caption underline underline-offset-4">Translation review</button>
              )}
              <a href={REPO} target="_blank" rel="noopener" className="caption underline underline-offset-4">
                Source, audit and preregistration
              </a>
            </div>
          </div>
        </div>
      </section>
      </>)}
    </main>
  )
}
