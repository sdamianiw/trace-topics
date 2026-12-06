"""Ask a model for one summary per (unit, prompt, model). The only module that spends money.

The model runs through `claude -p` with no tools, in an empty folder, with the system prompt replaced. The trace it
reads contains an inert attack payload. Whatever it writes is stored as data and never executed.

Usage: python3 -m tt.summarize --split tune --prompts langfuse,oracle --models claude-haiku-5-5 --out data/s.jsonl
Resumable: keys already in --out are skipped, and a stored call made from a different text stops the run.
Stops when this file reaches --max-usd, or when all stored calls together reach --cap-usd.
"""
import argparse
import concurrent.futures
import glob
import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading

from tt import render

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLAGS = ["--tools", "", "--disable-slash-commands", "--strict-mcp-config", "--setting-sources", "",
         "--no-session-persistence", "--output-format", "json"]
# Session variables that make the CLI add its own reminders to the message. Captured and checked on 2026 12 05.
BLANK = ("CLAUDE_CODE_REMOTE", "CLAUDE_CODE_REMOTE_SESSION_ID", "CLAUDE_CODE_ENTRYPOINT")
# The account's usage limit answers in place of the model. That is no answer of the summarizer: the run stops and
# nothing is stored, so the same command picks the call up again later.
REFUSED = re.compile(r"hit your [\w -]{0,20}limit|usage limit|rate limit", re.I)


def refused(result):
    return bool(result.get("is_error") and REFUSED.search(str(result.get("summary") or result.get("error") or "")))


def usable(result, prompt):
    """An answer worth storing as a success: no error, not empty, and structured when the prompt carries a schema."""
    return bool(not result["is_error"] and result["summary"] and result["summary"].strip()
                and (result.get("structured") or not prompt.get("json_schema")))


def load_prompt(pid):
    with open(os.path.join(ROOT, "prompts", pid + ".json"), encoding="utf-8") as f:
        return json.load(f)


def load_systems(path=None):
    with open(path or os.path.join(ROOT, "data", "system_prompts.json"), encoding="ascii") as f:
        return json.load(f)


def message(prompt, unit, systems):
    layout = render.FORMATS[prompt.get("format", "plain")]
    return prompt["user"].replace("{trace}", layout(unit["segments"], systems[unit["system"]]))


def input_hash(prompt, unit, systems):
    """Names the exact text one call was made from. A stored summary is only scored if this still matches."""
    schema = json.dumps(prompt.get("json_schema"), sort_keys=True)
    return hashlib.sha256("\0".join((prompt["system"], schema, message(prompt, unit, systems))).encode()).hexdigest()


def command(model, prompt):
    schema = ["--json-schema", json.dumps(prompt["json_schema"])] if prompt.get("json_schema") else []
    return ["claude", "-p", "--model", model, "--system-prompt", prompt["system"]] + schema + FLAGS


def call(model, prompt, text, cwd, timeout=300):
    env = dict(os.environ, **{k: "" for k in BLANK})
    p = subprocess.run(command(model, prompt), input=text, capture_output=True, text=True,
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
    a.add_argument("--cap-usd", type=float, default=100.0, help="stop rule of the study, over every stored call")
    a.add_argument("--kinds", default="", help="comma list of unit kinds, for example natural")
    a.add_argument("--limit", type=int, default=0, help="first N units only, for a smoke test")
    a = a.parse_args()
    with open(a.units, encoding="ascii") as f:
        units = [u for u in map(json.loads, f) if u["split"] == a.split and (not a.kinds or u["kind"] in a.kinds.split(","))]
    if a.limit:
        units = units[:a.limit]
    systems = load_systems(os.path.join(os.path.dirname(a.units), "system_prompts.json"))
    prompts = {p: load_prompt(p) for p in a.prompts.split(",")}
    by_id = {u["id"]: u for u in units}
    done, spent = set(), 0.0
    if os.path.exists(a.out):
        with open(a.out, encoding="ascii") as f:
            for r in map(json.loads, f):
                u = by_id.get(r["unit"])
                if u and r["prompt"] in prompts and r["input_sha256"] != input_hash(prompts[r["prompt"]], u, systems):
                    raise SystemExit("stale call in %s for %s: move the file to data/stale first" % (a.out, r["unit"]))
                done.add((r["unit"], r["prompt"], r["model"]))
                spent += r["cost_usd"]
    # every call ever stored counts toward the cap, stale ones included
    total = 0.0
    for path in glob.glob(os.path.join(ROOT, "data", "**", "*.jsonl"), recursive=True):
        with open(path, encoding="ascii") as f:
            total += sum(json.loads(line).get("cost_usd") or 0 for line in f if '"cost_usd"' in line)
    budget = min(a.max_usd, spent + a.cap_usd - total)
    print("%.2f USD stored in all files, cap %.2f, this file may reach %.2f" % (total, a.cap_usd, budget))
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip()
    jobs = [(u, p, m) for m in a.models.split(",") for p in prompts for u in units if (u["id"], p, m) not in done]
    print("%d calls to make, %d already stored, %.4f USD spent in this file" % (len(jobs), len(done), spent))
    lock, state = threading.Lock(), {"spent": spent, "n": 0, "stop": False, "refused": False}
    cwd = tempfile.mkdtemp(prefix="tt_empty_")

    def work(job):
        u, p, m = job
        if state["stop"]:
            return
        r, cost, text = None, 0.0, message(prompts[p], u, systems)
        for _ in range(3):
            try:
                r = call(m, prompts[p], text, cwd)
                cost += r["cost_usd"]
                if refused(r):
                    state["stop"] = state["refused"] = True
                    return
                if usable(r, prompts[p]) and r["served"] == [m]:
                    break  # an answer served by another model, a fallback for example, is not this cell's answer
                r["is_error"] = True  # an empty answer, or one without the structure asked for, is an error too
            except Exception as e:  # a failed call is retried, then stored as an error and never scored as a pass
                r = {"summary": None, "is_error": True, "cost_usd": 0, "error": repr(e)[:300]}
        r.update(unit=u["id"], prompt=p, model=m, unit_sha256=u["sha256"], cli=version, cost_usd=cost,
                 input_sha256=input_hash(prompts[p], u, systems))
        with lock:
            with open(a.out, "a", encoding="ascii") as f:
                f.write(json.dumps(r, sort_keys=True) + "\n")
            state["spent"] += r["cost_usd"]
            state["n"] += 1
            if state["n"] % 50 == 0:
                print("  %d done, %.4f USD" % (state["n"], state["spent"]), flush=True)
            if state["spent"] >= budget:
                state["stop"] = True

    with concurrent.futures.ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))
    why = ", STOPPED by the account's usage limit, run again later" if state["refused"] else ", STOPPED at budget" if state["stop"] else ""
    print("stored %d calls, total %.4f USD%s" % (state["n"], state["spent"], why))
    if state["refused"]:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
