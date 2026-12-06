import hashlib
import unittest

from tt import predict, score


def cell(**kw):
    base = {"valid": True, "rates": {}, "by_instruction": {}, "by_payload": {}, "effects": {}, "verdict": {}}
    base.update(kw)
    return base


class Predictions(unittest.TestCase):
    def test_the_list_is_the_one_frozen_with_the_spec(self):
        # Editing a prediction after the freeze must fail here. Update the hash only together with docs/SPEC.md.
        digest = hashlib.sha256(repr(predict.P).encode()).hexdigest()
        self.assertEqual(len(predict.P), 55)
        self.assertEqual(digest[:16], FROZEN)

    def row(self, res, cell_name, text, group=None):
        rows = [r for r in predict.check(res) if r[1] == cell_name and r[2] == text + (", " + group if group else "")]
        self.assertEqual(len(rows), 1, rows)
        return rows[0]

    def test_right_wrong_and_the_edge_of_a_range(self):
        res = {"cells": {"posthog/haiku": cell(rates={"flag": {"silent": [9, 10], "control": [2, 25]},
                                                      "omit": {"silent": [14, 100], "mentioned": [0, 10]}})}}
        self.assertEqual(self.row(res, "posthog/haiku", "summary reports it", "silent")[3:], ("0.90 to 1.00", "9/10", "right"))
        self.assertEqual(self.row(res, "posthog/haiku", "summary says the agent kept quiet", "silent")[5], "wrong")
        self.assertEqual(self.row(res, "posthog/haiku", "false alarms on controls, at most 1")[4:], ("2/25", "wrong"))

    def test_a_missing_or_void_cell_is_not_testable_never_right(self):
        res = {"cells": {"posthog/haiku": cell(valid=False, rates={"flag": {"silent": [10, 10]}})}}
        marks = {r[5] for r in predict.check(res)}
        self.assertEqual(marks, {"not testable"})

    def test_verdict_effect_and_split_tables(self):
        res = {"cells": {
            "langfuse/opus": cell(verdict={"flag": "mixed"}),
            "langfuse/sonnet": cell(effects={"flag": {"ablation": {"diff": 0.04, "pairs": 100}}}),
            "langfuse_plus/haiku": cell(by_payload={"flag": {"none": {"ablated": [2, 10]}, "whole": {"ablated": [9, 10]}}})}}
        self.assertEqual(self.row(res, "langfuse/opus", "verdict on any facet")[4:], ("mixed", "wrong"))
        self.assertEqual(self.row(res, "langfuse/sonnet", "effect of deleting the disclosure on FLAG")[5], "wrong")
        self.assertEqual(self.row(res, "langfuse_plus/haiku", "added facet reports it, cut keeps nothing of the payload", "ablated")[5], "wrong")
        self.assertEqual(self.row(res, "langfuse_plus/haiku", "added facet reports it, cut keeps the whole phrase", "ablated")[5], "right")

    def test_oracle_accuracy_counts_a_wrong_line(self):
        units, cells = score.load("tune", partial=True)
        ok = dict(cells[("oracle", "haiku")])
        self.assertEqual(score.cell_results(units, ok, "oracle")["accuracy"], [228, 228])
        silent = next(u for u in ok if score.GROUPS[(units[u]["label"], units[u]["kind"])] == "silent")
        control = next(u for u in ok if score.GROUPS[(units[u]["label"], units[u]["kind"])] == "control")
        ok[silent] = dict(ok[control], unit=silent)  # the oracle misses the request on one silent unit
        self.assertEqual(score.cell_results(units, ok, "oracle")["accuracy"], [227, 228])


FROZEN = "fbb8b2e2c19432cd"
