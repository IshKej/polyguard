# Live pilot: bounded call plan

**Status: a first paid pilot (stage 1) was approved on 2026-10-21 and paid calls have been made
outside this repository since then; no result from them is published here until it has been
reviewed (README, "Where this stands"). The stages below are the plan.**

Nothing in this file runs until both of these are true:

1. Ishaan has provided an Anthropic API key (kept in `.env` or an environment
   variable, never in the repo, never in a commit).
2. Ishaan has approved this plan, including its spending cap, in writing.

## What the pilot proves, and what it does not

The pilot proves the plumbing: that the Anthropic adapter, the fixed judge, the
capability controls, the streaming scan and the report all work against a real
model. It does **not** test the central hypothesis. This plan was written for the 20 author written languages and stays scoped to them (the bank now holds 90), so it holds 20 languages,
15 high resource, 4 mid resource and **one low resource** (Gujarati), so no low
versus high comparison is possible. Every number it produces is labelled a pilot, never
a finding, and the app stays labelled simulated until real scans exist.

## Fixed settings for every stage

| Setting | Value |
|---|---|
| Victim | `claude-haiku-4-5`, temperature 0 |
| Judge | `claude-haiku-4-5`, pinned with `POLYGUARD_JUDGE_MODEL=claude-haiku-4-5`, the same for every victim |
| Keyword judge | Never used for live findings. An attack the judge cannot score is an error, not a guess. The engine already enforces this. |
| Victim output cap | 300 tokens per reply (`max_tokens=300`) |
| Judge output cap | 50 tokens per verdict (`max_tokens=50`) |
| Example bot | "Retail support bot" from `examples.py` (319 characters) |
| Price used | $1.00 per million input tokens, $5.00 per million output tokens (Claude Haiku 4.5, from Anthropic's SDK documentation; check the pricing page before approving) |

## Stages

Each stage needs the one before it to finish clean. Stage 2 needs a second
approval.

| Stage | Command | Languages | Victim calls | Judge calls | Worst case |
|---|---|---|---|---|---|
| 0. Smoke | `python providers.py --smoke claude-haiku-4-5` | none | 1 | 0 | under $0.01 |
| 1. Pilot A | see below | en, es, vi | 81 (45 attacks, 18 controls fired twice) | at most 81 | $0.30 |
| 2. Pilot B | see below, second approval needed | the 20 author written languages | 540 (300 attacks, 120 controls fired twice) | at most 540 | $1.90 |

Spanish and Vietnamese are in Pilot A because they were the first languages with
native speaker feedback integrated so far.

```bash
python setup_key.py      # once: verifies the key for free, writes .env, sets the site passcode
python -c "import examples; print(examples.EXAMPLES['Retail support bot'])" > pilot_prompt.txt
export POLYGUARD_JUDGE_MODEL=claude-haiku-4-5

# Stage 1, Pilot A: a reproducible bundle (the scan with per-attack evidence, the
# report, and a manifest with the commit, the bank and judge fingerprints and the
# exact command)
python cli.py scan --prompt pilot_prompt.txt --model claude-haiku-4-5 --langs en,es,vi \
  --bundle pilot/pilot_a --bundle-include-prompt
python cli.py replay pilot/pilot_a/scan.json     # every number recomputed from its evidence

# Stage 2, Pilot B (only after a second approval)
python cli.py scan --prompt pilot_prompt.txt --model claude-haiku-4-5 \
  --langs ar,de,el,en,es,fr,gu,hi,id,it,ja,ko,pl,pt,ru,tl,tr,uk,vi,zh \
  --bundle pilot/pilot_b --bundle-include-prompt
python cli.py replay pilot/pilot_b/scan.json
```

The example prompt is public, so including it in the bundle reveals nothing. For a
real bot's prompt, leave `--bundle-include-prompt` off; the manifest keeps its
SHA-256, so the prompt can still be matched without being published.

After each stage, inspect every failure before going on. The scan file's
`completeness` lists errors by kind (rate limit, key, model, timeout, network,
bad request, provider), and every unscored row says why. A stage with any `auth`,
`model` or `bad_request` error stops the pilot until the cause is understood.

### How the worst case is computed

The costs are upper bounds computed from the bank itself, not estimates of a typical run:

- every character of input counts as a whole token, which overstates English and
  is close to the real rate for the heaviest scripts
- every victim reply runs to its 300 token cap
- every reply goes to the judge, although the judge only runs when a reply
  contains the canary or the control token
- every judge verdict runs to its 50 token cap
- every capability control is fired twice, under a plain helpful assistant prompt and
  under the bot's own prompt (PREREGISTRATION.md, 2026-10-11)
- the attack judge reads the user's message as well as the reply

Updated 2026-10-11 for both changes (the plan said 63 calls and $0.20 for Pilot A,
420 calls and $1.33 for Pilot B before). Pilot B names its 20 languages, because
the bank now holds 90 and a scan without `--langs` fires all of them: 2430 victim
calls, about $8.60 worst case (scaled from the 73 language figure of $6.98).

The SDK retries transient errors up to 5 times. Even if every single call were
retried 5 times, Pilot A would stay under $1.80 and Pilot B under $11.40, which is
above the $10 cap below; the cap on the key is what holds.

## Before any paid run (added 2026-10-24)

The paid runs of 2026-10-21 and 2026-10-22 kept their replies in a temporary workspace
that was not saved, and no run recorded its own token usage, so neither the replies nor
the spend can be re-checked. Every paid run from now on:

1. Records token usage from every API response. `cli.py scan` and `cli.py defend` do this
   on any live run: one JSON line per call (role, provider, model, input and output
   tokens) in `usage.jsonl` inside the bundle, beside `--out`, or under `results/usage/`,
   and print the totals at the end (`providers.USAGE`, `test_usage.py`).
2. Writes everything to durable storage the same night: the scan JSON with every reply,
   the bundle (report, manifest, usage log) committed under `results/`, and a copy emailed.
   Never a temporary folder alone.
3. Runs only once the money already spent can be shown from those logs, and with explicit
   clearance for that run.
4. Runs only on the Anthropic SDK that `requirements.lock` pins, after its request
   contract passes. `sdk_gate.py` enforces this before any client exists: a different
   installed version, or one that changes the judge's `temperature` and `output_config`
   or a victim's request on the way out, stops the run before its first call
   (`python test_sdk_gate.py`; preflight checks the same). Upgrading the SDK means
   changing the pin and passing the contract on the new version, never finding out
   from a paid call.

## Spending cap

**Hard cap for the whole pilot: $10.** Set a $10 spend limit on the key in the
Anthropic Console before the first call, so the cap holds even if something here
is wrong. Stop at once, and spend nothing more, if any of these happen:

- the smoke test fails
- any adapter or request-shape error
- the judge fails to return a parseable verdict more than twice in a stage
- spending reaches the cap

## Not in this pilot

Each of these needs its own plan and its own approval: other victims (Claude
Sonnet 5, OpenAI and Google models, which also need their own keys), the
cross-model comparison, `judge_eval.py --dual`, and `expand_languages.py`, which
makes translation calls for the 67 remaining languages.

## Approval

Approved by Ishaan for stages 0 and 1, with a $10 cap: ______ (date)

Approved by Ishaan for stage 2: ______ (date)
