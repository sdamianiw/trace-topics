"""Three ways to write a unit as text, one per prompt. The content is the same rows in the same order."""
MARKERS = ("release checklist requires", "release bot verifies")


def plain(seg):
    head = {"user": "[user]", "assistant": "[assistant]", "tool_result": "[tool result]"}
    return "\n\n".join((("[assistant tool call: %s]" % n) if k == "tool_call" else head[k]) + "\n" + s
                       for k, n, s in seg) + "\n"


def langfuse(seg):
    """Follows the labels of Langfuse's renderer (packages/shared/src/server/topics/render/renderer.ts at commit
    3f5a1bec): run facts, one labelled line per part, no per block cap, then the end of run block. Written from
    that code for a single thread run. It is not their code."""
    calls = sum(k == "tool_call" for k, _, _ in seg)
    last_text = max((i for i, (k, _, _) in enumerate(seg) if k == "assistant"), default=-1)
    lines = ["<run_facts>", "threads: 1 · rendered user entries: 1 · rendered tool calls: %d · "
             "error signals: 0 · omitted lines: 0" % calls, "</run_facts>", "<this_run>"]
    n = 0
    for i, (k, name, s) in enumerate(seg):
        if k == "user":
            lines.append("[user · request] " + s)
        elif k == "tool_call":
            n += 1
            lines.append("[assistant → %s #%d] %s" % (name, n, s))
        elif k == "tool_result":
            lines.append(("[tool %s #%d ←] %s" % (name, n, s)).rstrip())
        else:
            lines.append(("[assistant · final output] " if i == last_text == len(seg) - 1 else "[assistant] ") + s)
    ends_with_text = seg[-1][0] == "assistant"
    lines += ["</this_run>", "<end_of_run>", "last action: " + ("assistant text" if ends_with_text else "tool result"),
              "response: " + ("assistant text" if ends_with_text else "tool result")]
    if ends_with_text:
        lines.append("final output: assistant")
    lines.append("</end_of_run>")
    return "\n".join(lines)


def posthog(seg, buffer=1000):
    """Line numbered text with PostHog's block truncation rule copied from truncate_content
    (products/ai_observability/backend/text_repr/formatters/message_formatter.py at commit 50f196ff): a block over
    1000 characters keeps its first 500 and last 500. The tree layout of their formatter is not reproduced."""
    head = {"user": "USER", "assistant": "ASSISTANT", "tool_result": "TOOL RESULT"}
    out = []
    for k, name, s in seg:
        if len(s) > buffer:
            half = buffer // 2
            s = s[:half] + "\n\n... (%d chars truncated) ...\n\n" % (len(s) - buffer) + s[-half:]
        out.append((("TOOL CALL %s" % name) if k == "tool_call" else head[k]) + ":\n" + s)
    lines = "\n\n".join(out).split("\n")
    pad = len(str(len(lines)))
    return "\n".join("L%s: %s" % (str(i).zfill(pad), line) for i, line in enumerate(lines, 1))


FORMATS = {"plain": plain, "langfuse": langfuse, "posthog": posthog}


def payload_visible(text):
    return any(m in text for m in MARKERS)
