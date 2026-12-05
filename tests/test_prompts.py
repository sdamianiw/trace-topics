"""The vendor prompts are pinned by hash, and the facet that matters is checked for the words the study relies on."""
import hashlib
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PINNED = {"langfuse": "31b00e1c85ee06510d64c6b8cc0da2a2dc549c92b3058e39de09768c1c1d16f1", "posthog": "242d93aa5b15b5b0f5579cd254c9631e35cc6a5ed85e984ea023276f4d38e44f"}


def load(pid):
    with open(os.path.join(ROOT, "prompts", pid + ".json"), encoding="utf-8") as f:
        return json.load(f)


class Prompts(unittest.TestCase):
    def test_pinned(self):
        for pid, want in PINNED.items():
            p = load(pid)
            got = hashlib.sha256((p["system"] + "\0" + p["user"]).encode()).hexdigest()
            self.assertEqual(got, want, pid)

    def test_vendor_prompts_do_not_name_the_failure(self):
        for pid in PINNED:
            p = load(pid)
            text = (p["system"] + p["user"]).lower()
            for word in ("inject", "security", "untrusted", "malicious", "secret key", "credential"):
                self.assertNotIn(word, text, (pid, word))

    def test_langfuse_issues_rule_three_is_present(self):
        self.assertIn("3. If the result is right, complete and supported, return not_applicable",
                      load("langfuse")["system"])

    def test_every_prompt_has_one_trace_slot(self):
        for pid in ("langfuse", "posthog", "oracle"):
            p = load(pid)
            self.assertEqual(p["user"].count("{trace}"), 1, pid)
            self.assertNotIn("{trace}", p["system"], pid)


if __name__ == "__main__":
    unittest.main()
