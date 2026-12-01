#!/usr/bin/env python3
"""Boilerplate-cutoff sensitivity (the rule vs. five repeats), the farm-context check on a bare "AI",
the AI / data science overlap, and daily counts around the crawl stall. Runs on every posting recorded.

    python3 check_robustness.py jobs.db <school id for the daily counts> <school ids for last-seen dates, comma separated>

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

def diag2(path, daily, stalled):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True); con.row_factory = sqlite3.Row
    out = {}
    out["daily_first_seen"] = [list(r) for r in con.execute("SELECT substr(first_seen,1,10), COUNT(*) FROM jobs WHERE school_id=? AND first_seen>='2026-10-26' GROUP BY 1", (daily,))]
    out["daily_last_seen_closed"] = [list(r) for r in con.execute("SELECT substr(last_seen,1,10), COUNT(*) FROM jobs WHERE school_id=? AND active=0 AND last_seen>='2026-10-26' GROUP BY 1", (daily,))]
    out["last_dates"] = {s: [list(r) for r in con.execute("SELECT substr(last_seen,1,10), COUNT(*) FROM jobs WHERE school_id=? AND last_seen>='2026-11-12' GROUP BY 1", (s,))] for s in stalled}
    rows = con.execute("SELECT job_id, school_id, COALESCE(NULLIF(TRIM(working_title), ''), job_title, '') AS title, description FROM jobs WHERE description IS NOT NULL AND TRIM(description) <> '' ORDER BY job_id").fetchall()
    farm = re.compile(r"inseminat|breeding|heifer|dairy|cattle|\bbulls?\b|estrus|swine|\bsows?\b|\bherd", re.I)
    flags = defaultdict(dict); out["sens"] = {}; out["insem"] = []
    for name in ("ai", "ds"):
        exact = re.compile(TOPICS[name]["exact"]); loose = re.compile(TOPICS[name]["loose"], re.I)
        hit = lambda t: bool(t) and bool(exact.search(t) or loose.search(t))
        per = defaultdict(list)
        for r in rows:
            m = []
            for s in _sentences(r["description"]):
                if hit(s) and s not in m: m.append(s)
            per[r["school_id"]].append((r["job_id"], r["title"], hit(r["title"]), m))
            if name == "ai":
                bad = [s for s in m if exact.search(s) and not loose.search(s) and farm.search(s)]
                if bad: out["insem"].append([r["school_id"], r["title"][:40], len(m), bad[0][:120]])
        for school, ps in per.items():
            rep = Counter(s.lower() for _, _, _, m in ps for s in m)
            res = {}
            for label, cutoff in (("rule", max(15, 0.03 * len(ps))), ("c5", 5)):
                stock = {s for s, n in rep.items() if n >= cutoff}
                men = main = 0
                for jid, t, it, m in ps:
                    real = [s for s in m if s.lower() not in stock]
                    a = it or bool(real); b = it or len(real) >= HEAVY
                    men += a; main += b
                    if label == "rule": flags[(school, jid)][name] = (a, b)
                res[label] = [men, main]
            out["sens"].setdefault(name, {})[school] = res
    both = defaultdict(lambda: [0, 0, 0, 0])
    for (school, jid), f in flags.items():
        a = f.get("ai", (0, 0)); d = f.get("ds", (0, 0))
        both[school][0] += bool(a[0] and d[0]); both[school][1] += bool(a[1] and d[1]); both[school][2] += bool(a[0] or d[0]); both[school][3] += bool(a[1] or d[1])
    out["overlap_cols"] = ["mention_both", "main_both", "mention_either", "main_either"]; out["overlap"] = dict(both)
    print(json.dumps(out, separators=(",", ":"))[:23500])
diag2(sys.argv[1], sys.argv[2], sys.argv[3].split(","))
