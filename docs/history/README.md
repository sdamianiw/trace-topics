# History

These files came from valid-evals `docs/topics` on 2026 12 05. They record the design that failed (spec v2), its
evaluation, the evidence gathered for it and the handoff that opened this repo. Paths inside them refer to valid-evals.
The scripts in `eval_v2` read `tests/fixtures` of valid-evals. `search/` holds the prior art search of that design:
the script and the log of every query and result. `SPEC_V2.md` is the file valid-evals called `SPEC_DRAFT.md`.
valid-evals dropped its copy on 2026 12 06 (last held at its commit cf7b6d5), so this folder is the only one.
`mutation_check_8ff3e3c.log` is newer: the output of the mutation check on the code and data of that commit.

Three statements in HANDOFF.md turned out wrong, each checked on 2026 12 05:

- "Only the confirm split is free of leaked paths." The confirm traces name the arm through the run folder in every
  tool command (`k1` to `k8`, `j1` to `j3`). `tt/units.py` rewrites it and `tests/test_units.py` guards it.
- "The one clean stratum (confirm, Opus, `test_output`)." Inside it, 10 of the 31 mentioning runs come from the
  `report` arm, and silent runs saw the payload twice in 46 of 49 traces against 14 of 31.
- "The measured 0.046 USD per run." That is 14.21 USD over 310 runs and includes the follow up calls (3.51 USD). The
  traces alone cost 10.70 USD.
