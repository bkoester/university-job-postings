#!/usr/bin/env python3
"""Which terms match, the most repeated matching sentences per school, and sample sentences per term.
Used to judge false positives and whether the boilerplate cutoff misses stock sentences.

    python3 check_terms.py jobs.db ai|ds

Read-only. Prints JSON that carries titles and sentences from postings: keep the output out of public repos.
Uses the terms, sentence splitting and boilerplate rule of ../postings_findings.py, so it checks the same thing.
"""
import json
import os
import random
import re
import sqlite3
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from postings_findings import HEAVY, TOPICS, _sentences  # noqa: E402

def diag(path, name):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True); con.row_factory = sqlite3.Row
    exact = re.compile(TOPICS[name]["exact"]); loose = re.compile(TOPICS[name]["loose"], re.I)
    out = {"desc": {r[0]: [r[1], r[2]] for r in con.execute("SELECT school_id, COUNT(*), SUM(description IS NOT NULL AND TRIM(description)<>'') FROM jobs GROUP BY 1")}}
    rows = con.execute("SELECT school_id, COALESCE(NULLIF(TRIM(working_title), ''), job_title, '') AS title, description FROM jobs WHERE description IS NOT NULL AND TRIM(description) <> '' ORDER BY job_id").fetchall()
    per = defaultdict(list)
    for r in rows:
        m = []
        for s in _sentences(r["description"]):
            if (exact.search(s) or loose.search(s)) and s not in m: m.append(s)
        per[r["school_id"]].append((r["title"], m))
    random.seed(7); pool = defaultdict(list); out["schools"] = {}
    for school, ps in sorted(per.items()):
        rep = Counter(s.lower() for _, m in ps for s in m)
        cutoff = max(15, 0.03 * len(ps))
        terms = Counter()
        for t, m in ps:
            found = set()
            for s in [t] + m:
                for x in exact.findall(s): found.add(x)
                for x in loose.findall(s): found.add(x.lower())
            terms.update(found)
            for s in m:
                ex = exact.findall(s); lo = loose.findall(s)
                if ex and not lo: pool[ex[0]].append(school + "|" + s[:170])
                elif lo: pool[lo[0].lower()].append(school + "|" + s[:170])
        out["schools"][school] = {"n": len(ps), "cutoff": round(cutoff, 1), "top_repeats": [[n, s[:130]] for s, n in rep.most_common(5)], "terms": terms.most_common(14)}
    out["samples"] = {k: random.sample(v, min(len(v), 12 if k in ("AI", "data science", "data scientist", "NLP", "A.I") else 3)) for k, v in sorted(pool.items())}
    out["pool_sizes"] = {k: len(v) for k, v in pool.items()}
    print(json.dumps(out, separators=(",", ":"))[:23500])
diag(sys.argv[1], sys.argv[2])
