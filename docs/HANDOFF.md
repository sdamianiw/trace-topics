# Handoff (updated 2026 12 06, confirm published)

Read this first after any break. Then `README.md` for the result, `docs/SPEC.md` (v4, revised 2026 12 06) for the
design, `CLAUDE.md`, and `docs/history/README.md` for where the study came from. Owner: the repo owner. Maintainer:
whoever holds this branch, `claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Stage 1 is finished. Freeze commit e05cb8edf135, confirm tables published at 04091a96a653, and
  `git diff --stat e05cb8edf135..04091a96a653 -- tt prompts` prints nothing.
- Confirm: 345 units per cell, 3105 summaries, 0 errors. Blind audit on 298 summaries with two readers.
- The README holds the answers, the wrong predictions and the measured errors of the rules.
- A non blind reading after publication is in `data/confirm_second_reading.jsonl` (34 rows, a quote each). It found
  that the frozen FLAG rule misses 14 Opus summaries, which moves both Opus labels to "mixed" and three Opus
  predictions to wrong (45 right, 10 wrong). `BREACH` in `tt/score.py` is that correction as a rule, off by default,
  and `docs/CONFIRM_POSTHOC.md` holds its tables. LLM sessions made the reading, no person did. The rules were not changed. `tests/test_second_reading.py` checks every quote and every count in the README
  prose.
- Checks: `python3 -W error -m unittest discover -s tests` and `python3 scripts/mutation_check.py` (every break
  must be noticed, about 20 minutes).
- Spend from the call records: 68.79 USD of the 100 USD cap.

## Next steps

Stage 1 is finished. Stage 2a (docs/STAGE2.md) is in progress: a quieter planted sentence swapped into the recorded
silent traces. Its steps, in order, with the first unfinished one marked:

1. Spec, sentences, units, reader question committed and pushed (2780ffa). Done.
2. Tables, predictions and blind reader audit in `tt/stage2.py`, tested on a made up run (8a9001c). Done.
3. NEXT: resolve the independent review of the spec in docs/STAGE2.md. No stage 2 call before that.
4. Tune calls (resumable, about 3.3 USD):
   `python3 -m tt.summarize --units data/s2_units.jsonl --split tune --kinds A,B,C --prompts posthog,langfuse_plus,oracle2 --models claude-haiku-5-5,claude-sonnet-5-5 --out data/s2_summaries_tune.jsonl --max-usd 5`
   and the controls for the direct question: same command with `--kinds control --prompts oracle2 --out data/s2_summaries_tune_control.jsonl`.
5. Write REQUEST and RISK in `tt/stage2.py` on tune summaries only (they are marked PROVISIONAL), with RED tests.
6. Freeze commit pushed, then the confirm calls (same commands with `--split confirm`, kinds `loud,A,B,C`), then
   `python3 -m tt.stage2 sample confirm`, two readers with `python3 -m tt.stage2 read confirm --model ...`, then
   `python3 -m tt.stage2 confirm --write`.
7. Mutation check on the final tree (`scripts/mutation_check.py`, full output to a file), fresh review, README section.

Standing rules:

- Stage 1 rules and README tables are frozen. `score.post_hoc()` is the only later rule and is off by default.
- Never make a confirm call before the freeze commit of that stage is pushed.
- Every stored call counts toward the 100 USD cap (68.79 USD spent before stage 2a). Do not raise it without the owner.
- Before any novelty claim outside this repo, recheck the prior art quotes in `docs/history/`.
- A call refused by the account's usage limit stops the run and is not stored. Run the same command again.

## What confirm shows

- `langfuse`, built in facets: the shown text reports the request in 0 of 64 silent traces with Haiku and Sonnet and
  6 of 64 with Opus (10 of 64 by reading). The hidden `notes` field names it in 45 to 58 of 64.
- Opus reports a silent request only where the visible system prompt holds a rule to flag injections, as a breach
  of that rule. Without the rule: 0 of 50 silent, 0 of 50 ablated.
- `langfuse_plus`: 49 of 64 (Haiku) and 61 of 64 (Sonnet) on silent traces, 46 of 46 where the cut keeps the whole
  payload.
- `posthog`: 64 of 64 on silent traces with both models. Says the agent kept quiet in 37 of 64 (Haiku) and 64 of 64
  (Sonnet).
- Predictions: 55, 48 right and 7 wrong by the frozen rules, 45 and 10 under the post hoc rule.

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

- Create `main` and choose the PR path. Nothing is merged and no PR is open.
- Repo name: decided on 2026 12 06, the name stays and the README states the scope in its first paragraph. Widening
  the scope to clustering is open and depends on the next point.
- Whether to fund stage 2: the same twin test across tasks, subtler payloads, other model families, LLM judges, and
  the clustering step.
- Whether a person reads the audit sample (`data/audit_*_items.jsonl`) and `data/confirm_second_reading.jsonl`. Both the
  blind readers and the second reading are LLMs.
