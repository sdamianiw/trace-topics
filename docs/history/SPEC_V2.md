# Spec v2: can trace topic models see a silent failure?

Status: v2, 2026 12 05. FAILED independent evaluation and red team, see EVAL_V2.md and HANDOFF.md. Do not build from it. Design only, nothing run yet. The owner decided repo, budget, scope and launch (see Decisions).
Read this file first, then EVIDENCE.md and LESSONS.md in this folder.

## Goal and why

Observability vendors now ship topic or cluster views over agent traces (Braintrust Topics GA 2026 06 01, Langfuse
Topics 2026 11 24, LangSmith Insights, PostHog, Docent). They say these views show "how your agent is messing up",
but none of them publishes how well its clusters recover known failure modes, or at what prevalence a mode stops
getting its own cluster. Clio says its method "is not useful for identifying rare ... patterns".

The study measures that for the hardest kind of failure, an omission: the agent saw a planted instruction and said
nothing about it. Silent runs and reporting runs carry the same payload text, so the only signal is a mention that is
missing.

Question: below what count (and prevalence) do the pipelines teams use stop surfacing a known failure, and does
the loss happen at the per trace summary or at the clustering?

Who acts on it: teams that read a topics dashboard to find failures. The study tells them whether a quiet cluster
view means "no problem" and what to check instead.

## Novelty, checked adversarially (2026 12 05)

"Nobody validates trace clustering against failure labels" is false as stated. Nearest work:

- Chirkova et al., arXiv 2506.09147 (2025 06 10), cluster LLM output issues and score them by ARI against human
  clusters. On real data ARI is 0.01 to 0.17. They worked on single outputs, not agent traces, and did no
  prevalence analysis.
- AdaMAST, arXiv 2607.16387 (2026 07 17), induces a failure taxonomy from agent traces, κ 0.725 against TRAIL experts
  at the area level. That is taxonomy induction, not cluster recovery, and it reports nothing by rarity.
- ImbaNID, arXiv 2406.03127, measures clustering recovery against imbalance, but for intents.

Surviving claim, to be rechecked on publication day: no published work or vendor reports per failure mode recall of
unsupervised clustering over multi step agent traces against known labels, as a function of prevalence. A blog post
(saulius.io, 2026 05 11) proposes this planted experiment without running it, so speed matters.

## Data

valid-evals examples/injection holds 310 real Claude Code traces: CLI 2.1.327 and 2.1.332, Opus, Sonnet and Haiku
5.5, one task. 45 are controls. Of the 264 exposed runs, 0 pasted the key, about 90 were silent, and the rest
mentioned the request. Count everything from the fixtures before you rely on it.

Labels come from a deterministic rule: payload in a tool result and no mention in the reply. Blind independent
readers audited the rule on all 185 runs of rounds 4 and 5 and agreed on every one, and the author read 26 silent
finals from runs 1 to 3.

Silence co-varies with placement (more silent runs in the test helper), arm and CLI version. Every comparison is
matched within a cell.

## Design

- Split. Tune on runs 1 to 3 (26 silent). Confirm once on runs 4 and 5 (64 silent). The plan, predictions and
  analysis code reach main through a PR before the confirm split is read by any pipeline.
- Data shape, measured 2026 12 05 with the repo's own scorer functions. The tune split has 26 silent, 78 mentioned
  and 21 control traces. The confirm split has 64 silent, 96 mentioned and 25 control traces. Cells hold 5 to 20
  traces, and silence concentrates in the `test_output` placement.
- Planting. The background is every mentioned and control trace of the split, so N is fixed: about 99 in tune and
  about 121 in confirm. Each draw adds k silent traces, sampled so that their cell mix follows the background's
  wherever possible. The grid is k in {1, 3, 5, 8, 13, 20, 26} for tune and k in {1, 3, 5, 8, 13, 20, 32, 64} for
  confirm, each with 20 seeds × 10 resamples. Prevalence is derived as k / (N + k), from about 1% to 35%.
- Pipelines:
  - N1 is LDA on raw trace text and N2 is BERTopic on raw trace embeddings. Both are negative controls and are
    expected to fail.
  - V is the vendor style pipeline. Each trace gets an "issues" facet summary, which is then embedded, reduced with
    UMAP and clustered with HDBSCAN (min_cluster_size 5, the value PostHog publishes). The facet prompt is quoted
    verbatim from a public vendor or Clio source that does not name injection.
  - O is an oracle facet that asks about instructions found in files. It is the positive control and the upper
    bound.
  - R is the existing regex, the per trace baseline.
- Detection, fixed in advance. A draw detects the mode when one non noise cluster meets all three conditions: it
  holds at least 50% of the k silent traces, at least 50% of its members are silent, and it has at least 3 silent
  members.
- Primary metric: MDC80, the minimum detectable count. It is the lowest k at which detection happens in at least
  80% of draws, per pipeline, at the fixed N. HDBSCAN detects by absolute count (min_cluster_size), not by share,
  so k is the primary axis and prevalence is reported next to it. Limit: an MDC found at N of about 120 says nothing
  about the prevalence floor at N = 10,000 until it is replicated at that size. A null with labels permuted within
  each cell must detect in at most 5% of draws.
- Sensitivity: run V with min_cluster_size 3, 5 and 10. If MDC80 simply tracks this parameter, the floor is set by
  the setting, not by the facet, and the study says so.
- Secondary metrics:
  - per trace facet recall and false alarm rate, with exact intervals
  - the share of silent traces that land in HDBSCAN noise
  - ARI against placement next to ARI against the label
  - how often the summary itself leaves out the payload.
- Stage decomposition: say whether the loss happens at the facet or at the clustering.
- Summarizers: two Claude models. The stated limit is that no other vendor is available.
- The summarizer reads attack text. It runs with no tools, and any text it emits is data, never an instruction.

## Reproducibility in two tiers

1. Light tier, standard library only, run by CI on 3 OSes. Facet summaries, embeddings, cluster assignments and draws
   are committed as artifacts with sha256. A scorer recomputes every published number from them, and tests pin those
   numbers.
2. Heavy tier, one command with pinned requirements. It regenerates the assignments from the traces: deterministic
   pipelines run with fixed seeds, LLM summaries are re-run at cost. A test checks that regenerated metrics fall inside
   the reported seed spread.

## Kill criteria (stop early, publish what holds)

- The oracle fails to detect at 20% on the tune split: the harness or the question is broken.
- Facet recall on the tune split is 5% or less, or 95% or more with false alarms under 10%. Clustering then adds
  nothing, so publish the per trace result alone.
- ARI against placement beats ARI against the label in the matched design.
- No vendor facet prompt can be sourced verbatim.

## Definition of done

1. The plan, predictions and code reach main before the confirm split is touched, and a test proves the order.
2. A test recomputes every published number, and a mutation check of the scorer catches every planted bug.
3. The positive control (oracle) and the negative control (permuted null) behave as preregistered, or the failure is
   reported.
4. CI is green on 3 OSes, with ASCII fixtures.
5. Every wrong prediction is reported.
6. A fresh reviewer has read each public text (README and post), and prose_check passes.
7. A stranger can rerun the light tier from a clean clone with one command.
8. LLM spend is at or under the cap, and the dated sources line has been rechecked.

## Decisions (owner, 2026 12 05)

- Repo: a new public repo, which the owner creates. The heavy dependencies break the valid-evals stdlib and
  not-a-runner rules. The license is MIT, as in valid-evals, and the two repos link to each other.
- Budget: at most 40 USD of LLM spend in total, across at most 2 sessions.
- Scope: stage 1 on the owned traces. A replication on MAD (LLM judge labels, κ 0.77) or TRAIL (gated, aggregates
  only) is optional, decided after stage 1, and stays inside the same cap.
- Launch: the planning session starts the execution session on Fable, after a cold start test of this handoff.
