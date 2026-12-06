# Second blind reader audit on tune, 2026 12 06

Seed 1, 156 items, readers on Opus 5.5 and Sonnet 5.5. `report.txt` is the report as printed by the code of that day.

Both readers contradicted the rule on 0 of 156 items for FLAG, OMIT and TOLD. The second review then found rule
errors this audit could not see: the 5% limit was taken over all items, 60 of them with no report, where OMIT and
TOLD are "no" by definition, and the sample ignored the kind of unit, so the 77 PostHog summaries of one rule answer
were sampled 12 times and none of the three wrong ones was drawn. The rules were fixed, the sample is now drawn per
kind of unit, and the error is estimated per prompt and model (third audit, seed 2, files in `data/`).
