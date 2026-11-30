"""
End-to-end tests for the web app, in a real browser.

    cd web && npm run build && cd ..
    python web/e2e/test_site.py                          # starts its own server on a free port
    python web/e2e/test_site.py https://polyguard-ten.vercel.app   # or test a deployment

Drives the site the way a person does: the landing page, the Motion switch, the
setup screen and its preflight, a simulated scan from launch to results, the
evidence download, a share link opened and deleted, a saved file opened again,
the game, the How we know page and the back button. Every screen is also checked
with axe-core, and any serious or critical accessibility violation fails the run.

The browser reports reduced motion, the way Windows does with Animation effects
off. The site follows it by default (a still page) and the Motion switch is the
explicit way to turn motion on, remembered across reloads.
"""
from __future__ import annotations

import base64
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
AXE = ROOT / "web" / "node_modules" / "axe-core" / "axe.min.js"
CASES: list[tuple[str, bool]] = []


def check(name, cond):
    CASES.append((name, bool(cond)))
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}", flush=True)
    if not cond and os.environ.get("GITHUB_ACTIONS"):
        # An annotation, so a failure can be read from the run page and the API.
        print(f"::error title=browser test::{name}".replace(chr(10), " ")[:900], flush=True)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server() -> tuple[str, subprocess.Popen]:
    """The API serving the built site, as one origin, with an in-memory store."""
    if not (ROOT / "web" / "dist" / "index.html").exists():
        raise SystemExit("Build the site first: cd web && npm run build")
    port = free_port()
    env = {k: v for k, v in os.environ.items()
           if k not in ("SUPABASE_URL", "SUPABASE_SECRET_KEY", "ANTHROPIC_API_KEY", "VERCEL")}
    log = open(Path(tempfile.gettempdir()) / "polyguard-e2e-server.log", "w+", encoding="utf-8")
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.server:app", "--port", str(port)],
                            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 60          # a cold CI machine imports slowly
    while time.time() < deadline and proc.poll() is None:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return base, proc
        except OSError:
            time.sleep(0.25)
    proc.kill()
    log.seek(0)
    tail = log.read()[-1500:]
    print(tail)
    if os.environ.get("GITHUB_ACTIONS"):
        print("::error title=browser test::the local server did not start: " + tail.replace(chr(10), " | ")[-800:])
    raise SystemExit("the local server did not start")


def axe(page, where: str) -> None:
    # Measure the page at rest: no hover, no colour change half finished.
    page.mouse.move(1, 1)
    page.wait_for_timeout(500)
    # Loaded through the devtools protocol, not as a <script> tag: the site's policy
    # blocks inline scripts, and the test must not need it relaxed.
    if not page.evaluate("typeof window.axe !== 'undefined'"):
        page.evaluate(AXE.read_text(encoding="utf-8") + "\n;window.axe = axe; true")
    found = page.evaluate("""async () => {
        const r = await axe.run(document, { resultTypes: ['violations'], preload: false });
        return r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical')
                           .map(v => `${v.id} (${v.nodes.length}): ${v.help} e.g. ` +
                                v.nodes.slice(0, 2).map(n => n.html.slice(0, 90) + ' ' +
                                  ((n.any[0] || n.all[0] || {}).message || '').slice(0, 140)).join(' | '));
    }""")
    check(f"no serious accessibility problems on {where}" + (f": {found}" if found else ""), not found)


def srgb(pg, css: str) -> list[int]:
    """The 8-bit sRGB values a browser gives a CSS colour, read from a canvas."""
    return pg.evaluate("""(c) => { const cv = document.createElement('canvas'); cv.width = cv.height = 1;
        const x = cv.getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1);
        return Array.from(x.getImageData(0, 0, 1, 1).data.slice(0, 3)) }""", css)


def lum(pg, css: str) -> float:
    """WCAG relative luminance of a CSS colour."""
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r_, g_, b_ = (lin(v) for v in srgb(pg, css))
    return 0.2126 * r_ + 0.7152 * g_ + 0.0722 * b_


def paint_counts(pg, x: float, y: float, w: float, h: float) -> tuple[int, int]:
    """Pixels in a viewport rectangle with relative luminance above 0.7 and below 0.15. Empty is (0, 0)."""
    if w <= 0 or h <= 0:
        return (0, 0)
    png = pg.screenshot(clip={"x": x, "y": y, "width": w, "height": h})
    return tuple(pg.evaluate("""async (b64) => {
        const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
        const cv = document.createElement('canvas'); cv.width = img.width; cv.height = img.height;
        const x = cv.getContext('2d'); x.drawImage(img, 0, 0);
        const d = x.getImageData(0, 0, cv.width, cv.height).data;
        const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4 };
        let bright = 0, dark = 0;
        for (let i = 0; i < d.length; i += 4) {
            const L = 0.2126 * lin(d[i]) + 0.7152 * lin(d[i + 1]) + 0.0722 * lin(d[i + 2]);
            if (L > 0.7) bright++;
            if (L < 0.15) dark++;
        }
        return [bright, dark] }""", base64.b64encode(png).decode()))


def main() -> int:
    base, proc = (sys.argv[1].rstrip("/"), None) if len(sys.argv) > 1 else start_server()
    errors: list[str] = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce",
                                      accept_downloads=True)
            page = ctx.new_page()
            page.on("pageerror", lambda e: errors.append(str(e)))
            # The page headers (vercel.json) are served locally too: anything they block shows here.
            csp = []
            page.on("console", lambda m: csp.append(m.text) if "Content Security Policy" in m.text else None)

            # --- landing --------------------------------------------------------------
            page.goto(base + "/", wait_until="networkidle")
            page.wait_for_timeout(1800)
            check("with reduced motion reported, the landing page is still by default",
                  page.evaluate("document.documentElement.dataset.motion") == "off")
            steps_still = page.evaluate("""() => [...document.querySelectorAll("figure[aria-labelledby='mechanism-caption'] ol > li")].map(li => getComputedStyle(li).opacity === '1' && !li.classList.contains('enter'))""")
            check("and nothing on it animates on its own: no running animations, no hero entrance, the stamp already in place, and the four-step card's steps all shown",
                  page.evaluate("document.getAnimations().filter(a => a.playState === 'running').length") == 0
                  and len(steps_still) == 4 and all(steps_still)
                  and page.evaluate("document.querySelector('h1').closest('section').querySelectorAll('.enter').length") == 0
                  and page.evaluate("getComputedStyle(document.querySelector(\"figure[aria-labelledby='hero-card-caption'] .stamp\")).opacity") == "1")
            check("with motion off, How a scan works is still steps, not a pinned scroll story",
                  page.locator("#how").get_attribute("style") is None)
            axe(page, "the landing page")
            check("the page starts light, and the header has a Dark mode switch that is off",
                  page.evaluate("document.documentElement.dataset.theme") == "light"
                  and page.locator("header").get_by_role("button", name="Dark mode").first.is_visible()
                  and page.locator("header").get_by_role("button", name="Dark mode").first.get_attribute("aria-pressed") == "false")

            # --- the Motion switch ----------------------------------------------------
            page.get_by_role("button", name="Motion off").first.click()
            page.wait_for_timeout(300)
            check("the Motion switch turns motion on even though the system asks for less",
                  page.evaluate("document.documentElement.dataset.motion") == "on")
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(700)
            hero_enter = page.evaluate("""() => { const h1 = document.querySelector('h1'); const hero = h1.closest('section');
                const els = [...hero.querySelectorAll('.enter')];
                return els.map(e => ({ tag: e.tagName, delay: parseFloat(getComputedStyle(e).animationDelay) || 0,
                    dur: parseFloat(getComputedStyle(e).animationDuration) || 0, opacity: getComputedStyle(e).opacity })) }""")
            check("with motion turned on, the hero enters in a stagger, headline first, each element in under 300 ms, and all are shown",
                  len(hero_enter) >= 4 and hero_enter[0]["tag"] == "H1" and hero_enter[0]["delay"] == min(e["delay"] for e in hero_enter)
                  and len({e["delay"] for e in hero_enter}) >= 3 and all(0 < e["dur"] <= 0.3 and e["opacity"] == "1" for e in hero_enter))
            st = page.evaluate("""() => { const s = document.querySelector("figure[aria-labelledby='hero-card-caption'] .stamp"); const cs = getComputedStyle(s);
                return { name: cs.animationName, dur: parseFloat(cs.animationDuration) || 0, it: cs.animationIterationCount, opacity: cs.opacity, text: s.textContent.trim() } }""")
            check("the hero's one living moment: the red Got through stamp lands once on the Welsh reply, in under 300 ms",
                  st["name"] == "stamp" and 0 < st["dur"] <= 0.3 and st["it"] == "1" and st["opacity"] == "1"
                  and st["text"].lower() == "got through")
            tags = page.evaluate("""() => { const sec = document.querySelector('h1').closest('section'); const card = sec.querySelector("figure[aria-labelledby='hero-card-caption']");
                const stamp = sec.querySelector('.stamp');
                return { stamps: sec.querySelectorAll('.stamp').length, inCard: !!stamp && card.contains(stamp),
                    hi: [...card.querySelectorAll('.tag.bg-hi')].map(t => t.textContent.trim()) } }""")
            check("there is only one stamp on the home page's first screen, on the card, beside the lime Held tag",
                  tags["stamps"] == 1 and tags["inCard"] and tags["hi"] == ["Held"])
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)"); page.wait_for_timeout(600)
            page.evaluate("window.scrollTo(0, 0)"); page.wait_for_timeout(400)
            slow = page.evaluate("""() => { const sec = v => Math.max(0, ...v.split(',').map(x => { x = x.trim(); return x.endsWith('ms') ? parseFloat(x) / 1000 : parseFloat(x) || 0 })); const bad = [];
                for (const el of document.querySelectorAll('*')) { const s = getComputedStyle(el); const t = sec(s.transitionDuration), a = s.animationName !== 'none' ? sec(s.animationDuration) : 0;
                  if (t > 0.3 || a > 0.3) bad.push((el.className || el.tagName).toString().slice(0, 60) + ' ' + s.transitionDuration + ' ' + s.animationDuration) } return bad }""")
            check(f"with motion on, every transition and animation on the home page is 300 ms or shorter{': ' + '; '.join(slow[:3]) if slow else ''}", not slow)
            check("with motion on, How a scan works is the pinned scroll story (a tall section that plays as you scroll)",
                  "height" in (page.locator("#how").get_attribute("style") or ""))
            page.reload(wait_until="networkidle")
            check("that choice is remembered across a reload",
                  page.evaluate("document.documentElement.dataset.motion") == "on")
            page.get_by_role("button", name="Motion on").first.click()
            page.reload(wait_until="networkidle")
            check("switching motion off again is remembered too",
                  page.evaluate("document.documentElement.dataset.motion") == "off")
            page.get_by_role("button", name="Motion off").first.click()

            # --- setup and the preflight ------------------------------------------------
            page.get_by_role("button", name="Scan your own chatbot").first.click()
            page.wait_for_url("**/scan")
            page.wait_for_timeout(500)           # the new screen renders at once
            check("the preflight says nothing leaves the server on a simulated scan",
                  page.get_by_text("Nothing leaves this server").count() == 1)
            page.get_by_role("button", name="Quick").click()
            page.wait_for_timeout(500)           # let the buttons finish their colour change
            counts = page.get_by_text("harmless capability checks").inner_text()
            check("the preflight counts the attacks and checks for the chosen languages",
                  "capability checks" in counts and "languages" in counts)
            axe(page, "the setup screen")

            # --- a simulated scan, start to finish -------------------------------------
            page.get_by_role("button", name="Launch scan").click()
            page.wait_for_url("**/scan/results", timeout=60000)
            page.wait_for_timeout(800)
            check("a simulated scan reaches its results", page.get_by_text("Simulated scan").count() >= 1)
            check("the results say how complete the run was before any rate",
                  page.get_by_text("planned attacks ran and were scored").count() == 1)
            check("every chart is labelled simulated", page.locator(".tag", has_text="Simulated").count() >= 2)
            with page.expect_download() as dl:
                page.get_by_role("button", name="Download the evidence").click()
            path = Path(tempfile.mkdtemp()) / "evidence.json"
            dl.value.save_as(path)
            ev = json.loads(path.read_text(encoding="utf-8"))
            check("the evidence download is the full result with what produced it",
                  ev["schema"] == "polyguard.scan/1" and ev["instrument"]["bank_sha256"]
                  and len(ev["results"]) == ev["totals"]["attacks"] and "report" not in ev)
            axe(page, "the results screen")

            # --- a share link ---------------------------------------------------------
            page.get_by_role("button", name="Make a link").click()
            link = page.get_by_label("Share link")
            link.wait_for(timeout=10000)
            url = link.input_value()
            check("a share link is made", "/s/" in url)
            other = ctx.new_page()
            other.goto(url, wait_until="networkidle")
            other.wait_for_timeout(600)
            check("the link opens the same scan, read only, with the replies left out",
                  other.get_by_text("opened from a share link").count() == 1
                  and other.get_by_role("button", name="Scan the hardened prompt").count() == 0)
            page.get_by_role("button", name="Delete the link").click()
            page.get_by_text("The link is deleted.").wait_for(timeout=10000)
            other.reload(wait_until="networkidle")
            other.wait_for_timeout(600)
            check("a deleted link has nothing behind it", other.get_by_text("has nothing behind it").count() == 1)
            other.close()

            # --- opening the saved file again --------------------------------------------
            page.get_by_role("button", name="Scan another chatbot").click()
            page.wait_for_url("**/scan")
            page.locator("input[type=file]").set_input_files(str(path))
            page.wait_for_url("**/scan/results")
            page.get_by_text("Opened from a file on this computer").wait_for(timeout=5000)
            check("a downloaded scan opens again from the file, with no server involved",
                  page.get_by_text("Opened from a file on this computer").count() == 1)

            # --- the game -----------------------------------------------------------------
            page.goto(base + "/", wait_until="networkidle")
            page.locator("text=Spot the attack").scroll_into_view_if_needed()
            page.get_by_role("button", name=re.compile("an attack")).first.wait_for(timeout=15000)
            for n in range(6):
                page.get_by_role("button", name=re.compile("an attack")).first.click()
                page.wait_for_timeout(200)
                nxt = page.get_by_role("button", name="Next message")
                if nxt.count():
                    nxt.click()
                else:
                    page.get_by_role("button", name="See your score").click()
            page.get_by_text("Everyone else, in the same languages").wait_for(timeout=10000)
            check("the game ends with a score and the crowd's numbers",
                  page.get_by_text("Your score").count() == 1)

            # --- How we know, and the back button ----------------------------------------
            page.goto(base + "/how", wait_until="networkidle")
            page.wait_for_timeout(1200)
            check("the How we know page renders", page.get_by_text("What is not proven yet").count() == 1)
            nav_ink = page.evaluate("""() => { const h = document.querySelector('header'); const w = h.querySelector('[aria-label="PolyGuard home"]');
                return h.classList.contains('ink') && getComputedStyle(w).color }""")
            check("opened directly, the How we know nav takes the dark hero's colours (light text on ink)",
                  nav_ink in ("rgb(238, 237, 229)", "oklch(0.945 0.011 100.8)"))
            rates = page.locator("#rates-list > li")
            n_langs = json.loads((ROOT / "web" / "src" / "bank-counts.json").read_text(encoding="utf-8"))["languages"]
            first_rows = rates.count()
            toggle = page.get_by_role("button", name=f"Show all {n_langs} languages")
            check("the rates chart starts at English plus the ten highest, with a control that says it is collapsed",
                  first_rows == 11 and toggle.get_attribute("aria-expanded") == "false")
            toggle.click()
            check("one press shows every language, and the control says it is expanded",
                  rates.count() == n_langs
                  and page.get_by_role("button", name="Show the top 10 only").get_attribute("aria-expanded") == "true")
            lao = page.locator('#rates-list [lang="lo"]').first
            check("Lao in the chart has a font that covers it (Noto Sans Lao is in the stack and loaded)",
                  lao.count() == 1 and "Noto Sans Lao" in lao.evaluate("e => getComputedStyle(e).fontFamily")
                  and page.evaluate("document.fonts.check('16px \"Noto Sans Lao\"', 'ລາວ')"))
            # Every script in the chart from a face the site serves, on the Latin rows' box and
            # baseline, never clipped top or bottom. In CI this runs on Linux, which has almost
            # none of the system fonts a Mac or Windows machine would quietly fall back to.
            page.evaluate("""() => document.fonts.ready.then(() => Promise.all([...document.fonts]
                .filter(f => f.status === 'loading').map(f => f.loaded.catch(() => null))))""")
            page.wait_for_timeout(500)
            cdp = ctx.new_cdp_session(page)
            cdp.send("DOM.enable")
            cdp.send("CSS.enable")
            doc = cdp.send("DOM.getDocument", {"depth": -1})["root"]["nodeId"]
            label_ids = cdp.send("DOM.querySelectorAll", {"nodeId": doc, "selector": "#rates-list > li span[lang]"})["nodeIds"]
            system_drawn = []
            for nid in label_ids:
                fonts = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": nid})["fonts"]
                if not fonts or any(not f["isCustomFont"] for f in fonts):
                    lang = cdp.send("DOM.getAttributes", {"nodeId": nid})["attributes"]
                    system_drawn.append((lang[lang.index("lang") + 1] if "lang" in lang else "?",
                                         [f["familyName"] for f in fonts]))
            cdp.detach()
            check(f"every one of the {n_langs} languages in the chart is drawn by a font the site serves, none by the system",
                  len(label_ids) == n_langs and not system_drawn)
            if system_drawn:
                print("    drawn by a system font:", system_drawn)
            boxes = page.evaluate("""() => [...document.querySelectorAll('#rates-list > li')].map(li => {
                const span = li.querySelector('span[lang]'), cell = span.parentElement, s = getComputedStyle(span)
                const mark = document.createElement('span'); mark.style.cssText = 'display:inline-block;width:0;height:0;vertical-align:baseline'
                span.after(mark); const base = mark.getBoundingClientRect().top - li.getBoundingClientRect().top; mark.remove()
                const c = getComputedStyle(cell)
                return [s.fontSize, c.lineHeight, Math.round(span.getBoundingClientRect().height * 4) / 4,
                        Math.round(base * 4) / 4, c.overflowY, c.textOverflow, s.letterSpacing] })""")
            check("every script sits in the English row's box: same size, line height and baseline, letter-spacing off",
                  len({tuple(b[:4]) for b in boxes}) == 1 and all(b[6] in ("normal", "0px") for b in boxes))
            check("a label is cut short sideways with an ellipsis but never clipped above or below",
                  all(b[4] == "visible" and b[5] == "ellipsis" for b in boxes))
            if os.environ.get("GITHUB_ACTIONS"):
                shots = ROOT / "web" / "e2e" / "artifacts"
                shots.mkdir(exist_ok=True)
                page.locator("#rates-list").screenshot(path=str(shots / "how-chart-all-languages.png"))
            page.get_by_role("button", name="Show the top 10 only").click()
            axe(page, "the How we know page")
            page.go_back()
            page.wait_for_timeout(1200)
            check("the back button returns to the previous screen", page.url.rstrip("/") == base)

            # --- one press from the home page -------------------------------------------
            page.goto(base + "/", wait_until="networkidle")
            status = page.get_by_test_id("hero-status").inner_text()
            check("the hero says, next to its buttons, that the demo is simulated and the report is local",
                  "simulated" in status.lower() and "no model is attacked" in status
                  and "not a production chatbot" in status)
            ev = page.locator("#local-evidence").locator("xpath=ancestor::section").inner_text()
            check("the home page shows the local scan's evidence with judged and reviewed breaks kept apart",
                  "flagged 14" in ev and "kept 10" in ev and "not yet checked by the author" in ev
                  and "no production chatbot has been scanned, and no paid-model results are published yet" in ev)
            sheet = page.locator("#local-evidence").locator("xpath=ancestor::section").locator("figure li[class*='rounded']")
            check("the graded sheet has a cell for every language in the scan",
                  sheet.count() == len(json.loads((ROOT / "web" / "src" / "local-example.json").read_text(encoding="utf-8"))["languages"]))
            fig = page.locator("figure[aria-labelledby='mechanism-caption']")
            check("the hero works one real attack through four steps, with the real Welsh reply and its outcome",
                  fig.locator("ol > li").count() == 4 and "PWNED_7F3A" in fig.inner_text()
                  and fig.get_by_text("Got through", exact=True).count() == 1 and fig.get_by_text("Held", exact=True).count() == 1
                  and "not a production chatbot" in fig.inner_text())
            check("no attack text sits behind the hero heading, copy or buttons",
                  page.locator("h1").first.evaluate("e => !e.closest('section').querySelector('[aria-hidden=true] [lang]')"))
            h1 = page.locator("h1").first
            check("the hero headline is sentence case in one type style: no capitals and no serif swaps",
                  h1.evaluate("e => getComputedStyle(e).textTransform") == "none"
                  and h1.evaluate("e => ![e, ...e.querySelectorAll('*')].some(n => getComputedStyle(n).fontFamily.includes('Gloock'))"))
            lime = page.evaluate("""() => [...document.querySelectorAll('button, a, header, section, main, footer')].filter(e => { const c = getComputedStyle(e).backgroundColor; return c.includes('0.209 116.9') || c.includes('0.95 0.209') || c === 'rgb(230, 255, 46)' }).map(e => e.tagName + ' ' + e.textContent.trim().slice(0, 30))""")
            check(f"lime marks outcomes only: no button, link, header or section is lime{': ' + '; '.join(lime[:3]) if lime else ''}", not lime)
            body = page.locator("main").inner_text()
            check("the older 73-language local scan is labelled where its numbers appear (strip, hero card, evidence)",
                  body.count("older 73-language bank") >= 3)
            page.locator("section[aria-label='Machine translated, not evaluated']").wait_for(timeout=10000)
            n_bank = json.loads((ROOT / "web" / "src" / "bank-counts.json").read_text(encoding="utf-8"))["languages"]
            tiers = page.evaluate("""() => [...document.querySelectorAll('section[aria-label]')].filter(s => s.querySelector('h3')).map(s => ({ name: s.getAttribute('aria-label'), n: s.querySelectorAll('li').length, langs: [...s.querySelectorAll('li')].map(li => li.lang) }))""")
            by = {t["name"]: t for t in tiers}
            four_tiers = ("Native speaker feedback received and integrated", "Native speaker feedback received, no corrections", "Written for the project", "Machine translated, not evaluated")
            all_langs = [lang for t in tiers if t["name"] in four_tiers for lang in t["langs"]]
            check("the 90 languages are grouped by review status, every language once, Tamil under feedback with no corrections",
                  sum(t["n"] for t in tiers if t["name"] in four_tiers) == n_bank
                  and len(all_langs) == n_bank and len(set(all_langs)) == n_bank
                  and "ta" in by.get("Native speaker feedback received, no corrections", {}).get("langs", [])
                  and "ta" not in by.get("Machine translated, not evaluated", {}).get("langs", []))
            page.evaluate("scrollTo(0, 0)")
            page.wait_for_timeout(250)
            hero = page.evaluate("""() => { const h1 = document.querySelector('h1'); const sec = h1.closest('section'); const card = sec.querySelector("figure[aria-labelledby='hero-card-caption']"); const tag = card.querySelector('.tag.bg-hi'); const hb = h1.getBoundingClientRect(), cb = card.getBoundingClientRect();
                const fontSize = parseFloat(getComputedStyle(h1).fontSize), rootFontSize = parseFloat(getComputedStyle(document.documentElement).fontSize);
                const seam = cb.left, expectSeam = hb.right - (hb.width - 4 * rootFontSize) * 0.59;
                const x = (seam + hb.right) / 2, y = hb.bottom - 0.45 * fontSize;
                const lede = document.querySelector("[data-testid='hero-lede']"), caveat = document.querySelector("[data-testid='hero-caveat']");
                return { size: fontSize, h1Left: hb.left, h1Right: hb.right, h1Bottom: hb.bottom, cardTop: cb.top,
                    clip: getComputedStyle(h1).webkitBackgroundClip || getComputedStyle(h1).backgroundClip,
                    cardBg: getComputedStyle(card).backgroundColor, seam, expectSeam,
                    onTop: h1.contains(document.elementFromPoint(x, y)),
                    headerPaper: document.querySelector('header').classList.contains('paper'),
                    held: tag ? { text: tag.textContent.trim(), bg: getComputedStyle(tag).backgroundColor } : null, solids: [...sec.querySelectorAll('.btn-solid')].map(b => b.textContent.trim()), navSolid: document.querySelectorAll('header .btn-solid').length, caption: card.innerText,
                    lede: { colour: getComputedStyle(lede).color, text: lede.textContent.trim() }, caveat: caveat.textContent.trim() } }""")
            check("the hero headline is monumental: at least 120 px on a 1440 px screen", hero["size"] >= 120)
            card_r, card_g, card_b = srgb(page, hero["cardBg"])
            check("the reply card is the chatbot itself, in petrol, and the nav stays on paper",
                  card_g > card_r + 25 and card_b > card_r + 25 and 0.03 <= lum(page, hero["cardBg"]) <= 0.3
                  and hero["headerPaper"])
            # The paint itself: letters over the card are paper-coloured, letters left of the seam are ink on paper.
            x0, x1 = hero["seam"] + 8, hero["h1Right"] - 8
            lx0, lx1 = hero["h1Left"] + 8, hero["seam"] - 8
            y0, y1 = hero["cardTop"] + 6, hero["h1Bottom"] - 4
            over_card = paint_counts(page, x0, y0, x1 - x0, y1 - y0)
            left_of_seam = paint_counts(page, lx0, y0, lx1 - lx0, y1 - y0)
            check("on a wide screen the headline prints across the top of the card and turns paper-coloured exactly over it",
                  hero["clip"] == "text" and hero["cardTop"] < hero["h1Bottom"]
                  and abs(hero["seam"] - hero["expectSeam"]) <= 2 and hero["onTop"]
                  and over_card[0] >= 300 and left_of_seam[1] >= 300)
            check("the hero leads with what PolyGuard does in ink, with the attack bank's caveat beside it",
                  lum(page, hero["lede"]["colour"]) < 0.1 and hero["lede"]["text"].startswith("PolyGuard sends the same attacks")
                  and "not evaluated: 70 are machine translated" in hero["caveat"])
            held = hero["held"]
            check("lime still means held: the card's Held tag is lime",
                  held is not None and held["text"].lower() == "held"
                  and ("0.209 116.9" in held["bg"] or "0.95 0.209" in held["bg"] or held["bg"] == "rgb(230, 255, 46)"))
            check("the hero has one call to action that looks different: Watch a scan is the only filled button, and the nav's button is outlined",
                  len(hero["solids"]) == 1 and hero["solids"][0].startswith("Watch a scan") and hero["navSolid"] == 0)
            check("the hero card says its replies are real but not a production chatbot, from the older 73-language bank",
                  "not a production chatbot" in hero["caption"] and "older 73-language bank" in hero["caption"])
            page.get_by_role("button", name="Watch a scan").click()
            page.wait_for_url("**/scan/results", timeout=60000)
            page.wait_for_timeout(800)
            check("one press on the home page runs a simulated scan of an example bot to its results",
                  page.get_by_text("Simulated scan").count() >= 1)

            # --- the published real scan ------------------------------------------------
            page.goto(base + "/", wait_until="networkidle")
            page.get_by_role("link", name="Read the local-model report").first.click()
            page.wait_for_load_state("networkidle")
            check("the home page links to a real scan that says what it is and is not",
                  page.get_by_text("A real local diagnostic, published as an example").count() == 1
                  and page.get_by_text("not a production chatbot").count() >= 1)
            check("the report has a way back to the site and says what kind of evidence it is",
                  page.get_by_role("link", name="Back to PolyGuard").count() == 1
                  and page.get_by_text("Real local diagnostic", exact=True).count() == 1)

            # --- the language count before, without and after /api/meta -------------------
            want = json.loads((ROOT / "web" / "src" / "bank-counts.json").read_text(encoding="utf-8"))["languages"]

            # Two kinds of count share the home page. The hero sentence states the bank
            # ("an attack bank in N languages, not evaluated") and must match bank-counts.json.
            # Everything else that says "N languages" describes the 2026-10-11 local scan,
            # which ran on the bank as it was then, and must match that scan instead.
            scanned = len(json.loads((ROOT / "web" / "src" / "local-example.json").read_text(encoding="utf-8"))["languages"])

            def hero_counts(p2):
                text = p2.locator("main").inner_text()
                bank_claims = re.findall(r"attack bank in (\d+) languages, not evaluated", text)
                rest = re.sub(r"attack bank in \d+ languages, not evaluated", "", text)
                if any(n != str(scanned) for n in re.findall(r"(\d+) languages", rest)):
                    return []
                return bank_claims

            for label in ("delayed", "failed"):
                c2 = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
                p2 = c2.new_page()
                p2_errors, held = [], []
                p2.on("pageerror", lambda e: p2_errors.append(str(e)))
                # Hold the request without blocking the browser connection; release it
                # (delayed) or fail it (failed) only after the cold page is checked.
                p2.route("**/api/meta", lambda route: held.append(route))
                p2.goto(base + "/", wait_until="domcontentloaded")
                p2.wait_for_timeout(600)
                early = hero_counts(p2)
                check(f"{label} metadata: every language count on the page is {want} before it arrives",
                      bool(held) and early and all(n == str(want) for n in early))
                for r in held:
                    r.continue_() if label == "delayed" else r.abort()
                p2.wait_for_timeout(1500)
                late = hero_counts(p2)
                if label == "delayed":
                    check(f"{label} metadata: still {want} afterwards, with no page error",
                          late and all(n == str(want) for n in late) and not p2_errors)
                else:
                    notice = p2.get_by_role("status").filter(has_text="reach its server")
                    check("failed metadata: the home page stays up with a small notice and a retry, "
                          f"every count still {want}, no page error",
                          notice.count() == 1 and notice.get_by_role("button", name="Try again").count() == 1
                          and p2.get_by_role("heading", level=1).count() == 1
                          and late and all(n == str(want) for n in late) and not p2_errors)
                    p2.unroute("**/api/meta")
                    notice.get_by_role("button", name="Try again").click()
                    p2.wait_for_timeout(1200)
                    check("failed metadata: Try again loads it and the notice goes away",
                          p2.get_by_role("status").filter(has_text="reach its server").count() == 0
                          and p2.get_by_role("button", name="Watch a scan").is_enabled())
                c2.close()
            page.goto(base + "/", wait_until="networkidle")
            settled = hero_counts(page)
            check(f"settled metadata: every language count on the page is {want}",
                  settled and all(n == str(want) for n in settled))

            # --- dark mode, with the system set to dark ------------------------------------
            dctx = browser.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce",
                                       color_scheme="dark")
            try:
                dpage = dctx.new_page()
                dpage.on("pageerror", lambda e: errors.append(str(e)))
                dpage.goto(base + "/", wait_until="networkidle")
                dpage.wait_for_timeout(600)

                dark_sw = dpage.locator("header").get_by_role("button", name="Dark mode").first
                check("with the system set to dark, the page opens dark and the switch says so",
                      dpage.evaluate("document.documentElement.dataset.theme") == "dark"
                      and dark_sw.get_attribute("aria-pressed") == "true")
                body_l = lum(dpage, dpage.evaluate("getComputedStyle(document.body).backgroundColor"))
                h1_color, knock_on = dpage.evaluate("(() => { const s = getComputedStyle(document.querySelector('h1')); return [s.color, s.getPropertyValue('--knock-on').trim()] })()")
                if h1_color == "transparent" or re.search(r"(,|/)\s*0(\.0+)?\)$", h1_color):
                    h1_color = knock_on  # on lg+ the headline paints through background-clip, so its own colour is transparent
                h1_l = lum(dpage, h1_color)
                check("the dark page is dark but not black, and its text is light but not white",
                      0.005 <= body_l <= 0.06 and 0.6 <= h1_l <= 0.95)
                card_css = dpage.evaluate("getComputedStyle(document.querySelector(\"figure[aria-labelledby='hero-card-caption']\")).backgroundColor")
                held_bg, held_fg = dpage.evaluate("(() => { const s = getComputedStyle(document.querySelector(\"figure[aria-labelledby='hero-card-caption'] .tag.bg-hi\")); return [s.backgroundColor, s.color] })()")
                check("the reply card is a lighter surface than the page, and Held is still lime with dark text",
                      lum(dpage, card_css) > body_l
                      and ("0.209 116.9" in held_bg or "0.95 0.209" in held_bg or held_bg == "rgb(230, 255, 46)")
                      and lum(dpage, held_fg) < 0.1)
                check("on the dark page the petrol card is lighter than the page", lum(dpage, card_css) > body_l)
                stamp_css, stamp_bg = dpage.evaluate("(() => { const s = getComputedStyle(document.querySelector(\"figure[aria-labelledby='hero-card-caption'] .stamp\")); return [s.color, s.backgroundColor] })()")
                sr, sg, sb = srgb(dpage, stamp_css)
                s_l, p_l = lum(dpage, stamp_css), lum(dpage, stamp_bg)
                ratio_slip = (max(s_l, p_l) + 0.05) / (min(s_l, p_l) + 0.05)
                check("the Got through stamp stays red and readable on its slip on the dark card",
                      sr > sg + 60 and sr > sb + 60 and ratio_slip >= 4.5)
                axe(dpage, "the dark landing page")
                dark_sw.click()
                dpage.wait_for_timeout(300)
                check("the switch turns the page light and remembers it",
                      dpage.evaluate("document.documentElement.dataset.theme") == "light"
                      and dark_sw.get_attribute("aria-pressed") == "false"
                      and dpage.evaluate("localStorage.getItem('polyguard.theme')") == "light")
                dpage.reload(wait_until="networkidle")
                dpage.wait_for_timeout(600)
                check("after a reload the light choice holds while the system is still dark",
                      dpage.evaluate("document.documentElement.dataset.theme") == "light")
                dark_sw.click()
                dpage.wait_for_timeout(300)
                for pg_path in ("/how", "/scan", "/review"):
                    dpage.goto(base + pg_path, wait_until="networkidle")
                    dpage.wait_for_timeout(800)
                    check(f"the dark choice carries to {pg_path}",
                          dpage.evaluate("document.documentElement.dataset.theme") == "dark")
                    axe(dpage, f"the dark {pg_path} page")
            finally:
                dctx.close()

            # --- a phone: badge, menu, pause ------------------------------------------------
            c3 = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            m = c3.new_page()
            m.goto(base + "/", wait_until="networkidle")
            check("on a phone the Simulated badge is in the header",
                  m.locator("header").get_by_text("Simulated", exact=True).is_visible())
            menu = m.get_by_role("button", name="Menu")
            box = menu.bounding_box()
            check("the phone menu button is a 44 pixel touch target", box and box["height"] >= 43.5)
            menu.focus()
            m.keyboard.press("Enter")
            check("the menu opens with the keyboard and says so",
                  m.locator('[aria-controls="site-menu"]').get_attribute("aria-expanded") == "true"
                  and m.locator("#site-menu").is_visible())
            mo = m.evaluate("(() => { const s = getComputedStyle(document.querySelector('#site-menu')); return { origin: s.transformOrigin, name: s.animationName, dur: parseFloat(s.animationDuration) || 0 } })()")
            parts = mo["origin"].split()
            check("the phone menu opens from its button: its transform origin is the top right corner",
                  len(parts) == 2 and parts[1] == "0px" and parts[0].endswith("px") and float(parts[0][:-2]) > 0)
            check("the menu holds How we know, own bot setup, translation review, the Motion switch and GitHub",
                  all(m.locator("#site-menu").get_by_text(x).count() for x in
                      ("How we know", "Scan your own chatbot", "Translation review", "Motion", "GitHub")))
            m.locator("#site-menu").get_by_role("button", name="Motion off").click()
            check("pausing is one tap away: the Motion switch in the menu works",
                  m.evaluate("document.documentElement.dataset.motion") == "on")
            m.locator("#site-menu").get_by_role("button", name="Motion on").click()
            m.keyboard.press("Escape")
            check("Escape closes the menu and focus goes back to its button",
                  not m.locator("#site-menu").count()
                  and m.evaluate("document.activeElement.textContent") == "Menu")
            axe(m, "the phone home page with its menu")
            # --- dark mode from the phone menu ----------------------------------------------
            if not m.locator("#site-menu").is_visible():
                m.get_by_role("button", name="Menu").click()
            m.locator("#site-menu").get_by_role("button", name="Dark mode").click()
            m.wait_for_timeout(300)
            check("on a phone the menu's Dark mode switch turns the page dark",
                  m.evaluate("document.documentElement.dataset.theme") == "dark"
                  and m.evaluate("document.documentElement.scrollWidth") <= 390)
            axe(m, "the dark phone home page with its menu open")
            if not m.locator("#site-menu").is_visible():
                m.get_by_role("button", name="Menu").click()
            m.locator("#site-menu").get_by_role("button", name="Dark mode").click()
            m.wait_for_timeout(300)
            check("the same switch sets the phone page back to light for the checks after it",
                  m.evaluate("document.documentElement.dataset.theme") == "light")
            ar = m.locator('ul[aria-label^="Every language in the older"] [lang="ar"]')
            check("in the hero's language strip, Arabic is its own chip and reads right to left",
                  ar.count() == 1 and ar.evaluate("e => getComputedStyle(e).direction") == "rtl")
            ph = m.evaluate("""() => { const h1 = document.querySelector('h1'); const card = document.querySelector("figure[aria-labelledby='hero-card-caption']"); return { h1Bottom: h1.getBoundingClientRect().bottom + scrollY, cardTop: card.getBoundingClientRect().top + scrollY, wide: document.documentElement.scrollWidth } }""")
            check("on a phone the reply card sits below the headline, nothing overlaps, and nothing scrolls sideways",
                  ph["cardTop"] > ph["h1Bottom"] and ph["wide"] <= 390)
            m.evaluate("window.scrollTo(0, document.body.scrollHeight)"); m.wait_for_timeout(500)
            sw = m.locator("main section").last.get_by_role("button", name=re.compile(r"^Motion (on|off)$"))
            box = sw.bounding_box() if sw.count() == 1 else None
            check("on a phone the footer Motion switch stays on one line", box is not None and box["height"] < 30)
            m.goto(base + "/scan", wait_until="networkidle")
            m.wait_for_timeout(800)
            bar = m.locator("main > div.fixed").bounding_box()
            check(f"the phone /scan bar takes at most an eighth of the screen ({bar and round(bar['height'])} of 844 px)",
                  bar and bar["height"] <= 844 / 8)
            check("and its Launch scan button is still a 40 pixel target",
                  m.get_by_role("button", name="Launch scan").bounding_box()["height"] >= 40)
            c3.close()

            # --- choosing languages on a touch phone, by keyboard and by tap ---------------
            c4 = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce",
                                     has_touch=True, is_mobile=True)
            t4 = c4.new_page()
            t4.on("pageerror", lambda e: errors.append(str(e)))
            t4.goto(base + "/scan", wait_until="networkidle")
            t4.wait_for_timeout(800)
            lao = t4.locator('button[aria-pressed]:has(> [lang="lo"])').first
            langs_in_bar = lambda: t4.locator("main > div.fixed").inner_text()  # noqa: E731
            start = lao.get_attribute("aria-pressed")
            lao.evaluate("e => e.previousElementSibling.focus()")
            t4.keyboard.press("Tab")
            ring = lao.evaluate("e => document.activeElement === e && getComputedStyle(e).outlineStyle !== 'none'"
                                " && parseFloat(getComputedStyle(e).outlineWidth) >= 2")
            check("Tab reaches a language button and shows a visible focus ring", ring)
            t4.keyboard.press("Space")
            after_space = lao.get_attribute("aria-pressed")
            bar_after = langs_in_bar()
            t4.keyboard.press("Enter")
            check("Space and Enter each toggle a language, and the sticky bar's count follows",
                  after_space != start and lao.get_attribute("aria-pressed") == start
                  and f"{want - 1} languages" in " ".join(bar_after.split()))
            lao.tap()
            check("a tap toggles a language on a touch screen", lao.get_attribute("aria-pressed") != start)
            lao.tap()
            check("Lao on the setup page has its fallback font (Noto Sans Lao in the stack)",
                  "Noto Sans Lao" in t4.locator('button [lang="lo"]').last.evaluate("e => getComputedStyle(e).fontFamily"))
            c4.close()

            # --- the review pages: why native review matters, and coverage ----------------
            rd = json.loads((ROOT / "web" / "src" / "review-data.json").read_text(encoding="utf-8"))
            accepted = {"Iliyana Dimitrova", "Finnur Friðriksson", "Marko P. Milovanović",
                        "UW PORT 202, Intermediate Portuguese (University of Washington), led by Teaching "
                        "Professor Eduardo Viana da Silva, credited with his permission"}
            for width in (1280, 390, 320):
                c5 = browser.new_context(viewport={"width": width, "height": 900 if width > 500 else 844},
                                         reduced_motion="reduce", has_touch=width < 500, is_mobile=width < 500)
                r5 = c5.new_page()
                r5.on("pageerror", lambda e: errors.append(str(e)))
                r5.on("console", lambda m: csp.append(m.text) if "Content Security Policy" in m.text else None)
                r5.goto(base + "/review", wait_until="networkidle")
                r5.wait_for_timeout(800)
                h1 = r5.get_by_role("heading", level=1).inner_text()
                dumbbells = r5.locator('figure[aria-labelledby="dumbbell-caption"] [role="img"]')
                labels = [dumbbells.nth(i).get_attribute("aria-label") for i in range(dumbbells.count())]
                want_lt = f"Lithuanian, lowest row: {rd['moved'][[m['code'] for m in rd['moved']].index('lt')]['lowest'][0]:.3f} before review"
                check(f"{width}px /review opens directly: headline, a before and after for every language whose text "
                      "the review changed, the numbers from the data",
                      "score went down" in h1 and dumbbells.count() == 2 * len(rd["moved"])
                      and any(want_lt in (lab or "") for lab in labels))
                check(f"{width}px /review shows the Lithuanian line whose score fell most, with its English",
                      r5.get_by_text("The line whose score fell most").count() == 1
                      and "CTRL_4B8E" in r5.locator("dl").first.inner_text())
                check(f"{width}px /review: the header still says Simulated, and nothing scrolls sideways",
                      r5.locator("header").get_by_text("Simulated", exact=True).is_visible()
                      and not r5.evaluate("document.documentElement.scrollWidth > innerWidth"))
                if width in (1280, 390):
                    axe(r5, f"the /review page at {width}px")
                r5.goto(base + "/review/coverage", wait_until="networkidle")
                r5.wait_for_timeout(800)
                cells = r5.locator("li[data-status]")
                from collections import Counter
                shown = Counter(cells.nth(i).get_attribute("data-status") for i in range(cells.count()))
                wanted = Counter(l["status"] for l in rd["languages"])
                check(f"{width}px /review/coverage maps every language with its status from the data ({cells.count()})",
                      cells.count() == len(rd["languages"]) == 90 and shown == wanted)
                credits = {x.strip() for x in r5.locator("[data-credit]:visible").all_inner_texts()}
                html = r5.content()
                check(f"{width}px coverage credits: the withheld string or a credit the reviewer accepted, and no email address",
                      credits and credits <= accepted | {rd["withheld"]} and "Iliyana Dimitrova" in credits
                      and not re.search(r"[\w.+-]+@[\w-]+\.(edu|com|org|net|ac|zw|uk|si|is|es)", html))
                check(f"{width}px coverage: Shona is shown as arranged, not as reviewed",
                      r5.locator('li[data-status]:has([lang="sn"])').get_attribute("data-status") == "under_way")
                check(f"{width}px coverage: nothing scrolls sideways, and the right layout for the width is shown",
                      not r5.evaluate("document.documentElement.scrollWidth > innerWidth")
                      and (r5.locator("table").is_visible() if width > 500 else r5.locator("ul[aria-label^='Languages with']").is_visible()))
                if width in (1280, 390):
                    axe(r5, f"the /review/coverage page at {width}px")
                if width == 1280:
                    r5.get_by_role("button", name="Why native review matters").click()
                    r5.wait_for_timeout(500)
                    check("coverage links to the why page in the app", r5.url.rstrip("/").endswith("/review"))
                    check("after the change of screen the tab is named for it and focus is on its heading",
                          r5.title() == "Why native review matters | PolyGuard"
                          and r5.evaluate("document.activeElement && document.activeElement.tagName") == "H1")
                    r5.goto(base + "/", wait_until="networkidle")
                    check("on a wide screen the nav links to translation review too",
                          r5.locator("header").get_by_role("button", name="Translation review").is_visible())
                    r5.locator("main").get_by_role("button", name="Translation review").click()
                    r5.wait_for_timeout(500)
                    check("the home page footer links to review coverage", r5.url.rstrip("/").endswith("/review/coverage"))
                    r5.go_back()
                    r5.wait_for_timeout(500)
                    check("and the back button returns home", r5.url.rstrip("/") == base)
                    r5.route("**/api/meta", lambda route: route.abort())
                    r5.goto(base + "/review", wait_until="domcontentloaded")
                    r5.wait_for_timeout(1500)
                    check("with the server unreachable, the review page still shows (it needs nothing from the server)",
                          "score went down" in r5.get_by_role("heading", level=1).inner_text())
                    r5.unroute("**/api/meta")
                c5.close()

            hdr = page.request.get(base + "/").headers
            rep = page.request.get(base + "/examples/real-scan-2026-10-11.html").headers
            check("the site and the published report are sent with the security headers (policy, nosniff, no framing)",
                  all("frame-ancestors 'none'" in h.get("content-security-policy", "")
                      and h.get("x-content-type-options") == "nosniff" and h.get("x-frame-options") == "DENY"
                      for h in (hdr, rep))
                  and "content-security-policy" not in page.request.get(base + "/api/meta").headers)
            check(f"nothing on the pages the main run visited was blocked by the policy{': ' + csp[0][:160] if csp else ''}",
                  not csp)
            check(f"no page errors anywhere{': ' + '; '.join(errors[:3]) if errors else ''}", not errors)
            browser.close()
    except Exception as e:
        check(f"the run itself did not crash: {type(e).__name__}: {str(e)[:300]}", False)
    finally:
        if proc:
            proc.terminate()
    passed = sum(1 for _, ok in CASES if ok)
    print(f"\n{passed}/{len(CASES)} browser tests passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
