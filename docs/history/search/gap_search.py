"""Reproducible literature search for the gap claim. Logs every query, hit count and title to search_log.json.

Two parts:
  1. Citation chase: every work that cites the labeled agent failure datasets (MAST, TRAIL, AgentRx, Who&When)
     or Clio, whose title or abstract mentions clustering or topic modeling.
  2. arXiv full query: abstracts that mention clustering or topic modeling together with agent or LLM traces and failures.
"""
import json, re, time, urllib.parse, urllib.request, xml.etree.ElementTree as ET

OUT = "search_log.json"
log = {"date": time.strftime("%Y-%m-%d"), "openalex": {}, "arxiv": {}}
UA = {"User-Agent": "gap-search/0.1 (research script)"}
CLUSTER = re.compile(r"\b(cluster\w*|topic model\w*|BERTopic|LDA|latent dirichlet|HDBSCAN|unsupervised discover\w*)\b", re.I)


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:  # rate limits or transient errors: back off, then record the failure
            err = repr(e)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(err)


def openalex_work(title):
    q = urllib.parse.quote(title)
    d = json.loads(get(f"https://api.openalex.org/works?search={q}&per-page=3"))
    return d["results"][0] if d["results"] else None


def abstract(w):
    inv = w.get("abstract_inverted_index") or {}
    pos = sorted((p, word) for word, ps in inv.items() for p in ps)
    return " ".join(word for _, word in pos)


SEEDS = {
    "MAST": "Why Do Multi-Agent LLM Systems Fail?",
    "TRAIL": "TRAIL: Trace Reasoning and Agentic Issue Localization",
    "AgentRx": "AgentRx",
    "WhoWhen": "Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems",
    "Clio": "Clio: Privacy-Preserving Insights into Real-World AI Use",
}
for key, title in SEEDS.items():
    try:
        w = openalex_work(title)
        entry = {"query_title": title, "matched": w and w["display_name"], "id": w and w["id"],
                 "cited_by_count": w and w["cited_by_count"], "citing_total": 0, "citing_cluster_hits": []}
        if w:
            wid = w["id"].rsplit("/", 1)[-1]
            cursor = "*"
            while cursor:
                d = json.loads(get(f"https://api.openalex.org/works?filter=cites:{wid}&per-page=200&cursor={cursor}"))
                for c in d["results"]:
                    entry["citing_total"] += 1
                    text = (c.get("display_name") or "") + " " + abstract(c)
                    if CLUSTER.search(text):
                        entry["citing_cluster_hits"].append({"title": c.get("display_name"), "year": c.get("publication_year"),
                                                             "doi": c.get("doi"), "id": c["id"]})
                cursor = d["meta"].get("next_cursor")
                time.sleep(0.2)
        log["openalex"][key] = entry
    except Exception as e:
        log["openalex"][key] = {"query_title": title, "error": repr(e)}
    time.sleep(1)

AX = "{http://www.w3.org/2005/Atom}"
ARXIV_QUERIES = [
    'abs:(cluster OR clustering OR "topic model" OR BERTopic) AND abs:(agent OR agentic) AND abs:(trace OR traces OR trajectories) AND abs:(failure OR failures OR error)',
    'abs:("failure mode" OR "failure modes") AND abs:(cluster OR clustering OR "topic modeling") AND abs:(LLM OR "language model")',
    'abs:(BERTopic OR HDBSCAN) AND abs:(rare OR prevalence OR "small clusters" OR outlier) AND abs:(recall OR recovery OR detect)',
    'abs:("error analysis" OR "error taxonomy") AND abs:(automated OR unsupervised) AND abs:(cluster OR clustering) AND abs:(LLM OR agent)',
]
for q in ARXIV_QUERIES:
    try:
        url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": q, "start": 0, "max_results": 200})
        root = ET.fromstring(get(url))
        total = root.find("{http://a9.com/-/spec/opensearch/1.1/}totalResults").text
        hits = [{"title": " ".join(e.find(AX + "title").text.split()), "id": e.find(AX + "id").text,
                 "published": e.find(AX + "published").text[:10]} for e in root.findall(AX + "entry")]
        log["arxiv"][q] = {"total": int(total), "entries": hits}
    except Exception as e:
        log["arxiv"][q] = {"error": repr(e)}
    time.sleep(4)

json.dump(log, open(OUT, "w"), indent=1)
for k, v in log["openalex"].items():
    print("OPENALEX", k, "|", v.get("matched"), "| cited_by", v.get("cited_by_count"), "| scanned", v.get("citing_total"),
          "| cluster hits", len(v.get("citing_cluster_hits", [])), v.get("error", ""))
for q, v in log["arxiv"].items():
    print("ARXIV total", v.get("total"), "|", q[:90], v.get("error", ""))
