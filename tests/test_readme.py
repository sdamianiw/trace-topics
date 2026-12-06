"""Every number in the README's generated block is rebuilt from data/ and compared. No README, no block or a block
that differs from the data fails."""
import os
import shutil
import tempfile
import unittest

from tt import report, score

README = os.path.join(score.ROOT, "README.md")


class Readme(unittest.TestCase):
    def test_the_generated_block_is_what_the_data_gives(self):
        for path, split in ((README, "confirm"), (os.path.join(score.ROOT, "docs", "TUNE.md"), "tune")):
            with open(path, encoding="utf-8") as f:
                args, block = report.stored(f.read())
            a = args.split()
            self.assertEqual(a[0], split, path)
            self.assertEqual(block, report.build(a[0], partial="--partial" in a), path)

    def test_write_replaces_the_block_and_nothing_else(self):
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "README.md")
            with open(p, "w", encoding="utf-8") as f:
                f.write("before\n" + report.BEGIN % "tune --partial" + "\nold 1/2\n" + report.END + "\nafter\n")
            report.write(p, "confirm", "new 3/4\n")
            with open(p, encoding="utf-8") as f:
                text = f.read()
            self.assertEqual(text, "before\n" + report.BEGIN % "confirm" + "\nnew 3/4\n" + report.END + "\nafter\n")
            self.assertEqual(report.stored(text), ("confirm", "new 3/4\n"))
            with open(p, "w", encoding="utf-8") as f:
                f.write("a README without the block\n")
            with self.assertRaises(ValueError):
                report.write(p, "confirm", "x\n")
        finally:
            shutil.rmtree(d)

    def test_spend_adds_every_stored_call(self):
        d = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(d, "data", "stale"))
            for name, cost in (("summaries_tune_a.jsonl", 1.0), ("summaries_confirm_a.jsonl", 2.0),
                               ("audit_tune_reader_opus.jsonl", 0.5), ("stale/summaries_tune_old.jsonl", 4.0),
                               ("units.jsonl", None)):
                with open(os.path.join(d, "data", name), "w", encoding="ascii") as f:
                    f.write('{"cost_usd": %s}\n' % cost if cost else '{"id": 1}\n')
                    f.write('{"cost_usd": %s}\n' % cost if cost else '{"id": 2}\n')
            for name in ("audit_confirm_reader_opus.jsonl",):
                with open(os.path.join(d, "data", name), "w", encoding="ascii") as f:
                    f.write('{"cost_usd": 0.25}\n')
            self.assertEqual(report.spend(d, "confirm"), {"blind readers": 1.25, "stale summaries, never scored": 8.0,
                                                          "summaries, confirm": 4.0, "summaries, tune": 2.0})
            # a block about tune must not change while the confirm run is being stored
            self.assertEqual(report.spend(d, "tune"), {"blind readers": 1.0, "stale summaries, never scored": 8.0,
                                                       "summaries, tune": 2.0})
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
