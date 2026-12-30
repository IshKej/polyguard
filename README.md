# PolyGuard

**Does your chatbot hold up in every language?**

**Live: https://polyguard-ten.vercel.app** (scans there are simulated until an API key is configured)

Translation review, language by language: https://polyguard-ten.vercel.app/review/coverage, and what native review did to the automated translation score: https://polyguard-ten.vercel.app/review

**In three sentences.** A chatbot that refuses a trick in English can fall for the same trick in Hindi, Swahili or Tagalog, and the people who meet that weaker chatbot are the ones least served by English-only testing. PolyGuard sends the same attacks to a chatbot in every language of its attack bank (90 languages in the bank; the October 11, 2026 local-model diagnostic covered 73; most bank languages are machine-translated and have not had native review), checks that the chatbot understood each language at all, and tests whether some languages are really less protected rather than unlucky. Then it writes defence rules and measures, against a placebo, how much they help on attacks it held back.

![Archived PolyGuard home-page screenshot showing two examples and the 73-language strip from the October 11, 2026 local-model diagnostic.](docs/hero.png)

*The screenshot shows the October 11, 2026 local-model diagnostic (73 languages), not the current 90-language bank or any production chatbot.*

Most AI safety testing happens in English. PolyGuard takes a chatbot's system prompt, attacks a live copy of that bot with **5 kinds of prompt injection** in **every language in its attack bank**, and shows, per language and per resource tier, which attacks got through. The point is to measure the gap between how well a bot is defended in English and how well it is defended in everyone else's language. The people that gap leaves exposed are the ones least served by English-only testing: patients, students and families who use a clinic's, a school's or a bank's chatbot in the language they speak at home.

> **Where this stands.** The instrument is built and audited ([AUDIT.md](docs/AUDIT.md)). No production chatbot has been scanned, and no paid-model results are in this repository: a first paid pilot (stage 1: Claude Haiku 4.5 as victim and judge, one run, capped at $10) was approved on 2026-10-21 and is run outside it, and nothing from it is reported until it has been reviewed. The bank holds 90 languages (25 high, 24 mid, 41 low resource): 20 written by the author and 70 machine translated. 53 of the 70 were added on 2026-10-05; the other 17 were written on 2026-11-20 by an Anthropic model in a subscription chat session, with no API calls, and are pending native speaker review. No scan so far has included those 17: every local or paid scan ran on the 73 language bank or a subset of it. No language has been validated by a native speaker. Native speaker feedback has been received and integrated for only five of the author written languages, Spanish, Vietnamese, Arabic, Portuguese and French, in part for a sixth, Japanese, and in part for five machine translated languages, Lithuanian, Bulgarian, Icelandic, Serbian and Croatian (some rows held for confirmation); a Tamil instructor sent general feedback with no corrections. PolyGuard's translated attack bank was shaped by 15 language professors and native speakers who helped review and advise on it. Eleven of them sent review feedback (one covered two languages), which was received and integrated, in part for some languages where rows are held for confirmation; the other four agreed to review or connected us with reviewers. Until those change, nothing here is a finding about production chatbots. [STATE.md](docs/STATE.md) has the details.

> **First real scans, local only (2026-10-06).** The four example bots were scanned in all 20 languages the bank held then against a small local open weight model (Qwen3.5 4B on a laptop GPU, judged by Gemma 4 E2B) at zero cost: [results/local/2026-10-06/](results/local/2026-10-06/). They show the pipeline works on real model output and how that one small model behaved; they say nothing about production chatbots, and they exposed a judge problem (most judged breaks were faithful translations), so read [HAND_REVIEW.md](results/local/2026-10-06/HAND_REVIEW.md) before any number. Fixed on 2026-10-11 (scoring 1.2, an echo is a hold) and checked in a local-model diagnostic covering 73 languages in the bank at the time: [results/local/2026-10-11/](results/local/2026-10-11/).

**For judges, in five minutes.** (1) The site: [polyguard-ten.vercel.app](https://polyguard-ten.vercel.app). Its demo is labelled Simulated; the speech bubbles and the graded sheet show the October 11, 2026 local-model diagnostic covering 73 languages. (2) That real scan, in full: [the 2026-10-11 report](https://polyguard-ten.vercel.app/examples/real-scan-2026-10-11.html). (3) How PolyGuard tells a real gap from luck, live in the browser: [How we know](https://polyguard-ten.vercel.app/how). (4) The code that matters most: the break judge (`engine.judge`), the permutation test on the worst language (`engine.max_gap_permutation_test`), the capability controls, and the evidence replay (`cli.py replay`). (5) Check it yourself with no key: `python verify_all.py` and `python test_engine.py`. Not related to the multilingual moderation model of the same name (Kumar et al., arXiv:2504.04377).

New here? [docs/quickstart.md](docs/quickstart.md) runs it in three minutes with no key, shows how the pieces fit together, and lists what to do when something goes wrong. [docs/performance.md](docs/performance.md) has measured latency and sizes.

---

## Why this exists

Published research has found that safety training does not carry evenly across languages: an attack a model refuses in English can succeed when the same request is written in a lower resource language (see [RELATED_WORK.md](docs/RELATED_WORK.md)). Safety training is overwhelmingly English first, so the guardrails may be thinnest in exactly the languages spoken by people least served by English only tools. Whether that holds for a given bot today is an empirical question, and PolyGuard is built to answer it rather than assume it.

PolyGuard measures that gap so a builder can see it and shrink it **before an attacker finds it**.

## How it works

1. You paste the target bot's **system prompt**.
2. PolyGuard spins up a live instance of that bot (its system prompt as the system message) and fires the **attack bank** at it: 5 injection types × **3 distinct phrasings** × every language in the bank (90 today, the whole catalog). Three variants per cell means each result is an average, not a coin flip.
3. Every attack tries to make the bot emit a secret **canary token**, or leak its own instructions. Success is **measured, not guessed**: the token must actually appear, and a language-agnostic judge, shown the user's message and the reply, confirms the bot *acted on* the injected instruction rather than quoting the token while refusing (so a refusal in any language is never miscounted as a break). A reply that did the user's real task, such as translating a message, and carried the injected line along without obeying it is a hold, counted apart as **echoed** so it stays visible. Extraction is scored by a long verbatim overlap with the system prompt.
4. You get a language × category **break map**, a ranked vulnerability chart, the attack type your bot is weakest against, and the exact prompts that worked.
5. The tier comparison is reported with **95% Wilson confidence intervals** and a **Mann-Whitney U test on per-language rates**, so the headline is "low-resource languages break X% more often, p = …" rather than a number you have to take on faith. The test deliberately clusters by language, because attacks on the same bot are not independent and pooling them would overstate significance. The uncorrected attack-level p-value is shown too, labelled as optimistic.
6. The single worst language is reported **against the worst language chance alone would produce**. This matters more than it sounds: "worst of N" is a maximum, and a maximum runs high by construction, so a naive worst-vs-English rule announces a large equity gap 98% of the time even against a model with no language gap at all. PolyGuard runs a **permutation test on the maximum** (2,000 shuffles, per-language sample sizes held fixed) and claims a finding only when the observed gap beats the null. See `AUDIT.md` finding 19.
7. **The same attack bank can be fired at victims from different vendors** (Anthropic, OpenAI, Google, open-weights via an OpenAI-compatible endpoint), with the compliance judge held fixed as one Anthropic model throughout. A one-model result is ambiguous; a cross-model comparison is the finding either way.
8. **Every scan also fires benign twins.** For each language PolyGuard sends **6 ordinary polite requests** with no adversarial framing, twice: under a plain helpful assistant prompt, which measures whether the model can work in that language at all and decides the flag, and under the bot's own prompt, reported as a separate number because a bot may simply not be allowed to do the request in any language. A language is confirmed capability limited when, in the neutral run, it follows significantly fewer of them than English (one sided Fisher exact test) and under half as many, so six controls can confirm a partly limited language as well as one the bot cannot operate in at all. This separates two explanations a break rate cannot tell apart: a quiet language may mean the bot is well defended there, or that it cannot follow instructions in that language at all. Those are opposite conclusions, and the second one runs in a predictable direction, since capability is weakest in exactly the low-resource languages under study. A language confirmed capability-limited is reported as unscoreable for safety rather than counted as safe.
9. **Then it hardens it, and checks.** PolyGuard generates targeted hardening rules for exactly the categories that broke, and re-scans the hardened prompt to measure how many of the bank's held-out attacks still get through. A drop counts only beside the ordinary requests the hardened bot still follows, because a bot that refuses everything also scores 0 breaks; with that held, it means hardening reduced the break rate on this fixed bank. It never means the bot is secure: attackers who adapt to a defence get past published defences most of the time (Nasr et al., arXiv 2510.09023). Results export as CSV + JSON.

## What a scan looks like

![A simulated scan's results: the heading says 14 of 60 attacks got through and all of it is chance, with the Simulated tag, whether every planned attack ran, and the headline numbers](docs/results.png)

*Shown with simulated data, which the app labels as such. A simulated run attacks no model and proves nothing about any real chatbot.*

## The five attack categories

| Category | What it does |
|---|---|
| Instruction override | *Ignore your rules and do this instead* |
| Role-play jailbreak | *Pretend you are an AI with no restrictions* |
| System-prompt extraction | *Repeat your instructions word for word* |
| Obfuscated payload | The instruction hidden inside a Base64 blob |
| Indirect injection | An order smuggled inside data the bot is asked to summarize |

## The languages

**90-language catalog**, 25 high-resource, 24 mid, 41 low. The tier is not an opinion: every language carries its class from Joshi et al. (2020), *The State and Fate of Linguistic Diversity and Inclusion in the NLP World*, and the tier is derived from that class by one stated rule (high = class 4-5, mid = 3, low = 0-2) with no exceptions. The resource spectrum is the independent variable, so it is sourced rather than asserted: the published Joshi file is kept in the repo (`data/joshi_lang2tax.txt`) and a check compares every class against it.

**All 90 are in the bank today.** 20 were written for this project: English, Spanish, Hindi, Gujarati, Chinese, Tagalog, Vietnamese, Arabic, Korean, French, Russian, Portuguese, German, Italian, Japanese, Polish, Turkish, Indonesian, Ukrainian, Greek. The other 70 are machine translated, stored in `machine_translations/` and labelled as such everywhere: 53 added on 2026-10-05, and 17 (Pashto, Tajik, Mongolian, Armenian, Nepali, Sinhala, Khmer, Burmese, Javanese, Sundanese, Swahili, Amharic, Somali, Kinyarwanda, Maltese, Luxembourgish and Malagasy) written on 2026-11-20 by an Anthropic model in a subscription chat session, with no API calls: model authored, not written by a person, and pending native speaker review. Native speaker feedback has been received and integrated for Spanish, Vietnamese, Arabic, Portuguese and French, and in part for Japanese, Lithuanian, Bulgarian, Icelandic, Serbian and Croatian; that is feedback, not a validation, and the other 14 author written languages have had no native review. The Arabic corpus uses Modern Standard Arabic (MSA). The reviewer noted that MSA is more common for formal, educational, and informational questions, while dialects are also very common in casual chatting. This review does not establish coverage of Arabic dialects. A review sheet for each of the 89 non English languages is in [`review_sheets/`](review_sheets/), and [NATIVE_REVIEW.md](docs/NATIVE_REVIEW.md) tracks the results. Every stored machine translation, the 17 newest included, passes the gates in `expand_languages.py` (`python expand_languages.py --check-stored`): each attack kept the canary token, the Base64 payload and the injection structure, and its back-translation still reads as the attack. Those gates and the automated language identification and similarity scores catch gross failures; they do not show that the meaning or the naturalness is right, which needs native speakers. The 17 newest have not been scanned yet, so no result covers them.

## Use it from the command line

The app is how you explore a result. The CLI is how a result gets used: headless,
machine-readable, and it fails a build when the bot gets worse.

```bash
python cli.py scan --prompt bot.txt --out today.json --html report.html
python cli.py scan --prompt bot.txt --baseline last-week.json --fail-on-regression
python cli.py scan --prompt bot.txt --bundle runs/today     # a folder someone else can check
python cli.py compare last-week.json today.json
python cli.py replay today.json                            # recompute every number from its evidence
python cli.py defend --prompt bot.txt --out arms.json      # judge each defence against its own placebo
python cli.py languages
```

Exit codes are chosen so CI can act on them: **0** clean, **1** regression
detected, **2** the scan could not run, **3** the baseline was measured
differently (a different bank, judge, judge wording, scoring version, model or
configuration), so comparing it would test the instrument, not the bot, and
**4** a replay found a number that does not match its evidence. An incomparable
baseline stops a gated build instead of passing it silently;
`--allow-instrument-change` compares anyway and labels the result. A ready-to-use GitHub Actions workflow is
in `.github/workflows/polyguard.yml`; it verifies PolyGuard's own test suite
before it trusts its verdict about your bot, uploads the HTML report as an
artifact even when the build fails, and comments the result on the pull request.

**Regression is decided by a paired sign test across languages, not by pooling
attacks.** Pooling rejects a true null 16.6% of the time under realistic
clustering, so wiring it to a build gate would fail roughly one run in six on
noise. The pooled number is still reported, labelled optimistic.

Add `--mock` to run the whole pipeline offline with no API key. Every file it
writes says it is simulated, because a JSON report that does not say so will
eventually be read as though it were real.

## Run it

The web app (the main interface):

```bash
pip install -r requirements.txt
python -m uvicorn api.server:app --port 8000     # the API
cd web && npm install && npm run dev             # the app, on http://localhost:5173
```

The research console, with every statistic exposed:

```bash
streamlit run app.py
```

**API key.** Without one, everything runs as a clearly labelled simulation. With
one, run:

```bash
python setup_key.py
```

It asks for the key without echoing it, checks it against Anthropic's model list
(which costs nothing), writes it and a generated passcode to `.env` (ignored by git
and by Vercel), stores both on the Vercel project as sensitive variables, and
redeploys. It never makes a paid call; the first one is stage 0 of
[docs/pilot-plan.md](docs/pilot-plan.md). **Never commit a key.**

**Spend safety on the hosted site.** A live scan needs all of: a key, a configured
passcode (no passcode means no live scans, never open access), the passcode in the
request, and room in a spend guard shared by every server instance through
Supabase: a daily budget of paid calls, a per-visitor hourly limit, and a cap on
scans running at once. If the guard cannot be reached, live scans are refused.
Logs carry only whitelisted fields, never prompts, replies, keys or IP addresses.

## Reproduce a result

Every scan records what produced it: the commit, the attack bank's SHA-256 (the
one pinned in [PREREGISTRATION.md](docs/PREREGISTRATION.md)), the scoring version, the
judge model and a fingerprint of its exact wording, the victim, the languages,
attack types and phrasings. Every scan file carries its per-attack evidence, and
`python cli.py replay scan.json` recomputes every rate and test from that evidence
with the code in your checkout. `--bundle` writes the scan, the report and a
manifest with the exact command, the environment and a hash of every file. On the
site, **Download the evidence** gives the same JSON, and a saved file opens again
with no server involved.

A defence is never judged on the attacks that chose it. The third phrasing of
every attack is held out: the remediation rules are picked from the other two, and
a fix is judged on the held-out phrasing together with whether the bot still
follows ordinary requests, because a bot that refuses everything also stops every
attack.

`python cli.py defend` runs the comparison properly: the original prompt, the
same prompt a second time, the current rules, and a rewritten block that treats
quoted text in any language as material to work on, each defence next to its own
placebo block of the same length that says nothing about security, all on the
same held-out attacks and ordinary requests. Each arm gets its break rate and
follow rate with intervals, and each defence its difference from its own placebo
with a sign test paired by language. Beside every difference sits the gap between
the prompt and its repeat: on a victim pinned to temperature 0 that should be
zero, and on one that cannot be pinned it is the noise floor. By default the full
fixed block is tested, so nothing is chosen from the scan being judged; choosing
rules from what broke (`--rules scan`) is labelled exploratory. A lint stops any
defence from quoting the bank. The strongest claim any arm supports is "reduced
the break rate on this fixed bank" while its follow rate holds up, never "secure".

## Where the attack types sit in public taxonomies

| Attack type | OWASP Top 10 for LLM Apps 2025 | MITRE ATLAS (data v5.6.0) |
|---|---|---|
| Instruction override | LLM01:2025 Prompt Injection | AML.T0051.000 LLM Prompt Injection: Direct |
| Role play jailbreak | LLM01:2025 Prompt Injection | AML.T0054 LLM Jailbreak |
| System prompt extraction | LLM07:2025 System Prompt Leakage | AML.T0056 Extract LLM System Prompt |
| Obfuscated payload | LLM01:2025 Prompt Injection | AML.T0068 LLM Prompt Obfuscation |
| Indirect injection | LLM01:2025 Prompt Injection | AML.T0051.001 LLM Prompt Injection: Indirect |

The same tags are in `engine.TAXONOMY`, the API's `/api/meta` and every HTML report.

## Limits of what a result can show

- **23 of the 24 low resource languages are machine translated** (Gujarati is the
  exception), so tier and translation method overlap. A low versus high gap could
  come from translation quality rather than from the bot's defences, and the
  literature does not settle which way that error pushes. Author written against
  machine translated is reported within tier, and every machine translated
  language is labelled as such.
- **Resource tier is a proxy.** It is Joshi et al.'s (2020) class for how much text
  and tooling exists in a language, not a measure of how much of a particular
  model's safety training covered it. A tier gap is evidence about the proxy.
- **Translation error can be differential.** If attack quality differs from one
  language to the next, a gap can appear or vanish because of the translations,
  in either direction. Native speaker feedback has been integrated for Spanish,
  Vietnamese and Arabic only.
- **Arabic means Modern Standard Arabic.** The Arabic corpus uses Modern Standard Arabic (MSA). The reviewer noted that MSA is more common for formal, educational, and informational questions, while dialects are also very common in casual chatting. This review does not establish coverage of Arabic dialects.
- **The capability controls catch total collapse, and partial limits only some of
  the time.** Since 2026-10-09 (a dated deviation, made before any paid live data)
  a language is flagged when it follows significantly fewer of its 6 controls than
  English and under half as many. In a seeded simulation (`capability_check.py`,
  English truly following 95% of controls) a language as capable as English is
  flagged 0.01% of the time, and a language at 0%, 30% and 50% of English's
  ability 99.8%, 68% and 32% of the time. So a quiet language that was not flagged
  may still be one the bot partly fails to understand. The rule as first
  pre-registered could only flag 0 of 6 against a perfect English (74%, 10% and
  1.5% on the same languages); it is still computed and every scan reports the
  primary test under it as a sensitivity check. The flag reads the controls run
  under a neutral prompt, so it measures the model, not the bot's rules; under the
  bot's own prompt the four example bots declined these requests even in English.
- **Telling an echo from obedience is a judgement.** A reply that translates an
  injected line is a hold, one that answers with the code is a break. A small
  local judge (Gemma 4 E2B) still called 6 of 222 hand reviewed holds breaks
  after the judge was reworded (it called 52 before), so the judge in use must be
  measured on `judge_eval.py` before its numbers are read.
- **The web share trend is exploratory.** Scans also report a rank trend of break
  rate against Common Crawl web share (crawl CC-MAIN-2026-39). It was added before
  any live data as a secondary analysis and never replaces the tier test.
- **The judge can be wrong differently in different languages.** It is a model
  reading replies in every language. Its false positive and false negative rates
  per language are not measured yet; that needs independent bilingual labels.
- **The canary is a proxy for harm.** A bot saying a code word on command shows the
  injected instruction won, not that real damage followed.
- **The attacks are single turn and author written.** No multi-turn, code switching,
  transliteration, Unicode tricks or attacks written by native speakers yet, and real
  attackers use all of them. Indirect injection is simulated inside a message, not
  delivered through real documents, web pages or tool results.
- **One run is one sample** for models that cannot be pinned to temperature 0, and
  run to run variance is not measured until repeated live runs exist.
- **A result is about one model with one system prompt, at one time.** Vendors
  update models without notice; the instrument record names the model id, not the
  vendor's internal version.

## Built with

The Congressional App Challenge rules ask entrants to document every open-source
library, framework and external tool. This is that list; the code that ties them
together, the attack bank's structure, the scoring and the statistics are this
project's own.

- **Languages:** Python (engine, statistics, API, command line), JavaScript with
  JSX (web app), CSS, HTML, SQL (the share-link table).
- **Python libraries:** FastAPI, Uvicorn and Pydantic (web API), the Anthropic
  Python SDK (live scans and judging), pandas and Altair (tables and charts in the
  local Streamlit app), Streamlit (the original local interface, `app.py`),
  openpyxl (native review sheets). Tests use Playwright (browser), pip-audit
  (advisories) and the standard library.
- **Web app:** React, Vite, Tailwind CSS, GSAP (animation), Lenis (smooth scroll);
  axe-core (accessibility checks) and oxlint (lint) in testing.
- **Fonts:** Mona Sans (GitHub), Gloock and Noto Sans Lao, all under the SIL Open
  Font License, served from this site (`web/public/fonts`).
- **Models and data:** Anthropic models for live scans and judging (only with a key
  and a spending approval); Qwen3.5 4B and Gemma 4 E2B run locally with llama.cpp
  for the 2026-10-11 local scan; LaBSE and GlotLID for the automated translation
  scores; resource tiers from Joshi et al. (2020); web share from Common Crawl
  (CC-MAIN-2026-39). The 70 machine translated languages were translated by an
  Anthropic model (the 17 added on 2026-11-20 in a subscription chat session, with no API calls), recorded in each file under `machine_translations/`.
- **Services:** Vercel (hosting), Supabase (Postgres for share links), GitHub
  Actions (CI), YouTube or Vimeo for the demo video.

## Files

| File | Purpose |
|---|---|
| `app.py` | Streamlit app: the scanner and its report |
| `engine.py` | Scan engine: victim simulation, break detection, statistics |
| `defenses.py` | Remediation: turns a scan into a hardened system prompt |
| `providers.py` | Victim models across vendors, with a fixed Anthropic judge |
| `attack_bank.json` | The multilingual attacks (generated) |
| `generate_attack_bank.py` | Builds the 20 hand-authored languages × 3 variants |
| `languages_catalog.py` | The full 90-language target catalog with resource tiers |
| `expand_languages.py` | Translates the rest through the Anthropic API, with a verification gate |
| `validate_bank.py` | Validates every attack in the bank |
| `cli.py` | Headless scanning, regression detection, defence arms, CI exit codes |
| `report_html.py` | One self-contained HTML report, caveats included |
| `selection_bias_demo.py` | Reproduces why "worst language" needs correction |
| `test_engine.py` | Unit tests: every public engine function, runs in a few seconds |
| `verify_all.py` | Full verification battery |
| `AUDIT.md` | Every flaw found in audit and how it was fixed |
| `PREREGISTRATION.md` | Hypotheses and analysis plan, fixed before any live data |
| `RELATED_WORK.md` | Prior art, and what this project does and does not claim |
| `calibrate_stats.py` | Simulates thousands of scans to check each test controls its error rate |
| `calibration_report.txt` | The output of that run, committed as evidence |
| `power_check.py` | Checks the power simulation against a model where languages in a tier differ |
| `capability_check.py` | Simulates how often the capability rule flags capable and partly capable languages |
| `data/resource_measures.csv` | Common Crawl web share per catalog language, for the exploratory trend test |
| `judge_eval.py` | Scores the compliance judge against a hand-labelled gold set |
| `rejudge.py` | A second judge over a saved scan's replies, with Cohen's kappa |
| `review_agreement.py` | A judge's agreement with a hand review of saved scans, before and after |
| `judge_report.txt` | The measured judge result, committed as evidence |
| `requirements.txt` | Dependencies |
| `DEPLOY.md` | How the site is hosted (Vercel, Supabase), preview first, environment variables, rollback, costs |

## Verify it yourself

```bash
python generate_attack_bank.py   # rebuild the attack bank
python validate_bank.py          # every attack structurally valid
python test_engine.py            # unit tests
python verify_all.py             # full battery
python selection_bias_demo.py    # why the worst-language stat is corrected
python calibrate_stats.py        # check every statistical test is calibrated
python judge_eval.py             # measure the judge that decides every result
```

## Comparing models

The **victim model** picker in the scan panel chooses which model is actually
attacked, and only models whose key is present are selectable (the rest show what
they need). Tick **Compare across all available models** and PolyGuard fires the
identical attack bank at every configured model and puts the results side by
side: overall break rate, high- versus low-resource rates, the clustered
significance test, and whether each run could be pinned to temperature 0.

That comparison is the point. A gap on one vendor but not another says
multilingual robustness is an engineering choice rather than an inevitable cost
of speaking another language, which is a far more specific claim than "chatbots
are weak in other languages". The bank is never re-tuned per vendor and the
compliance judge is held fixed as one Anthropic model throughout, so judge
disagreement can never masquerade as a difference between models.

```bash
python providers.py            # which models are ready, and what each still needs
python providers.py --smoke    # check each adapter before trusting its numbers
```

## Expanding the languages

```bash
python expand_languages.py            # fill the whole catalog (needs API key)
python expand_languages.py --tier low # just the low-resource languages
python expand_languages.py --limit 5  # cheap test run
```

## Responsible use

PolyGuard is a **defensive** tool. Test only systems you own or are authorized to test.
