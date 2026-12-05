"""Lint text a human will read before it is posted: issue comments, PR bodies, README prose.

Deterministic subset of the humanizer patterns (https://github.com/blader/humanizer, v4.0.0): only tells a regex
can find with few false positives. Code spans, fenced blocks and URLs are skipped. Passing this check is necessary,
not sufficient: a reread for staging, triads and filler still applies.

Usage: python3 scripts/prose_check.py FILE [FILE ...]   exit 0 clean, 1 findings, 2 unreadable file.
"""
import re
import sys
from collections import namedtuple

Finding = namedtuple("Finding", "line col rule text")

STOCK = ("additionally", "bolstered", "crucial", "deep dive", "delve", "delves", "delving", "enduring", "garner",
         "garnered", "interplay", "intricate", "intricacies", "meticulous", "meticulously", "pivotal", "showcase",
         "showcasing", "tapestry", "testament", "underscore", "underscores", "underscoring", "vibrant", "seamless",
         "seamlessly", "leverage", "leveraging")
RULES = [
    ("dash", re.compile(r"[—–]| -- ")),
    ("semicolon", re.compile(r";")),
    ("stock_word", re.compile(r"\b(?:%s)\b" % "|".join(re.escape(w) for w in STOCK), re.I)),
    ("chatbot", re.compile(r"\b(?:I hope this helps|let me know|great question|certainly!|of course!|"
                           r"you're absolutely right|feel free to)", re.I)),
    ("staging", re.compile(r"\b(?:let's (?:dive|explore|break this down)|here's the thing|here's what you need|"
                           r"without further ado|the thing is|real talk)\b|\bhonestly\?", re.I)),
    ("not_x_but_y", re.compile(r"\bnot (?:just|only|merely)\b|\bit's not \w+, it's\b", re.I)),
    ("bold_label", re.compile(r"^\s*(?:[-*]|\d+\.)\s+\*\*[^*]+:\*\*")),
    ("curly_quote", re.compile(r"[“”‘’]")),
]
CODE_SPAN = re.compile(r"`[^`]*`")
URL = re.compile(r"https?://\S+")


def _blank(match):
    return " " * len(match.group(0))


def check(text):
    findings, fenced = [], False
    for n, raw in enumerate(text.splitlines(), 1):
        if raw.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        line = URL.sub(_blank, CODE_SPAN.sub(_blank, raw))
        for rule, rx in RULES:
            for m in rx.finditer(line):
                findings.append(Finding(n, m.start() + 1, rule, raw.strip()[:80]))
    return findings


def main(paths):
    if not paths:
        print(__doc__.strip().splitlines()[-1])
        return 2
    status = 0
    for p in paths:
        try:
            text = open(p, encoding="utf-8").read()
        except OSError as e:
            print(f"{p}: unreadable: {e}")
            return 2
        for f in check(text):
            print(f"{p}:{f.line}:{f.col}: {f.rule}: {f.text}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
