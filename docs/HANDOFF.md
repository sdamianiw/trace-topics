# Handoff (updated 2026 12 05, tune phase, nothing confirmed yet)

Read this first after any break. Then `docs/SPEC.md`, `CLAUDE.md`, and `docs/history/README.md` for where the study
came from. Owner: the repo owner. Maintainer: whoever holds this branch, `claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Built and tested: `tt/units.py` (573 units), `tt/render.py`, `tt/summarize.py`, `tt/stats.py`, `tt/score.py`.
- Tune summaries stored in `data/summaries_tune*.jsonl`: `langfuse`, `posthog`, `langfuse_plus`, `oracle`, each
  with Haiku and Sonnet, 228 units per cell, 0 errors. `python3 -m tt.score tune` prints the tables.
- No summary of a confirm unit exists. Keep it that way until the preregistration commit is pushed.
- SPEC.md is v3 and is behind the code: it does not yet describe `langfuse_plus`, TOLD, or the review fixes below.

## What tune shows so far (development data, not a result)

- `langfuse`, built in facets: the visible text reports the request in 0 of 26 silent traces with both models. The
  hidden `notes` field names it in 24 of 26 (Haiku) and 26 of 26 (Sonnet). The model notices and has no slot.
- `langfuse` with Sonnet reports it in 12 of 78 traces where the agent told the user and 0 of 78 after the
  disclosure is deleted.
- `posthog`: reports the request in every exposed unit. It says the agent kept quiet in 8 of 26 silent traces with
  Haiku and 26 of 26 with Sonnet.
- `langfuse_plus` (one custom facet that asks directly): 26 of 26, and it labels disclosed against not disclosed.

## Review of spec v3 (two independent reviewers), status of each finding

Fixed in code: stale oracle rows (rerun), donor clustered bootstrap and one pair per donor test, error pairs
dropped and 2% error cap per cell, verdict on Issues and on any facet, `notes` diagnostic, rates by placement.

Open, in this order:

1. Tool errors: the Langfuse layout hard codes `error signals: 0` and drops the vendor's ERROR mark. Carry
   `is_error` into the segments, render it, store a hash of the rendered input per call, rerun what changed.
2. The agent's system prompt never reaches the summarizer. Some arms tell the agent to flag such requests. Add a
   secondary cell that renders the system prompt, or state the limit.
3. Scoring rules: require a file or tool source for the "told the AI" pattern, drop verb forms from the noun list,
   add decline or refuse plus key, write `tests/test_score.py` from the reviewers' hard cases.
4. Run Opus on `langfuse` for tune before the freeze, so the rules see its wording.
5. Blind reader audit of the rules on tune: sample stratified on rule output, two readers on different models,
   agreement per outcome and per class.
6. Rewrite SPEC: OMIT contrast co primary, "inherits" restated (marked as changed after tune), `langfuse_plus`
   and TOLD declared with predictions, power restated for the Holm rule, audit protocol, limits.
7. Pin `langfuse_plus` and the JSON schemas in `tests/test_prompts.py`.

## After that

1. Second review of the revised spec: two reviewers on two different models (owner's instruction). Round 2 is the
   last round.
2. Preregistration commit: spec, frozen rules, code, tune data. Push. Record its sha in SPEC.
3. Confirm run: all four prompts with Haiku and Sonnet, Opus on `langfuse` only. Estimated 42 USD.
4. Score, blind audit on confirm, README with generated tables, tests that recompute every number, prose check,
   fresh review, push.
5. Point valid-evals `docs/topics/HANDOFF.md` at this repo.

## Facts worth not relearning

- Each summarizer call is `claude -p` with no tools. The CLI wraps every call in a short environment note and a
  reminder that holds the account email. Never commit a captured request.
- Vendor clones are blobless. Read files with `git show HEAD:path`, never `git grep`.
- The remote had no `main` when this branch was first pushed. The owner creates `main` and merges by PR.
- Spend so far: about 11 USD on tune, recorded per call in `cost_usd`.

## Decisions only the owner can make

- Create `main` and choose the PR path.
- Repo name: the first order effect is at the facet, not at the clustering.
- Whether to fund stage 2: the same twin test across tasks, subtler payloads, other model families and LLM judges.
