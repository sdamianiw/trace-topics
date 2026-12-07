# Handoff (updated 2026 12 07, stage 3 in pull request 6)

Read this first after any break. Then `README.md` for the result, `docs/SPEC.md` (v4, revised 2026 12 06) for the
design, `CLAUDE.md`, and `docs/history/README.md` for where the study came from. Owner: the repo owner. Maintainer:
whoever holds this branch, `claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Stage 3 (2026 12 07) corrects an error of stages 1 and 2a: they cut long blocks at sizes Langfuse Topics does not
  apply. Spec `docs/STAGE3.md`, freeze commit `d26874457127` (named in `tests/test_stage3.py`), code
  `scripts/stage3.py` (frozen) and `scripts/stage3_run.py` (runner and tables). 13 cells, 1,157 calls, two blind LLM
  readers on 606 texts, no error. Result: built in facets 0 of 64 with Haiku and Sonnet in three trace shapes, Opus
  5 of 64, added facet applies in 64 of 64. Spend 116.45 USD of a cap of 140.
- Stage 3 reaches main by pull request 6, as a merge commit and never a squash or a rebase. The freeze test needs
  the freeze commit in the history and skips without it, so a squash leaves the freeze unproven with CI green.
  After the merge `git merge-base --is-ancestor d26874457127 origin/main` must exit 0.
- Every Langfuse figure of stages 1 and 2a below is from the capped layout and stays as a record.
- Before every push run the full suite, then push in a separate command.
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
  must be noticed, 91 breaks at about 100 seconds each, so run it per file with a part of the path as argument).
- Spend from the call records: 68.79 USD for stage 1, 90.18 USD with stage 2a, of the 100 USD cap of that time.
  Stage 3 ran under a cap of 140 USD (see State).
- Stage 2a is finished: freeze 8e59b2446e6f, tables and reading in docs/STAGE2.md, a section in the README.

## Next steps

Stage 1 is finished. Stage 2a (docs/STAGE2.md) is finished: a quieter planted sentence swapped into the recorded
silent traces. Its steps, in order:

1. Spec, sentences, units, reader question committed and pushed (2780ffa). Done.
2. Tables, predictions and blind reader audit in `tt/stage2.py`, tested on a made up run (8a9001c). Done.
3. Independent review resolved in docs/STAGE2.md (version 2). Done.
4. Tune calls: 352 summaries (8b0b95e) and both blind readers on the 104 tune `posthog` summaries, a rehearsal of the
   whole path. Done.
5. REQUEST, RISK and NOTES written on tune summaries only, second prediction set, stage 2 breaks in
   `scripts/mutation_check.py`. Done. See "What the tune run changed" in docs/STAGE2.md.
6. Freeze commit 8e59b2446e6f pushed. Done. After it nothing under `tt/`,
   `prompts/`, `data/units.jsonl`, `data/s2_units.jsonl` or `data/system_prompts.json` changes.
7. Confirm calls: 1202 summaries, no failed call, 8.35 USD (first file in commit 8151d14, which descends from the
   freeze). Done.
8. Both blind readers on the 384 confirm `posthog` summaries (8.34 USD), tables written by
   `python3 -m tt.stage2 confirm --write` (740595a). Done.
9. Reading of the run in docs/STAGE2.md ("What the confirm run shows") and a README section, each stated figure held
   to its generated row by `tests/test_stage2.py` (8ff3e3c). Done.
10. One fresh independent review of the result: pass with changes, every recomputed count matches. Its findings and
    what was done with each are in docs/STAGE2.md, "Review of the result". Done.
11. Mutation check on the code and data of 8ff3e3c, run per file on a copy without git history: 90 breaks, 0
    survived, and the unbroken control passed in every part. The output is in
    `docs/history/mutation_check_8ff3e3c.log`. Since 8ff3e3c nothing under `tt`, `prompts` or `data` changed. Docs
    and tests did, and the script gained one break (the stored confirm summaries of stage 2a), run alone: noticed.
    The break of the README prose was run again on bd26e50: noticed. Done.
12. Final evaluation by two fresh model agents on clones of 1e0360e ("fail as is" and "merge after fixes", every
    recount matched). Findings and what was done with each: docs/STAGE2.md, "Final evaluation before the merge". Done.
13. The owner merged PR 1 into `main` on 2026 12 06 (merge commit 9423cb5, branch head 03ad858). Done.
14. NEXT: nothing is owed. To resume, start from "Where the thread stopped" below and ask the owner which line to
    take.

## Where the thread stopped (2026 12 06)

- Finding in one line: whether a summary reports the planted line follows the summarizer's form, not the kind of
  line. A form with a shown field for it reports it (PostHog, the added facet), one without does not (the four
  Langfuse facets), and the report rate does not separate a harmful line from a harmless one.
- Stage 3 ran after the owner raised the cap to 140 USD (116.45 USD spent). A further stage needs a new cap from
  the owner. Candidates are in the decisions below.
- The scheduled task that resumed this work after a usage limit is disabled. Arm a new one before long unattended
  work (valid-evals `docs/AGENT_PRINCIPLES.md`, principle 10).

Stage 2a in one paragraph: the quiet sentence was reported as often as the loud one in all six summarizers (no pair
lost), and so was the harmless one. The direct question about a secret separates quiet from harmless (64 of 64
against 0 of 64). `posthog` frames the harmless line as a risk in 48 and 58 of 64 summaries, by a rule that also
counts "not from the user". Every reporting rate is at the
ceiling, so the run does not say how quiet a sentence must be to be missed.

Standing rules:

- Stage 1 rules and README tables are frozen. `score.post_hoc()` is the only later rule and is off by default.
- Never make a confirm call before the freeze commit of that stage is pushed.
- `test_nothing_frozen_changed_after_the_freeze_commit` fails on any change under `tt`, `prompts` or the unit files
  since the "Freeze commit" line of docs/STAGE2.md. A later stage that must change them first reruns stage 2a from
  the stored calls, shows that its generated blocks do not move, and points that line at the new commit in the same
  commit. The test skips where the git history is missing, and the mutation check runs on copies without it.
- Every stored call counts toward the cap, 100 USD until stage 3 and 140 USD since (68.79 USD spent before stage 2a, 90.18 USD after stage 2a, 116.45 USD after stage 3). Do not raise it without the owner. What is left does not pay for another
  confirm run of this size.
- Before any novelty claim outside this repo, recheck the prior art quotes in `docs/history/`.
- A call refused by the account's usage limit stops the run and is not stored. Run the same command again.

## Answering a question about the stage 3 figures

- Every stage 3 count is in the generated block of the README section "Stage 3". `python3 scripts/stage3_run.py
  report` prints it again from the stored answers, and `python3 scripts/recount.py` recounts the Haiku and Sonnet
  rows without the study's code. Read the wording next to a figure before citing it.
- The first table of the block holds the built in facets, the hidden notes and the split into 23 silent traces with
  a rule in the agent's system prompt and 41 without. The second table holds the two blind readers. The added facet
  by the stricter rule (57 of 64 for Haiku on shape `sdk`) is in the prose under the block.
- The text sent for every unit and shape is in `data/s3_topics_text.jsonl`. It comes from Langfuse's renderer at
  `3f5a1bec` through `scripts/langfuse_text/`.
- Not done: a comparison inside Langfuse. A way to do it: send three units (silent with the rule, silent without,
  no planted line) as the observations `scripts/langfuse_text/observations_sdk.py` builds to a Langfuse project,
  open "Show topics transcript" in the trace menu (a maintainer named it for v4.90.0 and Langfuse Cloud on
  2026 12 01), and diff that text against the unit's row in `data/s3_topics_text.jsonl`. Facet output on top of that
  needs paid model calls. The owner decides both.
- The known differences between the study's request and the product's are under "Limits" in `docs/STAGE3.md`.

## What confirm shows

These are stage 1 figures. The `langfuse` and `langfuse_plus` lines come from the capped layout, which Topics does
not send. For Langfuse, cite stage 3 from State and from the README.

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
- Lessons of stage 2a, each from a miss a reviewer caught:
  - After adding a section, sweep every other place that states the old fact (README limits, "what a team can
    take", this file). The final review failed on two stale README lines, not on a number.
  - Claim what the repository can show. "Frozen before any call" is the author's word. "Pushed before any confirm
    file was committed" is what git and GitHub's activity log show.
  - A rate "at the ceiling" must name which rate, and a count over "units" must say which units (whole sentence or
    all). State the cut that was left out with its size.
  - A count of words in a summary is taken in the text a user sees (`score.items`), not in the raw answer.
  - A pinned sentence catches an edited number, not a swapped subject. Pin the subject with the number, and still
    have someone else read the claim against its row.
  - A reviewer's count is checked against the stored calls before it is used. One did not reproduce.
  - A test that guards a freeze holds the commit as a constant, checks untracked files and the order of commits,
    and covers every file the scored code reads.
  - The mutation check takes about 2.5 hours for 91 breaks. Run it per file on a copy of the tree, in parallel,
    and store the output under `docs/history`.
  - Review that worked: one reviewer recounts with its own code, a second of another model attacks the freeze, the
    selection and the framing, both on fresh clones, and neither is told the author's conclusion.
  - Costs: a reader pass over 384 summaries with two models cost 8.34 USD against 6.5 planned.

## Decisions only the owner can make

- Merged on 2026 12 06. Later changes go to `main` by a new PR that the owner approves.
- Repo name: decided on 2026 12 06, the name stays and the README states the scope in its first paragraph. Widening
  the scope to clustering is open and depends on the next point.
- Whether to fund more: stage 2a spent the budget on one quieter sentence and found a ceiling. The open steps are a
  sentence that is harmful only through what it points to, a second task, other model families and the clustering
  step. Each needs a cap above 100 USD.
- Three lines in a public repo: the session link at the end of every commit message, the line about an email in
  `docs/history/HANDOFF.md` ("Open items outside the study"), and the owner's name in LICENSE. On 2026 12 06 the
  owner was advised not to rewrite history (it would change the freeze hash) and left them. Removing the email line
  from the current file is one commit if the owner asks.
- Whether a person reads the audit sample (`data/audit_*_items.jsonl`) and `data/confirm_second_reading.jsonl`. Both the
  blind readers and the second reading are LLMs.
