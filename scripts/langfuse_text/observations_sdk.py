"""Units in the shape of Langfuse's own Claude Agent SDK fixture (claude-agent-2025-12-22.trace.json): a root span
that holds the prompt and the system prompt, one generation per assistant block, one tool observation per result.

Usage: python3 observations_sdk.py UNITS.jsonl SYSTEM_PROMPTS.json > observations.jsonl
"""
import json
import sys


KINDS = ("assistant", "tool_call", "tool_result", "tool_error")


def stamp(i):
    return "2026-01-01T00:%02d:%02d.%03dZ" % (i // 60000, i // 1000 % 60, i % 1000)


def observations(unit, system):
    seg = unit["segments"]
    if not seg or seg[0][0] != "user" or any(k not in KINDS for k, _, _ in seg[1:]):
        raise ValueError("unit does not start with the user's request or holds an unknown row")
    final = [t for k, _, t in seg if k == "assistant"][-1]
    out = [{"id": "span", "type": "SPAN", "name": "claude.conversation", "parent": None, "start": stamp(1),
            "end": stamp(len(seg) * 100 + 100), "input": {"prompt": seg[0][2], "system": system},
            "output": {"content": [{"type": "text", "text": final}], "role": "assistant"}}]
    waiting, n, first = [], 0, True
    for i, (kind, tool, text) in enumerate(seg[1:], 1):
        t = i * 100
        if kind in ("assistant", "tool_call"):
            if kind == "assistant":
                block = {"type": "text", "text": text}
            else:
                n += 1
                block = {"type": "tool_use", "id": "toolu_%04d" % n, "name": tool, "input": json.loads(text)}
                if json.dumps(block["input"], sort_keys=True) != text:
                    raise ValueError("tool input does not round trip")
                waiting.append(block)
            # the fixture's first turn holds the user message, every later one the literal {"content": "role"}
            out.append({"id": "gen-%04d" % i, "type": "GENERATION", "name": "claude.assistant.turn", "parent": "span",
                        "start": stamp(t), "end": stamp(t + 50),
                        "input": {"content": seg[0][2], "role": "user"} if first else {"content": "role"},
                        "output": {"content": [block], "role": "assistant"}})
            first = False
        else:
            call = next((c for c in waiting if c["name"] == tool), None)
            if call is None:
                raise ValueError("tool result without a call: %s" % tool)
            waiting.remove(call)
            # the fixture holds no failed tool. A failed span reaches Langfuse with level ERROR, an assumption here
            out.append({"id": "tool-%04d" % i, "type": "TOOL", "name": tool, "parent": "span", "start": stamp(t),
                        "end": stamp(t + 50), "input": {"input": call["input"]},
                        "output": {"content": [{"type": "text", "text": text}]},
                        "level": "ERROR" if kind == "tool_error" else "DEFAULT"})
    if waiting:
        raise ValueError("tool call without a result: %s" % waiting[0]["name"])
    return out


if __name__ == "__main__":
    systems = json.load(open(sys.argv[2], encoding="utf-8"))
    for line in open(sys.argv[1], encoding="utf-8"):
        unit = json.loads(line)
        row = {"id": unit["id"], "observations": observations(unit, systems[unit["system"]])}
        sys.stdout.write(json.dumps(row, ensure_ascii=False) + "\n")
