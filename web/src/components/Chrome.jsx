import { useEffect, useRef, useState } from 'react'
import { setMotionOff, useMotionOff } from '../lib/motion'
import { setDark, useDark } from '../lib/theme'

const REPO = 'https://github.com/IshKej/polyguard'

// Turns the page's motion off and on: the smooth scroll, the scroll story, the
// entrances. Remembered on this device.
export function MotionSwitch({ className = '' }) {
  const off = useMotionOff()
  return (
    <button
      type="button" onClick={() => setMotionOff(!off)} aria-pressed={!off}
      title={off ? 'Turn the animations back on' : 'Stop the animations'}
      className={`hl-hover caption whitespace-nowrap ${className}`}
    >
      <span className="hl">Motion {off ? 'off' : 'on'}</span>
    </button>
  )
}

// Turns the dark page on and off. A moon while the page is light, a sun while it is
// dark. Remembered on this device. Icon only unless `label` asks for the text.
export function ThemeSwitch({ className = '', label = false }) {
  const dark = useDark()
  const sizing = label ? '' : 'size-8 justify-center'
  return (
    <button
      type="button" onClick={() => setDark(!dark)} aria-pressed={dark}
      aria-label={label ? undefined : 'Dark mode'}
      title={dark ? 'Switch to the light page' : 'Switch to the dark page'}
      className={`hl-hover caption inline-flex items-center gap-2 whitespace-nowrap ${sizing} ${className}`}
    >
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75}
           strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
        {dark ? (
          <>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4" />
          </>
        ) : (
          <path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11Z" />
        )}
      </svg>
      {label && <span className="hl">Dark mode</span>}
    </button>
  )
}

// The wordmark: "Poly" in the serif voice over "GUARD" in the heavy one.
export function Wordmark() {
  return (
    <span className="flex flex-col leading-[.82]">
      <span className="font-serif text-[1.45rem] tracking-[-.01em]">Poly</span>
      <span className="display display-caps text-[1.45rem] tracking-[-.01em]">Guard</span>
    </span>
  )
}

// Which ground is under the nav right now, whether the page has scrolled, and
// whether the nav should step out of the way (scrolling down) or come back (up).
function useNavState(offset = 36, deps = []) {
  const [state, setState] = useState({ surface: 'paper', scrolled: false, hidden: false })
  useEffect(() => {
    let lastY = window.scrollY
    const pick = () => {
      const y = window.scrollY
      const hit = [...document.querySelectorAll('[data-surface]')].find((el) => {
        if (el.closest('header')) return false
        const r = el.getBoundingClientRect()
        return r.top <= offset && r.bottom > offset
      })
      const goingDown = y > lastY + 4
      const goingUp = y < lastY - 4
      lastY = y
      setState((prev) => ({
        surface: hit?.dataset.surface || 'paper',
        scrolled: y > 8,
        hidden: y < 120 ? false : goingDown ? true : goingUp ? false : prev.hidden,
      }))
    }
    pick()
    window.addEventListener('scroll', pick, { passive: true })
    window.addEventListener('resize', pick)
    // A page can render its first ground after the nav mounts (the method page
    // waits for its data), so look again whenever the page's size changes.
    // Without this, /how opened directly kept paper colours on its ink hero.
    const ro = new ResizeObserver(pick)
    ro.observe(document.body)
    return () => { window.removeEventListener('scroll', pick); window.removeEventListener('resize', pick); ro.disconnect() }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return state
}

export function Nav({ live, loaded, onHome, onScan, onMethod, onReview, showScan, view }) {
  const { surface, scrolled, hidden } = useNavState(36, [view])
  return (
    <header
      className={`${surface} fixed inset-x-0 top-0 z-30 transition-[transform,background-color] duration-200 ${scrolled ? 'border-b border-(--line)' : ''} ${hidden ? '-translate-y-full' : ''}`}
      style={scrolled ? undefined : { background: 'transparent' }}
    >
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-4">
        <button type="button" onClick={onHome} aria-label="PolyGuard home" className="text-left">
          <Wordmark />
        </button>
        <div className="flex items-center gap-3 sm:gap-5">
          {/* Always shown, phones included, so a cropped screenshot of a demo can
              never pass for a real measurement; Simulated until the server says a
              scan would be live, so the label never claims more than it knows. */}
          <span
            className="tag inline-block border border-current"
            title={live ? 'Scans attack a real model.' : 'No model is attacked. Outcomes are made up.'}
          >
            {live && loaded ? 'Live' : 'Simulated'}
          </span>
          {onMethod && view !== 'method' && (
            <button type="button" onClick={onMethod} className="hl-hover caption hidden text-[.8rem] md:inline">
              <span className="hl">How we know</span>
            </button>
          )}
          {onReview && view !== 'coverage' && view !== 'review' && (
            <button type="button" onClick={onReview} className="hl-hover caption hidden text-[.8rem] lg:inline">
              <span className="hl">Translation review</span>
            </button>
          )}
          <MotionSwitch className="hidden text-[.8rem] md:inline" />
          <ThemeSwitch className="max-md:hidden" />
          <a href={REPO} target="_blank" rel="noopener" className="hl-hover caption hidden text-[.8rem] md:inline">
            <span className="hl">GitHub</span>
          </a>
          {showScan && (
            <button type="button" onClick={onScan} className="btn btn-sm btn-line hidden md:inline-flex">
              Scan your own chatbot
            </button>
          )}
          <MobileMenu onMethod={view !== 'method' ? onMethod : null} onScan={showScan ? onScan : null}
            onReview={view !== 'coverage' ? onReview : null} />
        </div>
      </div>
    </header>
  )
}

// Below tablet width the nav keeps only the badge and this button. The panel holds
// everything the wide nav shows, with touch sized targets, and the Motion switch is
// in it so pausing is one tap away rather than at the bottom of the page.
// The panel grows out of the button that opened it.
function MobileMenu({ onMethod, onScan, onReview }) {
  const [open, setOpen] = useState(false)
  const button = useRef(null)
  const panel = useRef(null)
  useEffect(() => {
    if (!open) return undefined
    panel.current?.querySelector('a, button')?.focus()
    const onKey = (e) => {
      if (e.key === 'Escape') { setOpen(false); button.current?.focus() }
    }
    const onAway = (e) => {
      if (!panel.current?.contains(e.target) && !button.current?.contains(e.target)) setOpen(false)
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('pointerdown', onAway)
    return () => { document.removeEventListener('keydown', onKey); document.removeEventListener('pointerdown', onAway) }
  }, [open])
  const go = (fn) => () => { setOpen(false); fn?.() }
  const item = 'flex min-h-11 w-full items-center px-4 text-left text-base'
  return (
    <div className="relative md:hidden">
      <button
        ref={button} type="button" aria-expanded={open} aria-controls="site-menu"
        onClick={() => setOpen((o) => !o)}
        className="btn btn-sm btn-line min-h-11 min-w-11"
      >
        {open ? 'Close' : 'Menu'}
      </button>
      {open && (
        <nav id="site-menu" ref={panel} aria-label="Site"
             className="paper origin-top-right animate-[menu-in_.16s_cubic-bezier(.4,0,.2,1)_both] absolute right-0 top-full mt-2 w-64 overflow-hidden rounded-[10px] border border-(--line) py-2 shadow-[0_10px_30px_rgb(0_0_0/0.18)]">
          {onMethod && <button type="button" onClick={go(onMethod)} className={item}>How we know</button>}
          {onScan && <button type="button" onClick={go(onScan)} className={item}>Scan your own chatbot</button>}
          {onReview && <button type="button" onClick={go(onReview)} className={item}>Translation review</button>}
          <div className={item}><MotionSwitch className="text-base" /></div>
          <div className={item}><ThemeSwitch label className="text-base" /></div>
          <a href={REPO} target="_blank" rel="noopener" className={item}>GitHub</a>
        </nav>
      )}
    </div>
  )
}
