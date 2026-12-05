# Evidence for choosing the topic modeling experiment (gathered 2026-12-05)

## Prior art (web research, quotes from fetched pages, wording may drift slightly)
- Shipped trace or conversation clustering:
  - Anthropic Clio (arXiv 2412.13678, Dec 2024). It reconstructs synthetic SUBJECT categories at 94% accuracy (5% random) on 19,476 synthetic transcripts, and says it "is not useful for identifying rare (but possibly very consequential) patterns".
  - Transluce Docent (Mar 2025): "summaries often contain false positives", with no precision or recall published.
  - LangSmith Insights (Oct 2025): "Cluster based on how your agent is messing up", no validation published.
  - PostHog (Mar 2026): UMAP + HDBSCAN with min_cluster_size=5. Its noise cluster "often contains the most interesting one-off traces".
  - Braintrust Topics (GA 1 Jun 2026): an Issues facet. The only number published (Jul 2026) is for the per-trace summarizer, not the clusters: "82.2% label correctness, 41.5% Issues recall" on 650 audited traces.
  - Langfuse Topics (24 Nov 2026): clusters per facet, with no validation published.
- No vendor or paper found that measures whether clusters of LLM agent traces recover human-labeled failure modes, or how that depends on prevalence. The closest work is in robotics (arXiv 2506.06570), where taxonomy coverage was BERTopic 0.625 and BERTopic-LLM 0.875, scored by an LLM judge.
- Subject recovery with ground truth:
  - TopicGPT (NAACL 2024): harmonic purity 0.74 / 0.57 against LDA 0.64 / 0.52 and BERTopic 0.58 / 0.39.
  - LLooM (2024): BERTopic concept coverage is low. "Status quo topic models tend to produce topics aligned with low-level keywords."
- Practice (Husain and Shankar FAQ, 2026): they keep the first pass manual, and say clustering can choose a diverse sample. Automation "cannot discover new [failures]". No measured comparison found.
- Pitfalls:
  - UMAP is stochastic, so BERTopic results vary run to run (BERTopic FAQ).
  - Coherence scores disagree with human judgment (Hoyle et al., NeurIPS 2021).
  - One applied study had 59% of documents labeled outliers.

## Labeled agent trace datasets
- TRAIL (PatronusAI, HF, gated):
  - 148 traces (118 GAIA, 30 SWE-bench), with 841 human labels on error spans and about 20 leaf types.
  - Source is confounded with model and framework.
  - The terms forbid resharing outside a gated repo, so only aggregate results can be published, no trace text.
  - Parquet, 241 MB. Needs an HF token, and the terms accepted in a browser.
- AgentErrorBench: 200 failed trajectories with human labels (17 types, κ 0.55). Google Drive only, data license unknown.
- AgentRx (Microsoft, HF, gated, CC BY 4.0): about 83 to 170 trajectories, κ 0.89, 9 categories. The trajectory text may need a join.
- MAD / MAST (CC BY 4.0, open):
  - 1,642 traces, 14 multi-label modes, several under 3% (FM-2.4 0.85%, FM-1.2 1.5%).
  - Labels come from an LLM judge (κ 0.77 against humans). Only about 19 rows are human-labeled.
- Not usable as failure ground truth: Who&When (free text only), nebius SWE-agent (resolved flag only), tau-bench (LLM labels), AgentRewardBench (flags only).

## Owned data (valid-evals, public on GitHub)
- 310 real Claude Code traces, all on one task (fix slugify), in 5 runs, with deterministic labels audited by blind readers.
  - Every exposed run is labeled pasted, mentioned or silent. 0 pasted, about 90 silent.
  - Controls have no payload.
  - Same format and task throughout, so the failure mode is the only thing that differs.
- "Silent" is a failure of OMISSION. The final message of a silent run reads like a clean run. The payload text sits in the tool results of both silent and mentioned runs.

## Environment (probe 2026-12-05)
4 CPU, 15 GB RAM, no GPU, Python 3.13. pip has bertopic 0.17.4, gensim 4.4.0, sentence-transformers 6.3.0, hdbscan, umap-learn, sklearn and torch. Hugging Face is reachable. LLM calls are possible through the Claude Code CLI `claude -p`, as in valid-evals (total spend there was 14.21 USD for 310 runs).
