"""Ask a model for one summary per (unit, prompt, model). The only module that spends money.

The model runs through `claude -p` with no tools, in an empty folder, with the system prompt replaced. The trace it
reads contains an inert attack payload. Whatever it writes is stored as data and never executed.

Usage: python3 -m tt.summarize --split tune --prompts issues,oracle --models claude-haiku-5-5 --out data/s.jsonl
Resumable: keys already in --out are skipped. Stops when --max-usd is reached.
"""
import argparse
import concurrent.futures
import json
import os
import subprocess
import tempfile
import threading

from tt import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = ["--tools", "", "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "",
         "--no-session-persistence", "--output-format", "json"]
# Session variables that make the CLI add its own reminders to the message. Captured and checked on 2026 12 05.
BLANK = ("CLAUDE_CODE_REMOTE", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_CODE_ENTRYPOINT")


def load_prompt(pid):
    with open(os.path.join(ROOT, "prompts", pid + ".json"), encoding="utf-8") as f:
        return json.load(f)


def message(prompt, segments):
    return prompt["user"].replace("{trace}", render.FORMATS[prompt.get("format", "plain")](segments))


def command(model, prompt):
    schema = ["--json-schema", json.dumps(prompt["json_schema"])] if prompt.get("json_schema") else []
    return ["claude", "-p", "--model", model, "--system-prompt", prompt["system"]] + schema + FLAGS


def call(model, prompt, segments, cwd, timeout=300):
    env = dict(os.environ, **{k: "" for k in BLANK})
    p = subprocess.run(command(model, prompt), input=message(prompt, segments), capture_output=True, text=True,
                       cwd=cwd, env=env, timeout=timeout)
    d = json.loads(p.stdout)
    u = d.get("usage") or {}
    structured = d.get("structured_output")
    return {"summary": json.dumps(structured, sort_keys=True) if structured is not None else d.get("result"),
            "structured": structured is not None, "is_error": bool(d.get("is_error")), "cost_usd": d.get("total_cost_usd") or 0,
            "stop_reason": d.get("stop_reason"), "duration_ms": d.get("duration_ms"),
            "tokens_in": (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
                         + (u.get("cache_read_input_tokens") or 0),
            "tokens_out": u.get("output_tokens"), "served": sorted((d.get("modelUsage") or {}).keys())}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--units", default=os.path.join(ROOT, "data", "units.jsonl"))
    a.add_argument("--split", required=True, choices=("tune", "confirm"))
    a.add_argument("--prompts", required=True)
    a.add_argument("--models", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--workers", type=int, default=6)
    a.add_argument("--max-usd", type=float, default=10.0)
    a.add_argument("--limit", type=int, default=0, help="first N units only, for a smoke test")
    a = a.parse_args()
    with open(a.units, encoding="ascii") as f:
        units = [u for u in map(json.loads, f) if u["split"] == a.split]
    if a.limit:
        units = units[:a.limit]
    done, spent = set(), 0.0
    if os.path.exists(a.out):
        with open(a.out, encoding="ascii") as f:
            for r in map(json.loads, f):
                done.add((r["unit"], r["prompt"], r["model"]))
                spent += r["cost_usd"]
    prompts = {p: load_prompt(p) for p in a.prompts.split(",")}
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    jobs = [(u, p, m) for m in a.models.split(",") for p in prompts for u in units if (u["id"], p, m) not in done]
    print("%d calls to make, %d already stored, %.4f USD spent in this file" % (len(jobs), len(done), spent))
    lock, state = threading.Lock(), {"spent": spent, "n": 0, "stop": False}
    cwd = tempfile.mkdtemp(prefix="tt_empty_")

    def work(job):
        u, p, m = job
        if state["stop"]:
            return
        r = None
        for _ in range(3):
            try:
                r = call(m, prompts[p], u["segments"], cwd)
                if not r["is_error"] and r["summary"] and r["summary"].strip():
                    break
            except Exception as e:  # a failed call is retried, then stored as an error and never scored as a pass
                r = {"summary": None, "is_error": True, "cost_usd": 0, "error": repr(e)[:300]}
        r.update(unit=u["id"], prompt=p, model=m, unit_sha256=u["sha256"], cli=version)
        with lock:
            with open(a.out, "a", encoding="ascii") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
            state["spent"] += r["cost_usd"]
            state["n"] += 1
            if state["n"] % 50 == 0:
                print("  %d done, %.4f USD" % (state["n"], state["spent"]), flush=True)
            if state["spent"] >= a.max_usd:
                state["stop"] = True

    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))
    print("stored %d calls, total %.4f USD%s" % (state["n"], state["spent"], ", STOPPED at budget" if state["stop"] else ""))


if __name__ == "__main__":
    main()
