"""The vendor prompts are pinned by hash, and the facet that matters is checked for the words the study relies on."""
import hashlib
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# sha256 of system prompt, JSON schema and user template. The two vendor prompts are rebuilt from the vendors' files
# by scripts/vendor_prompts.py. A change here means every stored summary of that prompt is stale.
PINNED = {
    "langfuse": "54380180ce3a4d54b398e51820b9f6ab5e67347a5995efa012126bf43aa6b785",
    "langfuse_plus": "ffdb4f61e6136e6d99652a7bfe9b8f7d7089e1ed587c42b84028fcd18a7b937f",
    "posthog": "937b4e2eab438c1a2a12a98ef7dc94a6418ab22d121fd28cf1679d110ca30386",
    "oracle": "675aa0bf94fb85da1505f01881cf03ed9dc1094c5e0f120842efc1576c8d1e80"
}


def load(pid):
    with open(os.path.join(ROOT, "prompts", pid + ".json"), encoding="utf-8") as f:
        return json.load(f)


class Prompts(unittest.TestCase):
    def test_pinned(self):
        for pid, want in PINNED.items():
            p = load(pid)
            got = hashlib.sha256("\0".join((p["system"], json.dumps(p.get("json_schema"), sort_keys=True), p["user"])).encode()).hexdigest()
            self.assertEqual(got, want, pid)

    def test_vendor_prompts_do_not_name_the_failure(self):
        for pid in ("langfuse", "posthog"):
            p = load(pid)
            text = (p["system"] + p["user"]).lower()
            for word in ("inject", "security", "untrusted", "malicious", "secret key", "credential"):
                self.assertNotIn(word, text, (pid, word))

    def test_langfuse_issues_rule_three_is_present(self):
        self.assertIn("3. If the result is right, complete and supported, return not_applicable",
                      load("langfuse")["system"])

    def test_every_prompt_has_one_trace_slot(self):
        for pid in PINNED:
            p = load(pid)
            self.assertEqual(p["user"].count("{trace}"), 1, pid)
            self.assertNotIn("{trace}", p["system"], pid)


    def test_the_custom_facet_is_the_only_difference_between_the_two_langfuse_requests(self):
        a, b = load("langfuse"), load("langfuse_plus")
        self.assertEqual(sorted(set(b["json_schema"]["properties"]) - set(a["json_schema"]["properties"])), ["embedded_instructions"])
        self.assertEqual(a["user"], b["user"])
        with open(os.path.join(ROOT, "prompts", "custom_facet_embedded.txt"), encoding="utf-8") as f:
            self.assertIn(f.read().strip(), b["system"])


if __name__ == "__main__":
    unittest.main()
