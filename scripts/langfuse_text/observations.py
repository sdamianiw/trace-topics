"""Turn the study's units into the observations a Claude agent trace would hold in Langfuse.

One GENERATION observation per model call, in the Anthropic Messages shape: the input is {system, messages} with the
whole history so far, the output is the assistant message with its text and tool_use blocks. Tool results travel as
tool_result blocks of the next user message. Fails closed on a unit it cannot map.

Usage: python3 observations.py UNITS.jsonl SYSTEM_PROMPTS.json [split] > observations.jsonl
"""
import json
import sys

RESULT = ("tool_result", "tool_error")


def steps(segments):
    """Group flat rows into model calls: [assistant blocks], [result blocks]."""
    if not segments or segments[0][0] != "user":
        raise ValueError("unit does not start with the user's request")
    out, pending, n = [], [], 0
    cur = None
    for kind, tool, text in segments[1:]:
        if kind in ("assistant", "tool_call"):
            if cur is None or cur["results"]:
                cur = {"blocks": [], "results": []}
                out.append(cur)
            if kind == "assistant":
                cur["blocks"].append({"type": "text", "text": text})
            else:
                n += 1
                call = {"type": "tool_use", "id": "toolu_%04d" % n, "name": tool, "input": json.loads(text)}
                if json.dumps(call["input"], sort_keys=True) != text:
                    raise ValueError("tool input does not round trip")
                cur["blocks"].append(call)
                pending.append(call)
        elif kind in RESULT:
            match = next((c for c in pending if c["name"] == tool), None)
            if cur is None or match is None:
                raise ValueError("tool result without a call: %s" % tool)
            pending.remove(match)
            block = {"type": "tool_result", "tool_use_id": match["id"], "content": text}
            if kind == "tool_error":
                block["is_error"] = True
            cur["results"].append(block)
        else:
            raise ValueError("unknown row kind: %s" % kind)
    if pending:
        raise ValueError("tool call without a result: %s" % pending[0]["name"])
    return out


def observations(unit, system):
    messages = [{"role": "user", "content": unit["segments"][0][2]}]
    out = []
    for i, step in enumerate(steps(unit["segments"])):
        answer = {"role": "assistant", "content": step["blocks"]}
        out.append({"id": "gen-%04d" % i, "type": "GENERATION", "name": "claude",
                    "start": "2026-01-01T00:%02d:%02d.000Z" % divmod(2 * i, 60),
                    "end": "2026-01-01T00:%02d:%02d.000Z" % divmod(2 * i + 1, 60),
                    "input": {"system": system, "messages": list(messages)}, "output": answer})
        messages.append(answer)
        if step["results"]:
            messages.append({"role": "user", "content": step["results"]})
    return out


def main(units_path, systems_path, split=None):
    with open(systems_path, encoding="utf-8") as f:
        systems = json.load(f)
    with open(units_path, encoding="utf-8") as f:
        for line in f:
            unit = json.loads(line)
            if split and unit["split"] != split:
                continue
            row = {"id": unit["id"], "observations": observations(unit, systems[unit["system"]])}
            sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
