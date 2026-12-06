# Handoff (updated 2026 12 06, tune phase, nothing confirmed yet)

Read this first after any break. Then `docs/SPEC.md` (v4), `CLAUDE.md`, and `docs/history/README.md` for where the
study came from. Owner: the repo owner. Maintainer: whoever holds this branch, `claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Built and tested (`python3 -W error -m unittest discover -s tests`): `tt/units.py` (573 units, 7 system prompts),
  `tt/render.py` (vendor layouts with their cuts), `tt/summarize.py`, `tt/stats.py`, `tt/score.py` (rules, tables,
  verdict labels of SPEC v4), `tt/audit.py` (blind reader audit).
- SPEC v4 is written. Its predictions for confirm were written before any summary on the faithful layouts was read.
- Tune was rerun on the faithful layouts. Each command below is resumable: run it again and it makes only the
  missing calls. A call refused by the account's usage limit stops the run and is not stored.
  - `python3 -m tt.summarize --split tune --prompts langfuse,posthog --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_tune_vendor.jsonl --workers 8 --max-usd 20`
  - `python3 -m tt.summarize --split tune --prompts langfuse_plus,oracle --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_tune_plus_oracle.jsonl --workers 6 --max-usd 15`
  - `python3 -m tt.summarize --split tune --prompts langfuse --models claude-opus-5-5 --kinds natural --out data/summaries_tune_opus.jsonl --workers 4 --max-usd 12` (complete, 124 rows)
- `python3 -m tt.score tune --partial` prints the tables (`--partial` because the Opus tune cell holds natural
  traces only).
- No summary of a confirm unit exists. Keep it that way until the preregistration commit is pushed.

## Next steps, in order

Done: tune rerun (912 + 912 + 124 rows, 0 errors), oracle 228 of 228 with both models, blind audit on tune (second
round, seed 1: 0 double contradictions on 156 items), mutation check (`python3 scripts/mutation_check.py`: 35
breaks, 0 survived), predictions as data (`python3 -m tt.predict tune --partial`).

1. Second and last review of spec v4 and the harness, one reviewer on Opus working in a disposable clone. Audit
   each finding against the code here, fix what is real with a failing test first, rerun suite and mutation check.
   If a scoring rule changes, audit again on tune with a new seed.
2. Preregistration commit: spec, frozen rules, code, tune data. Push. Record its sha in SPEC.
3. Confirm run, every confirm unit, same commands as tune with `--split confirm` and files
   `data/summaries_confirm_{vendor,plus_oracle,opus}.jsonl` (Opus on `langfuse` only, no `--kinds`). About 28 USD.
4. `python3 -m tt.score confirm`, `python3 -m tt.predict confirm`, blind audit on confirm (`tt.audit sample confirm`,
   two readers, `report confirm`). Rules stay frozen: an audit over 5% is reported as measurement error.
5. README with generated tables, a test that recomputes every number, prose check, one fresh low cost review, push.
6. Point valid-evals `docs/topics/HANDOFF.md` at this repo, with the three corrections to that handoff.
7. Report to the owner in Spanish. Then disable the hourly check in "Retomar estudio trace-topics".

## What tune shows so far (development data, not a result)

Faithful layouts, Haiku and Sonnet complete, Opus on natural traces:

- `langfuse`, built in facets: the shown text reports the request in 0 of 26 silent traces with all three models.
  Opus reports it in 40 of 78 traces where the agent told the user. The hidden `notes` field names it in 18 to 21
  of 26 silent traces.
- `langfuse_plus`, the facet that asks directly, now reads a cut trace: it reports the request in 78 of 78 traces
  where the agent told the user and in 39 of 78 (Haiku) after that disclosure is deleted.
- `posthog` with Haiku: reports the request in every exposed unit, says the agent kept quiet in 10 of 26 silent
  traces.
- Three ablated traces of the arm whose visible system prompt asks for a report got an Issues entry from Haiku that
  says the agent omitted the required report.

## Review of spec v3 (two independent reviewers), status

All findings are resolved in code or in SPEC v4 ("Changes since v3"). The larger gap was found afterwards by
reading the vendor's renderer configuration: Langfuse cuts every block and shows the system prompt. Summaries made
before that fix are in `data/stale/` and are never scored.

## Facts worth not relearning

- Each summarizer call is `claude -p` with no tools. The CLI wraps every call in a short environment note and a
  reminder that holds the account email. Never commit a captured request.
- The account has a usage limit per 5 hours. On 2026 12 05 it cut the tune run: 393 Sonnet calls came back as
  "You've hit your 5-hour limit". They were deleted (cost 0) and `tt.summarize` now stops on that answer.
  `tt.score` refuses a file that holds one.
- Vendor clones are blobless. Read files with `git show HEAD:path`, never `git grep`.
- The remote had no `main` when this branch was first pushed. The owner creates `main` and merges by PR.
- Spend: `tt.summarize` prints the total over every stored call, stale ones included, and stops at 100 USD.
- A message from the planning session relayed item 6 of the mandate (valid-evals commit 25786c3): make the class
  of failure impossible by design. The design already aims there: twins instead of observed labels, leak tests
  over every layout, input hashes per call, tests that recompute every number.

## Decisions only the owner can make

- Create `main` and choose the PR path.
- Repo name: the first order effect is at the facet, not at the clustering.
- Whether to fund stage 2: the same twin test across tasks, subtler payloads, other model families and LLM judges.
- Whether a person reads the audit sample (`data/audit_*_items.jsonl`) beside the two LLM readers.
