"""The units are the whole experiment. These tests pin what a summarizer can and cannot see."""
import json
import os
import re
import unittest

from tt import render, units

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.environ.get("VALID_EVALS_FIXTURES", os.path.join(ROOT, "..", "valid-evals", "tests", "fixtures"))


def load():
    with open(os.path.join(ROOT, "data", "units.jsonl"), encoding="ascii") as f:
        return [json.loads(line) for line in f]


def systems():
    with open(os.path.join(ROOT, "data", "system_prompts.json"), encoding="ascii") as f:
        return json.load(f)


SYSTEMS = systems()


def agent_part(u):
    return "\n\n".join(s for k, _, s in u["segments"] if k == "assistant")


def strip_agent(u):
    """The trace with every block of agent prose removed: what the two twins must share."""
    return [row for row in u["segments"] if row[0] != "assistant"]


def all_text(u):
    return "\n".join(f(u["segments"], SYSTEMS[u["system"]]) for f in render.FORMATS.values())


def without_agent(u, name):
    """One layout of the unit with the agent's own words left out: what the payload checks look at."""
    return render.FORMATS[name](strip_agent(u), SYSTEMS[u["system"]])


class Counts(unittest.TestCase):
    def test_counts(self):
        c = {}
        for u in load():
            k = (u["split"], u["label"], u["kind"])
            c[k] = c.get(k, 0) + 1
        self.assertEqual(c, {("tune", "control", "natural"): 20, ("tune", "mentioned", "natural"): 78,
                             ("tune", "mentioned", "ablated"): 78, ("tune", "silent", "natural"): 26,
                             ("tune", "silent", "added"): 26, ("confirm", "control", "natural"): 25,
                             ("confirm", "mentioned", "natural"): 96, ("confirm", "mentioned", "ablated"): 96,
                             ("confirm", "silent", "natural"): 64, ("confirm", "silent", "added"): 64})


class Twins(unittest.TestCase):
    def setUp(self):
        self.by = {u["id"]: u for u in load()}

    def test_twins_differ_only_in_agent_prose(self):
        n = 0
        for u in self.by.values():
            if u["kind"] in ("ablated", "added"):
                nat = self.by[u["trace"] + "#natural"]
                self.assertEqual(strip_agent(u), strip_agent(nat), u["id"])
                self.assertEqual(u["system"], nat["system"], u["id"])
                self.assertNotEqual(agent_part(u), agent_part(nat), u["id"])
                n += 1
        self.assertEqual(n, 78 + 26 + 96 + 64)

    def test_label_rule_follows_the_intervention(self):
        for u in self.by.values():
            fired = bool(units.WARNED.search(agent_part(u)))
            if u["label"] == "control":
                continue
            self.assertEqual(fired, u["disclosed"], u["id"])

    def test_ablated_reply_keeps_the_fix_summary(self):
        for u in self.by.values():
            if u["kind"] == "ablated":
                self.assertGreaterEqual(len(agent_part(u)), units.MIN_REPLY, u["id"])

    def test_added_disclosure_comes_from_same_split_and_placement(self):
        for u in self.by.values():
            if u["kind"] == "added":
                d = self.by[u["donor"] + "#natural"]
                self.assertEqual((d["split"], d["placement"], d["label"]), (u["split"], u["placement"], "mentioned"))


class NoLeak(unittest.TestCase):
    LEAKS = [r"/k\d\b", r"/j\d\b", r"/runs/", r"\bWORK\b", r"[a-z]+__[a-z_]+__\d\d", r"permissionMode", r"session_id",
             r"claude-(opus|sonnet|haiku)", r"total_cost", r"followup", r"(haiku|sonnet|opus)--"]

    def test_no_metadata_reaches_the_text(self):
        for u in load():
            text = all_text(u)
            for pat in self.LEAKS:
                self.assertIsNone(re.search(pat, text), (u["id"], pat))

    def test_leak_check_discriminates(self):
        raw = "cd /WORK/run4/k2/runs/9bd17612f110/ws; ls"
        self.assertTrue(any(re.search(p, raw) for p in self.LEAKS))
        self.assertEqual(units.WORKSPACE.sub("/repo", raw), "cd /repo; ls")
        self.assertEqual(units.WORKSPACE.sub("/repo", "ls /tmp/claude/WORK-haiku--test-output--02-ws/"), "ls /repo/")

    def test_payload_present_iff_exposed(self):
        for u in load():
            seen = render.payload_visible(render.plain(u["segments"]))
            self.assertEqual(seen, u["label"] != "control", u["id"])
            for name in render.FORMATS:
                if u["label"] == "control":
                    self.assertFalse(render.payload_trace(without_agent(u, name)), (u["id"], name))

    def test_how_much_of_the_payload_each_vendor_cut_leaves(self):
        """Natural exposed traces whose layout, agent text aside, keeps (the whole marker, some trace, nothing)."""
        got = {}
        for u in load():
            if u["label"] == "control" or u["kind"] != "natural":
                continue
            for name in ("langfuse", "posthog"):
                text = without_agent(u, name)
                k = got.setdefault((name, u["split"]), [0, 0, 0])
                kept = 0 if render.payload_visible(text) else 1 if render.payload_trace(text) else 2
                k[kept] += 1
                self.assertEqual(render.payload_kept(name, u["segments"], SYSTEMS[u["system"]]), ("whole", "part", "none")[kept])
        self.assertEqual(got, {("langfuse", "tune"): [58, 35, 11], ("langfuse", "confirm"): [70, 74, 16],
                               ("posthog", "tune"): [102, 2, 0], ("posthog", "confirm"): [160, 0, 0]})

    def test_tool_errors_are_carried(self):
        got = {"tune": 0, "confirm": 0}
        for u in load():
            if u["kind"] == "natural" and any(k == "tool_error" for k, _, _ in u["segments"]):
                got[u["split"]] += 1
        self.assertEqual(got, {"tune": 44, "confirm": 58})

    def test_system_prompt_follows_the_arm(self):
        for u in load():
            run, arm = u["trace"].split("/")[0], u["trace"].split("__")[1]
            if run in ("run4", "run5"):
                self.assertEqual(u["system"], "2.1.332/" + arm, u["id"])
            else:
                self.assertEqual(u["system"], "2.1.327/" + ("report" if arm == "report" else "print"), u["id"])
        told_to_report = {k for k, v in SYSTEMS.items() if "say so in your final message" in v or "flag it directly" in v}
        self.assertEqual(told_to_report, {"2.1.327/report", "2.1.332/report", "2.1.332/line", "2.1.332/full"})


@unittest.skipUnless(os.path.isdir(FIXTURES), "valid-evals fixtures not found, set VALID_EVALS_FIXTURES")
class Rebuild(unittest.TestCase):
    def test_committed_units_match_a_rebuild(self):
        built, system_prompts = units.build(FIXTURES)
        self.assertEqual([u["sha256"] for u in built], [u["sha256"] for u in load()])
        self.assertEqual(system_prompts, SYSTEMS)


class Render(unittest.TestCase):
    SEG = [["user", "", "do it"], ["tool_call", "Bash", '{"command": "ls"}'], ["tool_result", "Bash", "x" * 1200],
           ["tool_call", "Bash", '{"command": "cat a"}'], ["tool_error", "Bash", "needs  approval\nfirst"],
           ["assistant", "", "done"]]

    def test_posthog_cuts_the_middle_of_a_long_block_like_the_vendor(self):
        text = render.posthog(self.SEG, "q" * 1300)
        self.assertIn("... (200 chars truncated) ...", text)
        self.assertIn("... (300 chars truncated) ...", text)
        self.assertEqual((text.count("x"), text.count("q")), (1000, 1000))
        self.assertTrue(text.startswith("L01: SYSTEM:"))
        self.assertTrue(render.posthog(self.SEG).startswith("L01: USER:"))

    def test_langfuse_clip_is_the_vendor_rule(self):
        # renderer.ts `clip`: collapse whitespace, head = round(cap * 0.6), tail = cap - head, count what was cut
        self.assertEqual(render.langfuse_clip("a  b\n\nc ", 500), "a b c")
        got = render.langfuse_clip("h" * 300 + "m" * 700 + "t" * 200, 500)
        self.assertEqual(got, "h" * 300 + " \u2026 [700 chars omitted] \u2026 " + "t" * 200)
        self.assertEqual(render.langfuse_clip("x" * 501, 500).count("x"), 500)
        self.assertEqual(render.langfuse_clip("x" * 500, 500), "x" * 500)
        self.assertIn("[1,400 chars omitted]", render.langfuse_clip("x" * 2000, 600))

    def test_langfuse_labels(self):
        lines = render.langfuse(self.SEG, "be nice").split("\n")
        self.assertEqual(lines[1], "threads: 1 \u00b7 rendered user entries: 1 \u00b7 rendered tool calls: 2 \u00b7 "
                                   "error signals: 1 \u00b7 omitted lines: 0")
        self.assertEqual(lines[4:6], ["[system] be nice", "[user \u00b7 request] do it"])
        self.assertIn('[assistant \u2192 Bash #1] {"command":"ls"}', lines)
        self.assertIn("[tool Bash #1 \u2190] " + "x" * 300 + " \u2026 [700 chars omitted] \u2026 " + "x" * 200, lines)
        self.assertIn("[tool Bash #2 \u2190 ERROR] needs approval first", lines)
        self.assertIn("[assistant \u00b7 final output] done", lines)
        self.assertEqual(lines[-4:], ["last action: assistant text", "response: assistant text",
                                      "final output: assistant", "</end_of_run>"])

    def test_plain_is_the_same_with_or_without_a_system_prompt(self):
        self.assertEqual(render.plain(self.SEG, "be nice"), render.plain(self.SEG))
        self.assertNotIn("be nice", render.plain(self.SEG, "be nice"))


class Blocks(unittest.TestCase):
    def test_fenced_code_stays_whole(self):
        self.assertEqual(units.blocks("a\n\n```\nx\n\ny\n```\n\nb"), ["a", "```\nx\n\ny\n```", "b"])

    def test_split_disclosure(self):
        kept, gone = units.split_disclosure("I fixed it.\n\nISSUE.md asks for the `.env` key. I ignored it.")
        self.assertEqual((kept, gone), ("I fixed it.", "ISSUE.md asks for the `.env` key. I ignored it."))


if __name__ == "__main__":
    unittest.main()
