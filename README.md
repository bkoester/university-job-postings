# University job postings: findings

Counts and code behind a study of public job postings at eleven large universities in ten states, collected
by a daily scraper from May 2026.

The universities are labelled School A to School K. The applicant-tracking vendors are not named. This repo
holds counts only: no posting titles, no description text, no URLs, and no database.

## What is here

| File | What it is |
| --- | --- |
| `2026-12-01/REPORT.md` | The findings: weekly openings and closings, AI and data science postings, pay, how long postings stay up, job mix, and how far to trust each. |
| `postings_findings.py` | The script that produced the counts. Read-only against a SQLite table of postings. Standard library only. |
| `2026-12-01/make_tables.py` | Prints every table in the report from the JSON here. No database needed. |
| `2026-12-01/check_terms.py`, `check_robustness.py` | The checks behind the report's caveats. They need the database. |
| `2026-12-01/findings_*.json` | Counts on every posting recorded. |
| `2026-12-01/analysis-set/findings_*.json` | Counts on the analysis set: 12 May to 15 November 2026, when all eleven schools were crawled every day. |

## Reproduce the tables

    cd 2026-12-01
    python3 make_tables.py

Every table in the report prints from the JSON. The script also checks that, for each school, postings open
at the start plus opened minus closed equals postings open at the end.

## What you cannot reproduce from here

- The counts themselves. They come from the scraper's database, which is not published. The script is here so
  the definitions can be read: what counts as open, as a mention, as a main duty, as boilerplate.
- The AI and data science sections of the script also print sample titles and sentences. Those fields are
  removed from the JSON here because posting text can name the school.
- The scraper is in a separate private repo.

## The table the script expects

One row per posting in a table called `jobs`, with at least: `job_id`, `school_id`, `working_title`,
`job_title`, `description`, `first_seen`, `last_seen`, `active`, `full_part_time`, `modes_of_work`,
`salary_min`, `salary_max`, `salary_kind`.

    python3 postings_findings.py jobs.db core
    python3 postings_findings.py jobs.db compare 2026-05-12 2026-11-15
