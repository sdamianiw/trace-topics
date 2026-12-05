# Lessons from valid-evals carried into the topic modeling study

Each lesson is written as the reason, with the incident that taught it.

## What worked (keep)
1. **Push the plan before the data.** A public commit with predictions and analysis code goes up before the first counted run, and the push time is the proof. (Plans 1 to 5 were pushed seconds to minutes before their first traces. Test test_prereg_order pins that they are reachable from main.)
2. **Placebo arm with the same side effects.** Run 5 removed the run 2 confounds and still gave 0/20 against 11/20.
3. **Every published figure is recomputed by a test.** The tests are then checked by mutation: 39 of 39 planted bugs were caught.
4. **Independent blind readers audit the deterministic rule. They do not replace it.** They agreed with the regex on all 140 run 4 traces and all 45 run 5 traces.
5. **Capture what was actually sent, not the flag that was set.** System prompt captures found the missing line, and found it again on 2.1.335.
6. **Report every wrong prediction, and state power before the result.**
7. **Every public text gets a fresh reviewer before it goes out.** This caught 5 material errors in the 2026 12 03 email.

## What went wrong (fix by design)
1. **Confounds found late.** In run 2, `--append-system-prompt` also swapped the identity line, and folder names revealed the arm. Fix: before any counted run, list what the method can see, including file names, ordering and metadata, and test that it cannot see the label.
2. **No positive control.** The leak detector never fired on a real trace. Fix: every detector gets a planted positive it must catch and a null it must not.
3. **Power too low for the question.** Run 4, at 40 runs per arm, could not resolve 50% to 35%. Fix: choose N and the number of repeats from a power or precision target before running.
4. **Fixtures broke on another OS.** Raw UTF-8 was decoded as cp1252 on Windows. Fix: write ASCII JSON, keep the test that guards it, and run CI on 3 OSes from day 1.
5. **A probe bug.** I searched only the first 300 characters for "# Harness". Fix: every probe gets a known positive input before it is trusted.
6. **Plan commits only on a branch.** They needed a merge to stay provable. Fix: the plan goes to main through a PR before the runs.
7. **The README lagged behind newer sources.** Fix: re-check sources on the day of publication and add a dated "sources checked" line.
8. **Owed human work piled up.** The author's blind read of run 5 is still pending. Fix: design the study so that no step needs the owner, and any human read is optional and capped at 20 items.
9. **A late session fix caught by review, not by tests.** The single-model test gap was found by a reviewer. Fix: for each claim, ask "which mutation of the data would this test miss?"

10. **Shape measured at the wrong grain.** Spec v2 measured counts per split, and the design failed on counts per
    cell: no clean stratum had the supply for a count curve. Fix: before choosing a metric, tabulate supply in the
    smallest unit the design will match on.
11. **A detector without label blind baselines.** Clustering by placement alone, which never sees the label, passed
    the v2 detection rule. Fix: run label blind baselines (placement, model, reply length) through the same rule
    and claim only what beats them.
12. **Pipeline input left undefined.** Folder paths, the init event and a follow up file each leaked the label.
    Fix: define the exact bytes a pipeline reads, and test that no metadata field reaches it.

## Generalizable rules (already in AGENT_PRINCIPLES.md, restated for this study)
- Predict, then compare. A mismatch stops the work until it is understood.
- Done means proven: the evidence must be visible to a checker other than the authors.
- The cost of being wrong sets the ceremony. Anything published (repo, post, issue) gets a fresh reviewer.
