#!/usr/bin/env python3
"""Print every table in REPORT.md from the findings script's JSON output.

    python3 make_tables.py                 # tables as in the report
    python3 make_tables.py analysis-set    # AI / data science / pay / days tables from another folder

Reads findings_weekly.json, findings_ai.json and findings_ds.json from this folder (or the folder given) and
findings_core.json / findings_compare.json from analysis-set/. No database needed. Standard library only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


class Labels(dict):
    """School id to public label, from the private key if it is here; otherwise the keys are already labels."""
    def __missing__(self, k):
        return k


KEY = os.path.join(HERE, "..", "school_labels.json")
L = Labels(json.load(open(KEY))["labels"] if os.path.exists(KEY) else {})
WEEKS = ["2026-W%02d" % i for i in range(21, 46)]  # 18 May to 8 November 2026


def load(*parts):
    with open(os.path.join(HERE, *parts)) as f:
        return json.load(f)


def table(title, head, rows):
    print("\n### %s\n" % title)
    print("| " + " | ".join(head) + " |")
    print("| " + " | ".join(["---"] * len(head)) + " |")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")


def pc(a, b):
    return "n/a" if not b else "%d%%" % round(100 * a / b)


def num(n):
    return format(n, ",")


def money(x):
    return "n/a" if not x else "$%s" % format(round(x), ",")


def weekly():
    w = load("findings_weekly.json")["weekly"]
    rows, tot = [], [0, 0, 0, 0]
    for s, v in w.items():
        o, c = [v[k][0] for k in WEEKS], [v[k][1] for k in WEEKS]
        a, b = v["2026-W20"][2], v["2026-W45"][2]
        assert a + sum(o) - sum(c) == b, "open at start + opened - closed should equal open at end (%s)" % s
        tot = [tot[0] + sum(o), tot[1] + sum(c), tot[2] + a, tot[3] + b]
        rows.append((sum(o), [L[s], "%d (%d to %d)" % (round(sum(o) / 25), min(o), max(o)),
                              "%d (%d to %d)" % (round(sum(c) / 25), min(c), max(c)), num(a), num(b), "%+d%%" % round(100 * (b - a) / a)]))
    rows = [r for _, r in sorted(rows, reverse=True)]
    rows.append(["All eleven", round(tot[0] / 25), round(tot[1] / 25), num(tot[2]), num(tot[3]), "%+d%%" % round(100 * (tot[3] - tot[2]) / tot[2])])
    table("Postings opened, closed and open each week (25 weeks, 18 May to 8 November)",
          ["School", "Opened / week", "Closed / week", "Open 17 May", "Open 8 Nov", "Change"], rows)


def topics(folder):
    for name, label in (("ai", "AI"), ("ds", "data science")):
        d = load(folder, "findings_%s.json" % name)
        S, T, rows = d["schools"], [0, 0, 0, 0], []
        for s, v in sorted(S.items(), key=lambda kv: -kv[1]["all"]["mentioned"] / kv[1]["all"]["postings"]):
            a = v["all"]
            T = [T[0] + a["postings"], T[1] + a["mentioned"], T[2] + a["main_duty"], T[3] + a["in_title"]]
            rows.append([L[s], num(a["postings"]), "%d (%.1f%%)" % (a["mentioned"], 100 * a["mentioned"] / a["postings"]),
                         "%d (%.1f%%)" % (a["main_duty"], 100 * a["main_duty"] / a["postings"]), a["in_title"]])
        rows.append(["All ten", num(T[0]), "%s (%.1f%%)" % (num(T[1]), 100 * T[1] / T[0]), "%d (%.1f%%)" % (T[2], 100 * T[2] / T[0]), T[3]])
        table("Postings that mention %s%s" % (label, " (window %s to %s)" % tuple(d["window"]) if "window" in d else " (every posting recorded)"),
              ["School", "Postings", "Mention", "Main duty", "In the title"], rows)
        print("\nShare mentioning it, by month first seen: " +
              ", ".join("%s %.1f%%" % (m, 100 * v[1] / v[0]) for m, v in d["by_month"].items() if "2026-05" <= m <= "2026-11"))
        print("Postings set aside as boilerplate-only: " + ", ".join("%s %d" % (L[s], v["all"]["boilerplate"]) for s, v in S.items() if v["all"]["boilerplate"]) or "none")


def core():
    c = load("analysis-set", "findings_core.json")
    sal = c["salary"]
    table("Pay stated, postings open on the last day of the analysis set", ["School", "With pay", "Open postings"],
          [[L[s], "%g%%" % v["coverage_pct"], num(v["active"])] for s, v in sorted(sal.items(), key=lambda kv: -(kv[1]["coverage_pct"] or 0))])
    table("Days listed, postings that opened and closed inside the analysis set", ["School", "Median days", "Middle half", "Closed postings"],
          [[L[s], "%g" % v["median"], "%g to %g" % (v["p25"], v["p75"]), num(v["n"])] for s, v in sorted(c["days_open"].items(), key=lambda kv: kv[1]["median"])])
    for s, modes in c["work_mode"].items():
        n = sum(m["n"] for m in modes)
        table("Work modes, %s (the one school that publishes them)" % L[s], ["Mode", "Open postings", "Share"], [[m["mode"], m["n"], pc(m["n"], n)] for m in modes])


def compare():
    d = load("analysis-set", "findings_compare.json")
    S, F = d["schools"], d["families"]
    order = sorted(S, key=lambda s: -S[s]["n"])
    fams = ["administrative and professional", "clinical and health", "research", "faculty and teaching", "student or temporary",
            "facilities and services", "IT and data", "athletics", "other"]
    cov = lambda s: -(S[s]["with_pay"] / S[s]["described"] if S[s]["described"] else -1)
    table("Pay stated, all postings in the set", ["School", "Postings", "With pay", "Share"],
          [[L[s], num(S[s]["n"]), num(S[s]["with_pay"]), pc(S[s]["with_pay"], S[s]["described"])] for s in sorted(S, key=cov)])
    table("How long postings stay up, counting the ones still open (first seen through %s)" % d["cohort_first_seen_through"],
          ["School", "Postings", "Median days", "Still up at 30 days", "At 60 days", "At 90 days"],
          [[L[s], num(c["n"]), "%g" % c["median"], pc(c["ge30"], c["n"]), pc(c["ge60"], c["n"]), pc(c["ge90"], c["n"])]
           for s, c in sorted(((s, S[s]["cohort"]) for s in S), key=lambda sc: -sc[1]["ge60"] / sc[1]["n"])])
    tot = sum(x["n"] for x in F.values())
    table("Job mix by title", ["School"] + fams,
          [[L[s]] + [pc(S[s]["mix"].get(f, 0), S[s]["n"]) for f in fams] for s in order] + [["All eleven"] + [pc(F[f]["n"], tot) for f in fams]])
    table("The same measures by job family, all schools together",
          ["Job family", "Postings", "With pay", "Median days up", "Still up at 60 days", "Median annual pay", "Mention remote or hybrid", "Mention a doctorate"],
          [[f, num(F[f]["n"]), pc(F[f]["with_pay"], F[f]["described"]), "%g" % F[f]["median_days"], pc(F[f]["ge60"], F[f]["cohort_n"]),
            money(F[f]["annual_median"]), pc(F[f]["remote_or_hybrid"], F[f]["described"]), pc(F[f]["doctorate"], F[f]["described"])] for f in fams])
    table("Full time and part time", ["School", "Full time", "Part time", "Not stated"],
          [[L[s], pc(S[s]["full"], S[s]["n"]), pc(S[s]["part"], S[s]["n"]), pc(S[s]["n"] - S[s]["full"] - S[s]["part"], S[s]["n"])] for s in order])
    table("Postings opened by month", ["School", "May (part)", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov (part)"],
          [[L[s]] + [num(S[s]["opened_by_month"].get("2026-%02d" % m, 0)) for m in range(5, 12)] for s in order])
    rk = lambda s: -(S[s]["remote_or_hybrid"] / S[s]["described"] if S[s]["described"] else -1)
    table("Remote and hybrid work, from the description text", ["School", "Either", "Remote", "Hybrid"],
          [[L[s], pc(S[s]["remote_or_hybrid"], S[s]["described"]), pc(S[s]["remote"], S[s]["described"]), pc(S[s]["hybrid"], S[s]["described"])] for s in sorted(S, key=rk)])
    for s in S:
        m = S[s]["mode_field"]
        if m["stated"]:
            print("\nCheck against %s's work-mode field: %s of %s hybrid or remote (%s); the text search finds %s of those and flags %s of the on-site ones."
                  % (L[s], num(m["hybrid_or_remote"]), num(m["stated"]), pc(m["hybrid_or_remote"], m["stated"]),
                     pc(m["and_text_agrees"], m["hybrid_or_remote"]), pc(m["onsite_only_but_text_mentions"], m["stated"] - m["hybrid_or_remote"])))
    table("Degrees mentioned", ["School", "High school", "Bachelor's", "Master's", "Doctorate"],
          [[L[s]] + [pc(S[s]["degrees"][k], S[s]["described"]) for k in ("high_school", "bachelor", "master", "doctorate")] for s in order])
    pk = lambda s: -S[s]["repost"]["came_back_rare_title"] / max(1, S[s]["repost"]["closed_rare_title"])
    table("Titles that come back within 30 days (closed through %s)" % d["repost_closed_through"],
          ["School", "Closed postings", "Title came back", "Closed, distinctive title", "Came back"],
          [[L[s], num(r["closed"]), pc(r["came_back"], r["closed"]), num(r["closed_rare_title"]), pc(r["came_back_rare_title"], r["closed_rare_title"])]
           for s, r in ((s, S[s]["repost"]) for s in sorted(S, key=pk))])
    table("Pay levels, after a rough clean-up (medians from fewer than five postings not shown)",
          ["School", "Median annual", "Postings", "Median hourly", "Postings"],
          [[L[s], money(p["annual_median"]) if p["annual_n"] >= 5 else "n/a", num(p["annual_n"]),
            "$%.2f" % p["hourly_median"] if p["hourly_n"] >= 5 else "n/a", num(p["hourly_n"])]
           for s, p in ((s, S[s]["pay"]) for s in sorted(S, key=lambda s: -(S[s]["pay"]["annual_median"] or 0)))])


if __name__ == "__main__":
    weekly()
    topics(sys.argv[1] if len(sys.argv) > 1 else "")
    core()
    compare()
