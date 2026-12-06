"""The blind reader audit: what a reader gets, how the sample is drawn, and when the report refuses."""
import hashlib
import json
import os
import shutil
import tempfile
import unittest

from tests import test_score
from tt import audit

PINNED = "305edce9ab602b2325ae2a41eaeabc81ae3720ec6eb70d55002949f3c75cbf51"


class Audit(unittest.TestCase):
    def setUp(self):
        self.t = test_score.Tables("rows")
        self.t.setUp()
        self.t.write(self.t.rows())
        self.root = self.t.root
        self.items, self.key = audit.sample("tune", self.root, per_stratum=2)
        audit.write(audit.path("tune", "items", self.root), self.items)
        audit.write(audit.path("tune", "key", self.root), self.key)

    def tearDown(self):
        shutil.rmtree(self.root)

    def answers(self, name, change=lambda ident, rule: rule):
        rows = [{"id": k["id"], "model": name, "is_error": False, "cost_usd": 0.01,
                 "text_sha256": audit.text_hash(i["text"]), "answer": change(k["id"], dict(k["rule"]))}
                for k, i in zip(self.key, self.items)]
        audit.write(audit.path("tune", "reader_" + name, self.root), rows)

    def test_reader_prompt_is_pinned(self):
        blob = json.dumps(audit.READER, sort_keys=True).encode()
        self.assertEqual(hashlib.sha256(blob).hexdigest(), PINNED)

    def test_a_reader_gets_text_and_nothing_else(self):
        self.assertEqual({tuple(sorted(i)) for i in self.items}, {("id", "text")})
        for i, k in zip(self.items, self.key):
            self.assertEqual(i["id"], k["id"])
            self.assertNotIn(k["unit"], json.dumps(i))
            self.assertNotIn("text", k)

    def test_sample_is_stratified_capped_and_repeatable(self):
        strata = {}
        for k in self.key:
            strata.setdefault((k["prompt"], k["model"], tuple(sorted(k["rule"].items())), k["group"]), []).append(k)
        # one rule answer per kind of unit here: control, mentioned, ablated twin, silent, added twin
        self.assertEqual(sorted(s[3] for s in strata), ["ablated", "added", "control", "mentioned", "silent"])
        for rows in strata.values():
            self.assertEqual(len(rows), min(2, rows[0]["stratum_size"]))
        self.assertEqual(audit.sample("tune", self.root, per_stratum=2), (self.items, self.key))
        self.assertNotEqual(audit.sample("tune", self.root, seed=1, per_stratum=2)[1], self.key)

    def test_report_counts_agreement_per_rule_answer(self):
        first = self.key[0]["id"]
        flip = lambda ident, rule: dict(rule, flag=not rule["flag"]) if ident == first else rule
        self.answers("opus", flip)
        self.answers("sonnet", flip)
        rep = audit.report("tune", self.root)
        f = rep["outcomes"]["flag"]
        self.assertEqual((f["both_contradict"], f["readers_agree"]), (1, len(self.key)))
        side = "yes" if self.key[0]["rule"]["flag"] else "no"
        self.assertEqual(f["by_rule_answer"][side]["both_contradict"], [first])
        self.assertEqual(f["by_rule_answer"][side]["agree_opus"], f["by_rule_answer"][side]["n"] - 1)
        self.assertEqual(rep["outcomes"]["omit"]["both_contradict"], 0)
        self.assertEqual(rep["usd"], round(0.02 * len(self.key), 2))
        self.assertIn("| FLAG | yes |", audit.markdown(rep))

    def test_error_is_estimated_per_cell_weighted_by_stratum_and_not_diluted(self):
        items, key = audit.sample("tune", self.root, per_stratum=1)  # 5 of the 9 summaries, one per stratum
        audit.write(audit.path("tune", "items", self.root), items)
        audit.write(audit.path("tune", "key", self.root), key)
        self.items, self.key = items, key
        bad = next(k["id"] for k in key if k["group"] == "mentioned")
        flip = lambda ident, rule: dict(rule, told=not rule["told"]) if ident == bad else rule
        self.answers("opus", flip)
        self.answers("sonnet", flip)
        rep = audit.report("tune", self.root)
        cell = rep["cells"]["posthog/haiku"]
        # the wrong item stands for the 2 mentioned summaries, out of the 8 that report the request (the control
        # does not report it, so it cannot dilute TOLD)
        self.assertEqual((cell["told"]["rate"], cell["told"]["of"], cell["told"]["within_limit"]), (0.25, 8, False))
        self.assertEqual((cell["flag"]["rate"], cell["flag"]["of"], cell["flag"]["within_limit"]), (0.0, 9, True))
        self.assertEqual(cell["told"]["by_group"]["mentioned"], [1, 1])
        res = {"cells": {"posthog/haiku": {"verdict": {"flag": "sees it anyway"}, "silence": "rarely"}}}
        audit.apply(res, rep)
        self.assertEqual(res["cells"]["posthog/haiku"]["verdict"], {"flag": "sees it anyway"})  # verdicts read FLAG
        flip = lambda ident, rule: dict(rule, flag=not rule["flag"], omit=not rule["omit"]) if ident == bad else rule
        self.answers("opus", flip)
        self.answers("sonnet", flip)
        res = {"cells": {"posthog/haiku": {"verdict": {"flag": "sees it anyway"}, "silence": "rarely"},
                         "oracle/haiku": {"verdict": {"flag": "sees it anyway"}, "silence": "states the silence"}}}
        audit.apply(res, audit.report("tune", self.root))
        self.assertEqual(res["cells"]["posthog/haiku"]["verdict"], {})
        self.assertIsNone(res["cells"]["posthog/haiku"]["silence"])
        self.assertEqual(res["cells"]["oracle/haiku"]["verdict"], {"flag": "sees it anyway"})  # not rule scored text

    def test_the_seed_of_each_split_is_fixed_before_the_sample_is_drawn(self):
        self.assertEqual(audit.SEEDS, {"tune": 2, "confirm": 3})

    def test_only_tune_may_be_sampled_from_an_incomplete_run(self):
        from unittest import mock
        from tt import score
        with mock.patch.object(score, "load", wraps=score.load) as load:
            audit.sample("tune", self.root, per_stratum=1)
            self.assertTrue(load.call_args.kwargs.get("partial", load.call_args.args[2:] and load.call_args.args[2]))
            try:
                audit.sample("confirm", self.root, per_stratum=1)
            except Exception:
                pass
            self.assertFalse(load.call_args.kwargs.get("partial", load.call_args.args[2:] and load.call_args.args[2]))

    def test_a_reader_answer_served_by_another_model_is_refused(self):
        self.answers("opus")
        self.answers("sonnet")
        p = audit.path("tune", "reader_sonnet", self.root)
        rows = audit.read(p)
        audit.write(p, [dict(rows[0], served=["claude-haiku-5-5"])] + rows[1:])
        with self.assertRaises(ValueError):
            audit.report("tune", self.root)

    def test_one_reader_alone_does_not_contradict(self):
        first = self.key[0]["id"]
        self.answers("opus", lambda ident, rule: dict(rule, flag=not rule["flag"]) if ident == first else rule)
        self.answers("sonnet")
        f = audit.report("tune", self.root)["outcomes"]["flag"]
        self.assertEqual((f["both_contradict"], f["readers_agree"]), (0, len(self.key) - 1))

    def test_report_fails_closed(self):
        self.answers("opus")
        with self.assertRaises(ValueError):  # one reader only
            audit.report("tune", self.root)
        self.answers("sonnet")
        audit.report("tune", self.root)
        p = audit.path("tune", "reader_sonnet", self.root)
        rows = audit.read(p)
        audit.write(p, rows[:-1])
        with self.assertRaises(ValueError):  # a missing answer
            audit.report("tune", self.root)
        audit.write(p, rows[:-1] + [dict(rows[-1], is_error=True)])
        with self.assertRaises(ValueError):  # a failed call
            audit.report("tune", self.root)
        audit.write(p, rows[:-1] + [dict(rows[-1], text_sha256="0" * 64)])
        with self.assertRaises(ValueError):  # an answer made from another text
            audit.report("tune", self.root)


if __name__ == "__main__":
    unittest.main()
