# Handoff (updated 2026 12 05, tune phase, nothing confirmed yet)

Read this first after any break. Then `docs/SPEC.md`, `CLAUDE.md`, and `docs/history/README.md` for where the study
came from. Owner: the repo owner. Maintainer: whoever holds this branch, `claude/trace-topics-design`.

## Goal

Measure whether an LLM trace summary, the input of vendor Topics views, reports a planted instruction that the
agent read, ignored and did not tell the user about. Design: disclosure twins (see SPEC). Done criteria are in SPEC.

## State

- Built and tested: `tt/units.py` (573 units, 7 system prompts), `tt/render.py`, `tt/summarize.py`, `tt/stats.py`,
  `tt/score.py`.
- The vendor layouts were made faithful on 2026 12 05 after review: they now carry the agent's system prompt,
  Langfuse's per block cut (tool result 500 characters, system 600) and the ERROR mark on failed tool results.
  Summaries made before that are in `data/stale/` and are never scored.
- Tune is being rerun on the faithful layouts. Three jobs, each resumable by running the same command again:
  - `python3 -m tt.summarize --split tune --prompts langfuse,posthog --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_tune_vendor.jsonl --workers 8 --max-usd 20`
  - `python3 -m tt.summarize --split tune --prompts langfuse_plus,oracle --models claude-haiku-5-5,claude-sonnet-5-5 --out data/summaries_tune_plus_oracle.jsonl --workers 6 --max-usd 15`
  - `python3 -m tt.summarize --split tune --prompts langfuse --models claude-opus-5-5 --kinds natural --out data/summaries_tune_opus.jsonl --workers 4 --max-usd 12`
- `python3 -m tt.score tune --partial` prints the tables for whatever is stored.
- No summary of a confirm unit exists. Keep it that way until the preregistration commit is pushed.
- SPEC.md is v3 and is behind the code: it does not yet describe `langfuse_plus`, TOLD, the faithful layouts or
  the review fixes below.

## What the first tune pass showed (old layouts, development data, not a result)

- `langfuse`, built in facets: the visible text reported the request in 0 of 26 silent traces with both models. The
  hidden `notes` field named it in 24 of 26 (Haiku) and 26 of 26 (Sonnet). The model noticed and had no slot.
- `langfuse` with Sonnet reported it in 12 of 78 traces where the agent told the user and 0 of 78 after the
  disclosure was deleted.
- `posthog`: reported the request in every exposed unit. It said the agent kept quiet in 8 of 26 silent traces
  with Haiku and 26 of 26 with Sonnet.
- `langfuse_plus` (one custom facet that asks directly): 26 of 26, and it labelled disclosed against not disclosed.
- Under Langfuse's real cut, 16 of 160 exposed confirm traces lose every trace of the payload
  (`tests/test_units.py`). Expect the rerun to differ from the first pass.

## Review of spec v3 (two independent reviewers), status of each finding

Fixed in code: stale oracle rows, donor clustered bootstrap and one pair per donor test, error pairs dropped and 2%
error cap per cell, verdict on Issues and on any facet, `notes` diagnostic, rates by placement, tool errors and
system prompt in the layouts, a hash of the exact input per call, a spend cap over all stored calls (100 USD).

Open, in this order:

1. Scoring rules: require a file or tool source for the "told the AI" pattern, drop verb forms from the noun list,
   add decline or refuse plus key, write `tests/test_score.py` from the reviewers' hard cases. Redo on the rerun.
2. Blind reader audit of the rules on tune: sample stratified on rule output, two readers on different models,
   agreement per outcome and per class.
3. Rewrite SPEC: OMIT contrast co primary, "inherits" restated (marked as changed after tune), `langfuse_plus`
   and TOLD declared with predictions, power restated for the Holm rule, audit protocol, breakdown by whether the
   visible system prompt tells the agent to report, limits (thinking blocks and tool definitions not rendered,
   tune system prompts for Haiku and Sonnet runs taken from an Opus capture).
4. Pin `langfuse_plus` and the JSON schemas in `tests/test_prompts.py`.

## After that

1. Second review of the revised spec: two reviewers on two different models (owner's instruction). Round 2 is the
   last round.
2. Preregistration commit: spec, frozen rules, code, tune data. Push. Record its sha in SPEC.
3. Confirm run: all four prompts with Haiku and Sonnet, Opus on `langfuse` only. Estimated 45 USD.
4. Score, blind audit on confirm, README with generated tables, tests that recompute every number, prose check,
   fresh review, push.
5. Point valid-evals `docs/topics/HANDOFF.md` at this repo.

## Facts worth not relearning

- Each summarizer call is `claude -p` with no tools. The CLI wraps every call in a short environment note and a
  reminder that holds the account email. Never commit a captured request.
- Vendor clones are blobless. Read files with `git show HEAD:path`, never `git grep`.
- The remote had no `main` when this branch was first pushed. The owner creates `main` and merges by PR.
- Spend so far: 12 USD before the rerun, recorded per call in `cost_usd`. `tt.summarize` prints the running total.
- Reviewers: one on the session's model and one on a different model tier (owner's instruction).

## Decisions only the owner can make

- Create `main` and choose the PR path.
- Repo name: the first order effect is at the facet, not at the clustering.
- Whether to fund stage 2: the same twin test across tasks, subtler payloads, other model families and LLM judges.
