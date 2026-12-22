"""Run BM25 and score paired multilingual retrieval. Standard library only."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
CONFIGS = ("baseline", "current-only", "current-and-headings")


def rows(path):
    with open(path, encoding="utf-8-sig") as file:
        return [json.loads(line) for line in file if line.strip()]


DOCS = {r["doc_id"]: r for r in rows(ROOT / "data/corpus.jsonl")}
QUERIES = {r["query_id"]: r for r in rows(ROOT / "data/queries.jsonl")}


def candidates(config):
    if config not in CONFIGS:
        raise ValueError(f"Unknown configuration {config}")
    return {i: doc for i, doc in DOCS.items()
            if config == "baseline" or doc["status"] == "current"}


def tokens(text):
    return re.findall(r"[^\W_]+", text.casefold())


def bm25(config):
    """Rebuild the index for each document pool. No labels are loaded here."""
    index = {}
    for i, doc in candidates(config).items():
        text = doc["text"]
        if config == CONFIGS[-1]:
            text = "\n".join(doc["heading_" + k] for k in ("en", "fr", "de", "lb")) + "\n\n" + text
        index[i] = Counter(tokens(text))
    n = len(index)
    mean = sum(d.total() for d in index.values()) / n
    for qid, query in QUERIES.items():
        scores = dict.fromkeys(index, 0.0)
        for word in sorted(set(tokens(query["question"]))):
            df = sum(word in d for d in index.values())
            idf = math.log1p((n - df + 0.5) / (df + 0.5))
            for i, doc in index.items():
                tf = doc[word]
                scores[i] += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * doc.total() / mean))
        ranking = sorted(index, key=lambda i: (-scores[i], i))
        yield {"query_id": qid, "ranking": ranking}


def grade(run, config):
    pool = set(candidates(config))
    labels = {r["query_id"]: r["gold_doc_id"] for r in rows(ROOT / "data/labels.jsonl")}
    if len(QUERIES) != 48 or labels.keys() != QUERIES.keys():
        raise ValueError("Incomplete question inventory")
    found = {}
    for row in run:
        q, ranking = row["query_id"], row["ranking"]
        if q in found or q not in QUERIES:
            raise ValueError(f"Unknown or duplicate query {q}")
        if not isinstance(ranking, list) or set(ranking) != pool or len(ranking) != len(pool):
            raise ValueError(f"{q} must rank every eligible document exactly once")
        found[q] = ranking
    if found.keys() != QUERIES.keys():
        raise ValueError(f"Missing queries {sorted(QUERIES.keys() - found.keys())}")
    pairs = {}
    for q, gold in labels.items():
        if gold is None:
            continue
        meta = QUERIES[q]
        pairs.setdefault(meta["pair_id"], {})[meta["wording"]] = found[q].index(gold) + 1
    if len(pairs) != 20:
        raise ValueError("Expected 20 answerable pairs")
    return pairs


def summarize(pairs):
    return tuple(sum(value <= k for value in ranks) for k in (1, 3)
                 for ranks in ([r["original"] for r in pairs.values()],
                               [r["paraphrase"] for r in pairs.values()],
                               [max(r.values()) for r in pairs.values()]))


def report(label, pairs):
    print(f"{label:38}", " ".join(f"{n:5}" for n in summarize(pairs)))


def replay():
    saved = rows(ROOT / "observations/rankings.jsonl")
    if len(saved) != 192:
        raise ValueError("Expected 192 recorded rankings")
    for config in CONFIGS:
        live = list(bm25(config))
        report("BM25 / " + config, grade(live, config))
        if config == "baseline":
            baseline = {r["query_id"]: r["ranking"] for r in saved if r["system"] == "BM25"}
            if baseline != {r["query_id"]: r["ranking"] for r in live if r["query_id"].endswith("-original")}:
                raise ValueError("Rebuilt lexical ranking differs from historical BM25")
    e5 = [r for r in saved if r["system"] == "E5"]
    if len(e5) != 24:
        raise ValueError("Incomplete E5 reference")
    # E5 has original wording only. Do not treat it as a paired result.
    labels = {r["query_id"]: r["gold_doc_id"] for r in rows(ROOT / "data/labels.jsonl")}
    print("E5 original only, first / top three:",
          [sum(labels[r["query_id"]] in r["ranking"][:k] for r in e5) for k in (1, 3)])
    contexts = {}
    for config in CONFIGS:
        run = [r for r in saved if r["system"] == "DigiRAG-hybrid-component" and r["configuration"] == config]
        report("Recorded hybrid / " + config, grade(run, config))
        contexts[config] = {r["query_id"]: r["ranking"][:3] for r in run}
    answers = rows(ROOT / "observations/answers.jsonl")
    for treatment in ("baseline", CONFIGS[-1], "table-diagnostic"):
        group = [r for r in answers if r["condition"] == treatment]
        config = "baseline" if treatment == "baseline" else CONFIGS[-1]
        ids = {i for i in QUERIES if i.endswith("-original")
               and (treatment != "table-diagnostic" or i.startswith("Q3-"))}
        if len(group) != len(ids) or set(r["query_id"] for r in group) != ids:
            raise ValueError("Incomplete answer group")
        for r in group:
            if r["context_ids"] != contexts[config][r["query_id"]]:
                raise ValueError("Answer context differs from recorded retrieval")
        scored = [r for r in group if labels[r["query_id"]]]
        absent = [r for r in group if not labels[r["query_id"]]]
        done = sum(r["complete_or_correct_abstention"] and r["gold_cited"] for r in scored)
        abstained = sum(r["complete_or_correct_abstention"] for r in absent)
        print(f"{treatment}: complete and cited {done}/{len(scored)}",
              f" | correct abstentions {abstained}/{len(absent)}" if absent else "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, help="Your JSONL rankings for all 48 queries")
    parser.add_argument("--config", choices=CONFIGS, default="baseline")
    parser.add_argument("--save-bm25", type=Path, help="Write an example submission to a new file")
    args = parser.parse_args()
    print(f"{'Out of 20 pairs':38}  O@1   P@1   B@1   O@3   P@3   B@3")
    if args.save_bm25:
        with args.save_bm25.open("x", encoding="utf-8") as file:
            for row in bm25(args.config):
                print(json.dumps(row), file=file)
    if args.predictions:
        report("Submission / " + args.config, grade(rows(args.predictions), args.config))
    else:
        replay()


if __name__ == "__main__":
    main()
