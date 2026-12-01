#!/usr/bin/env python3
"""Aggregate findings for the university job postings case study. Reads the jobs database, prints JSON.

    python3 postings_findings.py jobs.db [section] > findings.json
    python3 postings_findings.py jobs.db [section] 2026-05-12 2026-11-15

With two dates the counts are limited to that window, for comparing schools over a stretch when every one
of them was being crawled: postings listed at some point in the window, "open" meaning still listed on the
last day, "closed" meaning gone before it. The weekly section ignores the window.

Sections (one per run, because the host's remote shell cuts output off at 24,000 characters):

    core     overview, days listed, pay coverage, work modes, gaps   (the default)
    weekly   postings opened and closed each week, and how many were open at the end of it
    ai       postings that mention AI, and those where it is the main duty
    ds       the same for data science
    compare  school-by-school comparisons; needs the two window dates (see below)

One run per section, for example:

    for S in core weekly ai ds; do python3 postings_findings.py jobs.db $S > findings_$S.json; done

Read-only (opens the file with mode=ro). Reads the postings table only. Standard library only,
and nothing newer than Python 3.8.

core, weekly: counts and medians by school only; no job titles, descriptions or URLs.
ai, ds: counts by school, plus a flavour of the postings: the commonest titles, the commonest words in
titles, and a few one-sentence excerpts. Those are text from public postings and can name the school, so
keep the raw output out of any public repo.

compare: counts and medians by school and by job family only; no titles or sentences.

What each section reports

  compare       per school, over the window: postings with a pay figure; job mix by title family; full and
                part time; postings opened by month; share still listed after 30, 60 and 90 days (postings
                first seen at least 90 days before the window ends, so each had time to get there);
                descriptions that mention remote or hybrid work; degrees mentioned; how often a closed
                posting's title comes back within 30 days; pay levels after a rough clean-up. The title
                families are keyword rules, checked in the order of FAMILIES; the first that matches wins.

  core
    overview    rows, active postings and the date range seen, per school
    days_open   for postings that have closed: quartiles of last_seen - first_seen, per school (the
                school's first crawl day is left out, because that day is the backlog; still-open
                postings are not counted, so this understates long-running ones)
    salary      share of active postings with a parsed salary, and the median midpoint, per school and kind
    work_mode   active postings by mode of work, for any school that publishes it
    gaps        per school, dates between its first and last crawl on which no posting was first seen
                or last seen (most likely a missed crawl; a quiet day at a small school looks the same)

  weekly        per school and ISO week (Monday to Sunday), for the last WEEKS weeks:
                [opened, closed, open at the end of the week]
    opened      postings first seen that week (the school's first crawl day is left out)
    closed      postings no longer listed, counted in the week they were last seen
    open        postings seen on or before the Sunday and not closed by then
                The newest week is partial. A missed crawl moves openings and closings to the next
                crawl day, which can be in the following week.

  ai, ds        per school, among all postings recorded and among those open now:
    postings    postings with a description
    mentioned   postings where a sentence of the title or description matches the topic's terms,
                after boilerplate is set aside
    in_title    postings whose title matches
    heavy       postings with HEAVY or more separate matching sentences
    main_duty   in_title or heavy: the working definition of "the job is about this"
    boilerplate postings whose only matches are sentences repeated word for word across many of the
                school's postings (an equal-opportunity line, a policy on using AI to apply). The three
                commonest such sentences are shown so they can be checked.
    by_month    all schools together: [postings first seen, mentioned, main_duty] per month
    flavour     per school: commonest titles and title words among postings that mention the topic,
                titles where it is the main duty, and a few matching sentences
"""
import html
import json
import re
import sqlite3
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta

WEEKS = 30  # how many ISO weeks the weekly section goes back
HEAVY = 3  # this many separate matching sentences makes a topic "heavy" in a posting
LIMIT = 23000  # stay under the remote shell's 24,000-character cut-off

# SQL conditions, replaced by set_window() when a date window is given.
LISTED = "1 = 1"  # the posting counts at all
OPEN = "active = 1"  # the posting is open (now, or on the window's last day)
CLOSED = "active = 0"  # the posting has closed (ever, or inside the window)
WINDOW = None


def set_window(start, end):
    global LISTED, OPEN, CLOSED, WINDOW
    for d in (start, end):
        date.fromisoformat(d)  # raises on anything that is not a plain date
    WINDOW = (start, end)
    LISTED = "substr(first_seen,1,10) <= '%s' AND substr(last_seen,1,10) >= '%s'" % (end, start)
    OPEN = "substr(first_seen,1,10) <= '%s' AND substr(last_seen,1,10) >= '%s'" % (end, end)
    # Last seen before the final day means a later crawl inside the window found it gone.
    CLOSED = "substr(first_seen,1,10) >= '%s' AND substr(last_seen,1,10) < '%s'" % (start, end)

# Terms. "AI" must be capitals and a word on its own; "AI/AN" (American Indian or Alaska Native) is not it.
TOPICS = {
    "ai": {
        "exact": r"\bA\.?I\b(?![/-]AN\b)|\bGenAI\b|\bLLMs?\b|\bNLP\b|\bChatGPT\b|\b(?:Microsoft|GitHub) Copilot\b",
        "loose": r"artificial intelligence|machine learning|large language model|generative (?:ai|model)"
        r"|deep learning|neural network|natural language processing|prompt engineering|computer vision",
    },
    "ds": {
        "exact": r"(?!x)x",  # nothing case-sensitive
        "loose": r"data scien(?:ce|tist)|predictive (?:analytics|model)|statistical model|data mining"
        r"|data engineer",
    },
}
STOP = set(
    "the and for with of in to a an at on or i ii iii iv v sr jr senior junior assistant associate "
    "temporary temp part full time student staff position job".split()
)


def quartiles(xs):
    xs = sorted(xs)
    if not xs:
        return None
    if len(xs) < 4:
        return {"n": len(xs), "median": statistics.median(xs)}
    q1, q2, q3 = statistics.quantiles(xs, n=4)
    return {"n": len(xs), "p25": round(q1, 1), "median": round(q2, 1), "p75": round(q3, 1)}


def iso_week(day):
    year, week = day.isocalendar()[0], day.isocalendar()[1]
    return "%d-W%02d" % (year, week)


def core(q, first_day):
    out = {}
    out["overview"] = [dict(r) for r in q(
        """SELECT school_id, COUNT(*) AS postings, SUM(CASE WHEN """ + OPEN + """ THEN 1 ELSE 0 END) AS active,
                  MIN(first_seen) AS first_seen, MAX(last_seen) AS last_seen
           FROM jobs WHERE """ + LISTED + """ GROUP BY school_id ORDER BY postings DESC""")]

    open_days = defaultdict(list)
    for r in q("""SELECT school_id, first_seen, julianday(last_seen) - julianday(first_seen) AS d
                  FROM jobs WHERE """ + CLOSED + """ AND first_seen IS NOT NULL AND last_seen IS NOT NULL"""):
        if r["first_seen"] != first_day[r["school_id"]] and r["d"] is not None and r["d"] >= 0:
            open_days[r["school_id"]].append(r["d"])
    out["days_open"] = {s: quartiles(v) for s, v in sorted(open_days.items())}

    sal = {}
    for r in q("SELECT school_id, COUNT(*) n, SUM(salary_min IS NOT NULL) w FROM jobs WHERE " + OPEN + " GROUP BY school_id"):
        sal[r["school_id"]] = {"active": r["n"], "with_salary": r["w"],
                               "coverage_pct": round(100 * r["w"] / r["n"], 1) if r["n"] else None}
    mids = defaultdict(list)
    for r in q("""SELECT school_id, salary_kind, (salary_min + COALESCE(salary_max, salary_min)) / 2.0 AS mid
                  FROM jobs WHERE """ + OPEN + """ AND salary_min IS NOT NULL AND salary_kind IS NOT NULL"""):
        mids[(r["school_id"], r["salary_kind"])].append(r["mid"])
    for (school, kind), v in sorted(mids.items()):
        sal[school]["median_%s" % kind] = round(statistics.median(v), 2)
        sal[school]["n_%s" % kind] = len(v)
    out["salary"] = sal

    modes = defaultdict(list)
    for r in q("""SELECT school_id, TRIM(modes_of_work) AS mode, COUNT(*) AS n FROM jobs
                  WHERE """ + OPEN + """ AND TRIM(COALESCE(modes_of_work, '')) <> ''
                  GROUP BY 1, 2 ORDER BY 1, n DESC"""):
        modes[r["school_id"]].append({"mode": r["mode"], "n": r["n"]})
    out["work_mode"] = dict(modes)

    gaps = {}
    for school in first_day:
        seen = set()
        for col in ("first_seen", "last_seen"):
            seen |= {r[0][:10] for r in q("SELECT DISTINCT %s FROM jobs WHERE school_id = ? AND %s IS NOT NULL" % (col, col), school)}
        if WINDOW:
            seen = {d for d in seen if WINDOW[0] <= d <= WINDOW[1]}
        if not seen:
            continue
        d, end, missing = date.fromisoformat(min(seen)), date.fromisoformat(max(seen)), []
        while d <= end:
            if d.isoformat() not in seen:
                missing.append(d.isoformat())
            d += timedelta(days=1)
        gaps[school] = {"days_with_no_activity": len(missing), "longest_run": _longest_run(missing),
                        "dates": missing if len(missing) <= 15 else missing[:15] + ["..."]}
    out["gaps"] = gaps
    return out


def weekly(q, first_day):
    rows = q("SELECT school_id, first_seen, last_seen, active FROM jobs WHERE first_seen IS NOT NULL")
    last_crawl = max(date.fromisoformat(r["last_seen"][:10]) for r in rows if r["last_seen"])
    this_monday = last_crawl - timedelta(days=last_crawl.weekday())
    mondays = [this_monday - timedelta(weeks=k) for k in range(WEEKS - 1, -1, -1)]
    by_school = defaultdict(list)
    for r in rows:
        first = date.fromisoformat(r["first_seen"][:10])
        last = date.fromisoformat(r["last_seen"][:10]) if r["last_seen"] else first
        backlog = r["first_seen"] == first_day[r["school_id"]]
        by_school[r["school_id"]].append((first, last, bool(r["active"]), backlog))
    out = {}
    for school, postings in sorted(by_school.items()):
        start = min(p[0] for p in postings)
        weeks = {}
        for monday in mondays:
            sunday = monday + timedelta(days=6)
            if sunday < start:
                continue
            opened = sum(1 for f, _, _, backlog in postings if monday <= f <= sunday and not backlog)
            closed = sum(1 for _, last, active, _ in postings if not active and monday <= last <= sunday)
            still = sum(1 for f, last, active, _ in postings if f <= sunday and (active or last > sunday))
            weeks[iso_week(monday)] = [opened, closed, still]
        out[school] = weeks
    return {"columns": ["opened", "closed", "open_at_end"], "through": last_crawl.isoformat(), "weekly": out}


def _sentences(text):
    """A posting's description as plain sentences and list items."""
    text = re.sub(r"(?i)<\s*(?:br|/p|/li|/div|/h\d)\s*/?>", "\n", text or "")
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    parts = re.split(r"(?<=[.!?])\s+|[\n\r•;]+", text)
    return [re.sub(r"\s+", " ", p).strip() for p in parts if p and p.strip()]


def topic(q, first_day, name):
    exact = re.compile(TOPICS[name]["exact"])
    loose = re.compile(TOPICS[name]["loose"], re.I)

    def hit(text):
        return bool(text) and bool(exact.search(text) or loose.search(text))

    rows = q("""SELECT job_id, school_id, COALESCE(NULLIF(TRIM(working_title), ''), job_title, '') AS title,
                       description, first_seen, (""" + OPEN + """) AS active FROM jobs
                WHERE description IS NOT NULL AND TRIM(description) <> '' AND """ + LISTED + """ ORDER BY job_id""")
    by_school = defaultdict(list)
    for r in rows:
        matching = []
        for sentence in _sentences(r["description"]):
            if hit(sentence) and sentence not in matching:
                matching.append(sentence)
        by_school[r["school_id"]].append({
            "title": re.sub(r"\s+", " ", r["title"]).strip(), "in_title": hit(r["title"]),
            "matching": matching, "month": (r["first_seen"] or "")[:7], "active": bool(r["active"]),
            "backlog": r["first_seen"] == first_day.get(r["school_id"]),
        })

    schools, by_month = {}, defaultdict(lambda: [0, 0, 0])
    for school, postings in sorted(by_school.items()):
        # A sentence repeated word for word across many of a school's postings says nothing about the job.
        repeats = Counter(s.lower() for p in postings for s in p["matching"])
        cutoff = max(15, 0.03 * len(postings))
        stock = {s for s, n in repeats.items() if n >= cutoff}
        for p in postings:
            p["real"] = [s for s in p["matching"] if s.lower() not in stock]
            p["mentioned"] = p["in_title"] or bool(p["real"])
            p["heavy"] = len(p["real"]) >= HEAVY
            p["main"] = p["in_title"] or p["heavy"]
            p["stock_only"] = bool(p["matching"]) and not p["mentioned"]
            if p["month"] and not p["backlog"]:
                tally = by_month[p["month"]]
                tally[0] += 1
                tally[1] += p["mentioned"]
                tally[2] += p["main"]

        def counts(group):
            return {"postings": len(group), "mentioned": sum(p["mentioned"] for p in group),
                    "in_title": sum(p["in_title"] for p in group), "heavy": sum(p["heavy"] for p in group),
                    "main_duty": sum(p["main"] for p in group), "boilerplate": sum(p["stock_only"] for p in group)}

        with_it = [p for p in postings if p["mentioned"]]
        words = Counter(w for p in with_it for w in set(re.findall(r"[a-z]{3,}", p["title"].lower())) if w not in STOP)
        excerpts, used = [], set()
        for p in sorted(with_it, key=lambda p: (not p["real"], p["title"])):
            if p["real"] and p["title"] not in used:
                used.add(p["title"])
                excerpts.append({"t": p["title"][:50], "s": p["real"][0][:150]})
        step = max(1, len(excerpts) // 3)  # spread the few we keep across the alphabet of titles
        schools[school] = {
            "all": counts(postings),
            "active": counts([p for p in postings if p["active"]]),
            "boilerplate_sentences": [[n, s[:150]] for s, n in repeats.most_common() if s in stock][:3],
            "flavour": {
                "titles": [[t[:50], n] for t, n in Counter(p["title"] for p in with_it).most_common(5)],
                "title_words": [[w, n] for w, n in words.most_common(8)],
                "main_duty_titles": [[t[:50], n] for t, n in Counter(p["title"] for p in with_it if p["main"]).most_common(5)],
                "sentences": excerpts[::step][:3],
            },
        }
    out = {"topic": name, "heavy_means": HEAVY, "by_month_columns": ["first_seen", "mentioned", "main_duty"],
           "by_month": dict(sorted(by_month.items())), "schools": schools}
    keep = 3
    while len(json.dumps(out, separators=(",", ":"))) > LIMIT and keep > 0:  # too long for the remote shell
        keep -= 1
        for s in schools.values():
            s["flavour"]["sentences"] = s["flavour"]["sentences"][:keep]
        out["trimmed_to_sentences_per_school"] = keep
    return out


FAMILIES = [  # first match wins
    ("student or temporary", r"\bstudent\b|\btemp(orary)?\b|\bintern(ship)?\b|work[- ]study|graduate (assistant|student)|\bcasual\b|\bseasonal\b"),
    ("faculty and teaching", r"professor|\bfaculty\b|lecturer|instructor|\bdean\b|adjunct|teaching"),
    ("research", r"post[- ]?doc|research|scientist|\bfellow\b|\blab(oratory)?\b"),
    ("clinical and health", r"nurs|\brn\b|\blpn\b|clinic|medical|physician|patient|pharmac|therap|surg|radiolog|\bhealth|dental|veterinar"
                            r"|phlebotom|sonograph|respiratory|\bcare\b|hospital|paramedic|\bemt\b"),
    ("IT and data", r"software|developer|programmer|\bdata\b|database|\bit\b|information technology|systems? (admin|analyst|engineer)"
                    r"|network|cyber|devops|cloud|\bweb\b|applications?\b|business intelligence|\bai\b|machine learning"),
    ("facilities and services", r"custod|maintenance|mechanic|electrician|plumb|carpenter|hvac|grounds|\bcook\b|food|dining|culinary|police"
                                r"|security officer|driver|housekeep|janitor|painter|trades|utility|warehouse|farm|animal (care|tech)"),
    ("athletics", r"\bcoach|athletic"),
    ("administrative and professional", r"admin|coordinator|manager|director|assistant|specialist|officer|account|financ|advis|counsel|analyst"
                                        r"|associate|secretary|clerk|representative|recruit|communications|marketing|development|librar"
                                        r"|program|business|human resources|\bhr\b|executive|supervisor|consultant|editor|designer|writer"
                                        r"|planner|buyer|engineer|technician|architect"),
]
DEGREES = {
    "high_school": r"high school|\bGED\b",
    "bachelor": r"bachelor|baccalaureate|undergraduate degree",
    "master": r"master['\u2019]?s\b|master of\b|\bMBA\b",
    "doctorate": r"ph\.?\s?d\b|doctora(?:te|l)|\bDVM\b|\bM\.D\.|\bJ\.D\.",
}
REMOTE = r"\bremote(?:ly)?\b|telework|telecommut|work(?:ing)? from home"
HYBRID = r"\bhybrid\b"


def _median(xs):
    return round(statistics.median(xs), 1) if xs else None


def compare(q, first_day):
    if not WINDOW:
        sys.exit("compare needs the two window dates")
    start, end = date.fromisoformat(WINDOW[0]), date.fromisoformat(WINDOW[1])
    fams = [(name, re.compile(rx)) for name, rx in FAMILIES]
    degs = {k: re.compile(rx, re.I) for k, rx in DEGREES.items()}
    remote, hybrid = re.compile(REMOTE, re.I), re.compile(HYBRID, re.I)

    def family(title):
        low = title.lower()
        for name, rx in fams:
            if rx.search(low):
                return name
        return "other"

    rows = q("""SELECT school_id, COALESCE(NULLIF(TRIM(working_title), ''), job_title, '') AS title, description,
                       first_seen, last_seen, full_part_time, salary_min, salary_max, salary_kind, modes_of_work
                FROM jobs WHERE first_seen IS NOT NULL AND last_seen IS NOT NULL AND """ + LISTED + " ORDER BY job_id")
    by_school = defaultdict(list)
    for r in rows:
        first = date.fromisoformat(r["first_seen"][:10])
        last = min(date.fromisoformat(r["last_seen"][:10]), end)
        text = html.unescape(re.sub(r"<[^>]+>", " ", r["description"] or "")).strip()
        sents = _sentences(r["description"]) if text else []
        mid = None
        if r["salary_min"] is not None and r["salary_kind"]:
            mid = (r["salary_kind"], (r["salary_min"] + (r["salary_max"] if r["salary_max"] is not None else r["salary_min"])) / 2.0)
        by_school[r["school_id"]].append({
            "title": re.sub(r"\s+", " ", r["title"]).strip().lower(), "fam": family(r["title"]), "first": first, "last": last,
            "open": last >= end, "backlog": r["first_seen"] == first_day[r["school_id"]] or first < start,
            "desc": bool(text), "pay": r["salary_min"] is not None, "mid": mid,
            "ft": (r["full_part_time"] or "").lower(), "mode": (r["modes_of_work"] or "").lower(),
            "remote": [s for s in sents if remote.search(s)], "hybrid": [s for s in sents if hybrid.search(s)],
            "deg": {k: bool(rx.search(text)) for k, rx in degs.items()},
        })

    cohort_end, repost_end = end - timedelta(days=90), end - timedelta(days=30)
    schools, fam_all = {}, defaultdict(lambda: defaultdict(list))
    for school, ps in sorted(by_school.items()):
        for key in ("remote", "hybrid"):  # the same boilerplate rule as the ai and ds sections
            repeats = Counter(s.lower() for p in ps for s in set(p[key]))
            stock = {s for s, n in repeats.items() if n >= max(15, 0.03 * len(ps))}
            for p in ps:
                p[key + "_real"] = any(s.lower() not in stock for s in p[key])
        described = [p for p in ps if p["desc"]]
        new = [p for p in ps if not p["backlog"]]
        cohort = [(min(p["last"], end) - p["first"]).days for p in new if p["first"] <= cohort_end]
        starts = defaultdict(list)
        for p in new:
            starts[p["title"]].append(p["first"])
        title_n = Counter(p["title"] for p in ps)
        closed = [p for p in new if not p["open"] and p["last"] <= repost_end]

        def back(p):
            return any(0 < (f - p["last"]).days <= 30 for f in starts[p["title"]])

        rare = [p for p in closed if title_n[p["title"]] <= 3]
        annual = [p["mid"][1] for p in ps if p["mid"] and p["mid"][0] == "annual"]
        monthly = bool(annual) and statistics.median(annual) < 15000  # the school states pay by the month
        annual = [a * 12 if monthly else a for a in annual]
        annual = [a for a in annual if 15000 <= a <= 1000000]
        hourly = [p["mid"][1] for p in ps if p["mid"] and p["mid"][0] == "hourly" and 7 <= p["mid"][1] <= 200]
        months = Counter(p["first"].isoformat()[:7] for p in new)
        schools[school] = {
            "n": len(ps), "described": len(described), "with_pay": sum(p["pay"] for p in ps),
            "full": sum("full" in p["ft"] for p in ps), "part": sum("part" in p["ft"] for p in ps),
            "mix": dict(Counter(p["fam"] for p in ps)),
            "opened_by_month": dict(sorted(months.items())),
            "cohort": {"n": len(cohort), "ge30": sum(d >= 30 for d in cohort), "ge60": sum(d >= 60 for d in cohort),
                       "ge90": sum(d >= 90 for d in cohort), "median": _median(cohort)},
            "remote": sum(p["remote_real"] for p in described), "hybrid": sum(p["hybrid_real"] for p in described),
            "remote_or_hybrid": sum(p["remote_real"] or p["hybrid_real"] for p in described),
            "mode_field": {"stated": sum(bool(p["mode"]) for p in ps), "hybrid_or_remote": sum("hybrid" in p["mode"] or "remote" in p["mode"] for p in ps),
                           "and_text_agrees": sum(("hybrid" in p["mode"] or "remote" in p["mode"]) and (p["remote_real"] or p["hybrid_real"]) for p in ps),
                           "onsite_only_but_text_mentions": sum(bool(p["mode"]) and not ("hybrid" in p["mode"] or "remote" in p["mode"]) and (p["remote_real"] or p["hybrid_real"]) for p in ps)},
            "degrees": {k: sum(p["deg"][k] for p in described) for k in degs},
            "repost": {"closed": len(closed), "came_back": sum(back(p) for p in closed),
                       "closed_rare_title": len(rare), "came_back_rare_title": sum(back(p) for p in rare)},
            "pay": {"annual_n": len(annual), "annual_median": _median(annual), "hourly_n": len(hourly),
                    "hourly_median": _median(hourly), "monthly_converted": monthly},
        }
        for p in ps:
            f = fam_all[p["fam"]]
            f["n"].append(1)
            if p["desc"]:
                f["described"].append(1)
                f["with_pay"].append(p["pay"])
                f["remote_or_hybrid"].append(p["remote_real"] or p["hybrid_real"])
                f["doctorate"].append(p["deg"]["doctorate"])
            if not p["backlog"] and p["first"] <= cohort_end:
                f["cohort"].append((min(p["last"], end) - p["first"]).days)
            if p["mid"] and p["mid"][0] == "annual":
                a = p["mid"][1] * 12 if monthly else p["mid"][1]
                if 15000 <= a <= 1000000:
                    f["annual"].append(a)
    families = {}
    for name, f in fam_all.items():
        c = f["cohort"]
        families[name] = {"n": len(f["n"]), "described": len(f["described"]), "with_pay": sum(f["with_pay"]),
                          "remote_or_hybrid": sum(f["remote_or_hybrid"]), "doctorate": sum(f["doctorate"]),
                          "cohort_n": len(c), "ge60": sum(d >= 60 for d in c), "median_days": _median(c),
                          "annual_n": len(f["annual"]), "annual_median": _median(f["annual"])}
    return {"cohort_first_seen_through": cohort_end.isoformat(), "repost_closed_through": repost_end.isoformat(),
            "schools": schools, "families": families}


def main(path, section):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    con.row_factory = sqlite3.Row

    def q(sql, *a):
        return con.execute(sql, a).fetchall()

    first_day = {r["school_id"]: r["d"] for r in q("SELECT school_id, MIN(first_seen) d FROM jobs GROUP BY school_id")}
    out = {"generated": date.today().isoformat(), "section": section}
    if WINDOW:
        out["window"] = list(WINDOW)
    if section == "core":
        out.update(core(q, first_day))
    elif section == "weekly":
        out.update(weekly(q, first_day))
    elif section == "compare":
        out.update(compare(q, first_day))
    else:
        out.update(topic(q, first_day, section))
    text = json.dumps(out, separators=(",", ":"))  # compact: the remote shell cuts output off at 24,000 characters
    if len(text) > LIMIT:
        sys.stderr.write("warning: %d characters; the remote shell may cut this off\n" % len(text))
    print(text)


def _longest_run(dates):
    best = run = 0
    prev = None
    for s in dates:
        d = date.fromisoformat(s)
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best, prev = max(best, run), d
    return best


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3, 5) or (len(sys.argv) >= 3 and sys.argv[2] not in ("core", "weekly", "ai", "ds", "compare")):
        sys.exit(__doc__)
    if len(sys.argv) == 5:
        set_window(sys.argv[3], sys.argv[4])
    main(sys.argv[1], sys.argv[2] if len(sys.argv) >= 3 else "core")
