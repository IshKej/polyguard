import { useSyncExternalStore } from 'react'

// PolyGuard follows the system's light or dark setting by default. The Dark mode
// switch overrides that and is remembered on this device. The page's CSS reads
// data-theme on the root element, so every colour changes with the one attribute.
const KEY = 'polyguard.theme'
const listeners = new Set()
const query = typeof window !== 'undefined' && window.matchMedia
  ? window.matchMedia('(prefers-color-scheme: dark)')
  : null

// 'dark' or 'light' once the visitor has used the switch; null means "follow the system".
let choice = (() => {
  try {
    const v = localStorage.getItem(KEY)
    return v === 'dark' || v === 'light' ? v : null
  } catch { return null }
})()
let systemDark = Boolean(query?.matches)
const compute = () => (choice ? choice === 'dark' : systemDark)
let dark = compute()

// The page's CSS reads this attribute, so the dark palette applies before first paint.
const mark = () => { document.documentElement.dataset.theme = dark ? 'dark' : 'light' }
mark()

const notify = () => listeners.forEach((cb) => cb())

// A visitor who changes the system setting mid visit is followed, unless they
// have already made their own choice with the switch.
query?.addEventListener?.('change', (e) => {
  systemDark = e.matches
  if (!choice) {
    dark = compute()
    mark()
    notify()
  }
})

export const isDark = () => dark

export function setDark(next) {
  choice = next ? 'dark' : 'light'
  dark = next
  try { localStorage.setItem(KEY, choice) } catch { /* private mode */ }
  mark()
  notify()
}

const subscribe = (cb) => {
  listeners.add(cb)
  return () => listeners.delete(cb)
}

// True when the dark page is showing, by the system setting or by the visitor's own choice.
export const useDark = () => useSyncExternalStore(subscribe, isDark, () => false)
