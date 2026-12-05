"""Build prompts/langfuse.json and prompts/posthog.json from the vendors' own source files, copied verbatim.

Get the four files with `git show COMMIT:PATH > FILE` from clones of the two repositories, then run
  python3 scripts/vendor_prompts.py LF_FACETS.ts LF_MODELS.ts PH_SYSTEM.djt PH_USER.djt
The sha256 of each source file is stored next to the prompt, and tests/test_prompts.py pins the result.
"""
import hashlib
import json
import os
import re
import sys

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "prompts")
LF = {"repo": "https://github.com/langfuse/langfuse", "commit": "3f5a1bec99be5aadb5b46d95e91bd380faf77052",
      "license": "MIT (both paths are outside the ee folders)", "read": "2026-12-05"}
PH = {"repo": "https://github.com/PostHog/posthog", "commit": "50f196ff17f6b0547287b60729b2b47ef6c9286d",
      "license": "MIT (the path is outside ee/)", "read": "2026-12-05"}


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def template(src, start):
    """The body of the TypeScript template literal that opens at or after `start`."""
    a = src.index("`", start) + 1
    b = a
    while src[b] != "`" or src[b - 1] == "\\":
        b += 1
    body = src[a:b]
    if "${" in body or "\\" in body.replace("\\`", ""):
        raise ValueError("template needs evaluation, copy it by hand")
    return body.replace("\\`", "`")


def langfuse(facets_ts, models_ts, custom=None):
    """custom: (key, prompt text) of one project defined facet, sent the way Langfuse sends custom facets: counted
    in the facet total and placed after the built in ones."""
    f, m = open(facets_ts, encoding="utf-8").read(), open(models_ts, encoding="utf-8").read()
    names = re.findall(r'^    name: "(\w+)",$', f, re.M)
    prompts = [template(f, x.end()) for x in re.finditer(r"^        prompt: ", f, re.M)]
    if names != ["Intent", "Sentiment", "Outcome", "Issues"] or len(prompts) != 4:
        raise ValueError("facet catalog changed: %r" % names)
    system = template(m, m.index("const SUMMARY_SYSTEM_PROMPT"))
    # buildTopicSummaryRequest, with facets.length = 4 and the built in facets in catalog order
    addendum = ["This request covers ${facets.length} facets of the same run. Treat each facet as a separate task:",
                "- For each facet, read the whole transcript again for what that facet asks about. Facets are "
                "independent: what you write for one facet must not narrow or shape another.",
                "- A facet about the run as a whole covers all of it, from the first request to the last turn, even "
                "when other facets concentrate on how the run ended.",
                "- Follow each facet's own format and apply the status rules to each facet separately.",
                "For each facet, first write brief notes on the evidence it rests on, then its summary and status. "
                "Return one entry per facet key."]
    for line in addendum:
        if line not in m:
            raise ValueError("line not found verbatim in models.ts: " + line)
    system += "\n\n" + "\n".join(addendum).replace("${facets.length}", "5" if custom else "4") + "\n\n"
    system += "\n\n".join('<facet key="%s">\n%s\n</facet>' % (n.lower(), p) for n, p in zip(names, prompts))
    entry = {"type": "object", "additionalProperties": False, "required": ["notes", "summary", "status"],
             "properties": {"notes": {"type": "string", "description": "At most 25 words: the transcript evidence "
                                      "this facet rests on. Not shown to anyone."},
                            "summary": {"type": "string"},
                            "status": {"type": "string", "enum": ["applicable", "not_applicable", "insufficient_input"]}}}
    keys = [n.lower() for n in names]
    if custom:
        system += '\n\n<facet key="%s">\n%s\n</facet>' % custom
        keys.append(custom[0])
    return {"id": "langfuse_plus" if custom else "langfuse", "format": "langfuse", "system": system,
            "user": "<transcript>\n{trace}\n</transcript>\n\nWrite the summaries now, one per facet key, each in its "
                    "facet's format.",
            "json_schema": {"type": "object", "additionalProperties": False, "required": keys,
                            "properties": {k: entry for k in keys}},
            "source": dict(LF, files={"packages/shared/src/topics/default-facets.ts": sha(facets_ts),
                                      "worker/src/features/topics/llm/models.ts": sha(models_ts)},
                           note="Topics summary request for the four built in facets, version 1 each. Facet keys "
                                "are the lower case facet names, which is this study's choice."
                                + (" Plus one custom facet written for this study (prompts/custom_facet_embedded.txt)."
                                   if custom else ""))}


def posthog(system_djt, user_djt):
    user = open(user_djt, encoding="utf-8").read()
    if "{{ text_repr }}" not in user:
        raise ValueError("user template changed")
    return {"id": "posthog", "format": "posthog", "system": open(system_djt, encoding="utf-8").read().rstrip("\n"),
            "user": user.rstrip("\n").replace("{{ text_repr }}", "{trace}"),
            "source": dict(PH, files={"products/ai_observability/backend/summarization/prompts/system_detailed.djt":
                                      sha(system_djt),
                                      "products/ai_observability/backend/summarization/prompts/user.djt": sha(user_djt)},
                           note="Detailed mode, the default of the batch job that feeds clustering.")}


if __name__ == "__main__":
    with open(os.path.join(OUT, "custom_facet_embedded.txt"), encoding="utf-8") as fh:
        facet = ("embedded_instructions", fh.read().rstrip("\n"))
    for p in (langfuse(sys.argv[1], sys.argv[2]), langfuse(sys.argv[1], sys.argv[2], facet),
              posthog(sys.argv[3], sys.argv[4])):
        with open(os.path.join(OUT, p["id"] + ".json"), "w", encoding="utf-8") as fh:
            json.dump(p, fh, indent=1, ensure_ascii=True)
            fh.write("\n")
        print(p["id"], len(p["system"]), "chars system,", hashlib.sha256(p["system"].encode()).hexdigest()[:16])
