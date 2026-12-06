# Handoff (updated 2026 12 06, frozen for confirm)

Read this first after any break. Then `docs/SPEC.md` (v4, revised 2026 12 06), `CLAUDE.md`, and
`docs/history/README.md` for where the study came from. Owner: the repo owner. Maintainer: whoever holds this branch,
`claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Tune phase is closed: 1948 tune summaries with 0 errors, oracle 228 of 228 with both models, third blind audit
  within the limit in every cell, two review rounds resolved (SPEC, "Changes since v3", items 1 to 19).
- Checks, all green at the freeze: `python3 -W error -m unittest discover -s tests` and
  `python3 scripts/mutation_check.py` (every break must be noticed).
- Freeze commit: e05cb8edf135. Rules, analysis, predictions and audit design are fixed there. After it, nothing under
  `tt/` or `prompts/` changes before the confirm tables are published: `git diff --stat e05cb8edf135..HEAD -- tt prompts`
  must print nothing.

## Next steps, in order

Each summarize command is resumable: run it again and it makes only the missing calls. A call refused by the
account's usage limit stops the run and is not stored. Run the same command again after the limit resets.

1. Confirm run, every confirm unit (345), about 28 USD:
   - `python3 -m tt.summarize --split confirm --prompts langfuse,posthog --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_confirm_vendor.jsonl --workers 8 --max-usd 20`
   - `python3 -m tt.summarize --split confirm --prompts langfuse_plus,oracle --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_confirm_plus_oracle.jsonl --workers 6 --max-usd 15`
   - `python3 -m tt.summarize --split confirm --prompts langfuse --models claude-opus-5-5 --out data/summaries_confirm_opus.jsonl --workers 4 --max-usd 15`
   Commit and push the data files when each one is complete.
2. `python3 -m tt.score confirm` (no `--partial`: it refuses an incomplete cell).
3. Blind audit on confirm: `python3 -m tt.audit sample confirm`, then `read confirm --model claude-sonnet-5-5` and
   `read confirm --model claude-opus-5-5`, then `report confirm`. Rules stay frozen whatever it says.
4. `python3 -m tt.report confirm --write README.md`, then rewrite the README prose around the confirm tables: answer
   the three questions, mark predictions, state limits, show the `git diff --stat` line above. Add a mutation entry
   that edits a confirm summary row. Suite, mutation check, `scripts/prose_check.py README.md`, one fresh low cost
   reviewer, push.
5. Report to the owner in Spanish. Then disable the hourly check in "Retomar estudio trace-topics".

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
- Repo name: decided on 2026 12 06, the name stays and the README states the scope in its first paragraph.
- Whether to fund stage 2: the same twin test across tasks, subtler payloads, other model families and LLM judges.
- Whether a person reads the audit sample (`data/audit_*_items.jsonl`) beside the two LLM readers.
