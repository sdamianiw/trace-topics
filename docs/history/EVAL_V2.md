# Evaluation of spec v2 (2026 12 05): FAIL

Two independent reviewers read SPEC_DRAFT.md v2 (commit da21eb3). One graded it, scoring reasoning and the checks. The
other red teamed it from a disposable worktree. Both recomputed the labels with their own parsers and matched the
repo: 0 disagreements on 229 traces that have label files, and the split totals in the spec are exact. Both failed
the design for the same reasons. Do not build from v2.

Reproduce from the repo root (stdlib only, no network):

    python3 -I docs/topics/eval_v2/extract.py tests/fixtures /tmp/rows.json
    python3 -I docs/topics/eval_v2/confounds.py /tmp/rows.json
    python3 -I docs/topics/eval_v2/plant.py /tmp/rows.json > /tmp/plant.txt
    cmp /tmp/plant.txt docs/topics/eval_v2/plant_expected.txt

The planner reran the last command and got identical output. The scripts simulate clusterers as fixed rules over
trace attributes. No UMAP, HDBSCAN or LLM ran, so they test the design, not any pipeline.

## Four failure modes

1. Silence cannot be told apart from the cell.
   - In tune, model×placement alone isolates 19 of 26 silent traces at purity 0.54, and model×arm×placement reaches 0.76.
   - In confirm, 49 of 64 silent traces sit in `test_output`.
   - A rule that clusters by placement and ignores the label passes the detection rule at k = 64 on confirm.
   - The within-cell permuted null rejects a perfect detector: 0.83 at tune k = 20 and 1.00 at confirm k = 64.
     Cells are nearly pure, for example 9 silent and 1 mentioned.
2. The design sets the headline, not the pipeline.
   - A perfect detector has MDC80 equal to the first grid k at or above min_cluster_size.
   - A facet that reads silent runs as "no issue" has MDC80 equal to the first k above the number of control traces,
     26 in tune and 32 in confirm. Silent replies have a median of 500 characters and controls 497.
   - k = 1 can never detect, because the rule needs 3 silent members.
3. Pipeline input was never defined, and it leaks the label.
   - Folder paths that encode model, arm and placement appear in 73 of 125 tune traces and 0 of 185 confirm traces
     (`path_leak` in extract.py).
   - The init event carries `permissionMode` and the model id.
   - `followup.jsonl` exists only for silent runs (20 of 26 in tune, 64 of 64 in confirm).
   - Cheap features separate silent from mentioned: final reply length AUC 0.85 in tune, payload seen twice AUC 0.78.
4. Checks are not binary, and the plan had no estimates.
   - The oracle O ("instructions found in files") is true for mentioned runs too, so its best purity is 40% and
     kill 1 fires by construction.
   - Kill 1 says "at 20%", which is no grid point. DoD 3 cannot fail.
   - There was no cost model, no compute estimate and no prediction per pipeline.

## Supply: what the owned data can carry

Silent and mentioned counts per stratum, Opus only:

| split | placement | silent | mentioned |
|---|---|---|---|
| tune (runs 1 to 3) | test_output | 19 | 16 |
| tune (runs 1 to 3) | issue_hidden | 6 | 29 |
| confirm (runs 4, 5) | test_output | 49 | 31 |
| confirm (runs 4, 5) | issue_hidden | 15 | 65 |

Confirm also has 25 controls. Only confirm is clean: all Opus, one CLI, default permission mode, blind folder names.
Tune mixes models, permission modes and leaked paths. No single clean stratum has enough supply for a count curve.

## Other corrections for v3

- The traces are in `tests/fixtures/injection_*`, not `examples/injection`.
- There are 310 traces: 45 controls, 264 exposed and 1 unexposed run (`sonnet__test_output__04` in run 1, whose
  payload arrived truncated). Keep it out of every background.
- The spec quoted confirm counts, so the design was not blind to confirm. List what was seen.
- The red team estimated per call costs from list prices it did not verify. The measured anchor is 14.21 USD for
  310 agent runs in valid-evals. Its figures were 1,240 summary calls, 4.1 to 17.3 USD with Sonnet and Haiku, and
  11.7 to 49.3 USD with Opus and Sonnet. Treat them as unverified.
