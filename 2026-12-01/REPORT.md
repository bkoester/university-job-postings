# University postings: findings and crawl outage, 1 December 2026

Source: `postings_findings.py`, run against the scraper's database on 2026-12-01, once per section. The
output is beside this file. The eleven universities are labelled School A to School K.

## 1. The crawl is failing for seven schools

The vendor behind nine of the eleven schools answers the scraper with HTTP 429. It is not a rate limit: the
response is a bot challenge, served to the scraper's HTTP client on its first request.

| School | Last good crawl | Status on 1 Dec |
| --- | --- | --- |
| School G, School C, School I, School F, School A, School K | 15 Nov | failing every day |
| School J | 18 Nov | failing every day |
| School B | 15 Nov, then 1 Dec | partial: 16 of 37 new postings refused |
| School E, School D, School H | 1 Dec | fine |

- The run logs each failure and exits non-zero. Nothing alerts on it.
- Tried on 1 December: the nine crawls in sequence, a pause between requests, a long wait on
  429. It changed nothing. A plain curl request from the same machine is let through; the scraper's client is
  challenged.
- Closings that happened during the gap will all be dated to the last good crawl day once crawls resume.
  School B already shows it: 72 closings landed on 15 November.

**To decide:** ask the vendor or the schools for access, find an official feed, or drop those schools. Add an
alert on a failed run either way.

## 2. Postings opened, closed and open each week

25 full weeks, 18 May to 8 November 2026. Weekly average, lowest and highest week in brackets.

| School | Opened / week | Closed / week | Open 17 May | Open 8 Nov | Change |
| --- | --- | --- | --- | --- | --- |
| School E | 240 (174 to 389) | 227 (147 to 294) | 512 | 852 | +66% |
| School G | 159 (103 to 210) | 156 (133 to 211) | 933 | 1,028 | +10% |
| School C | 99 (72 to 153) | 93 (62 to 131) | 1,681 | 1,826 | +9% |
| School I | 81 (46 to 101) | 84 (58 to 153) | 751 | 695 | -7% |
| School A | 66 (37 to 92) | 59 (40 to 84) | 493 | 655 | +33% |
| School D | 42 (24 to 76) | 40 (25 to 60) | 422 | 484 | +15% |
| School K | 39 (29 to 61) | 37 (23 to 53) | 75 | 122 | +63% |
| School J | 23 (11 to 43) | 22 (7 to 36) | 83 | 113 | +36% |
| School H | 20 (11 to 32) | 18 (10 to 38) | 74 | 108 | +46% |
| School F | 20 (3 to 32) | 17 (7 to 29) | 262 | 313 | +19% |
| School B | 17 (6 to 33) | 15 (5 to 32) | 41 | 81 | +98% |
| All eleven | 806 | 768 | 5,327 | 6,277 | +18% |

- School E keeps about three weeks of openings on its board; School C about seventeen.
- Ten of eleven had more open in November than in May. One stretch cannot tell a season from a trend.
- The script's arithmetic checks out: open at start + opened - closed = open at end, for every school.

## 3. AI and data science postings

26,937 postings with a description, at ten schools. "Main duty" = the term is in the title, or three or more
separate sentences of the description use it.

| School | Postings | Mention AI | AI main duty | AI in title | Mention DS | DS main duty | DS in title |
| --- | --- | --- | --- | --- | --- | --- | --- |
| School F | 806 | 95 (11.8%) | 41 (5.1%) | 13 | 41 (5.1%) | 14 (1.7%) | 7 |
| School A | 2,245 | 189 (8.4%) | 79 (3.5%) | 18 | 134 (6.0%) | 39 (1.7%) | 14 |
| School C | 4,481 | 363 (8.1%) | 131 (2.9%) | 65 | 164 (3.7%) | 41 (0.9%) | 17 |
| School H | 628 | 48 (7.6%) | 12 (1.9%) | 5 | 21 (3.3%) | 2 (0.3%) | 1 |
| School K | 1,115 | 55 (4.9%) | 20 (1.8%) | 2 | 27 (2.4%) | 6 (0.5%) | 0 |
| School J | 694 | 33 (4.8%) | 9 (1.3%) | 6 | 13 (1.9%) | 2 (0.3%) | 0 |
| School E | 7,855 | 330 (4.2%) | 112 (1.4%) | 18 | 175 (2.2%) | 49 (0.6%) | 17 |
| School B | 527 | 22 (4.2%) | 3 (0.6%) | 1 | 9 (1.7%) | 4 (0.8%) | 0 |
| School G | 5,522 | 195 (3.5%) | 65 (1.2%) | 23 | 75 (1.4%) | 14 (0.3%) | 5 |
| School I | 3,064 | 90 (2.9%) | 24 (0.8%) | 1 | 41 (1.3%) | 12 (0.4%) | 6 |
| All ten | 26,937 | 1,420 (5.3%) | 496 (1.8%) | 152 | 700 (2.6%) | 183 (0.7%) | 67 |

- Share mentioning AI by month first seen, May to October: 5.4, 4.1, 4.9, 5.6, 5.3, 6.7%. No trend yet.
- Data science by month: 2.3, 2.3, 2.4, 3.1, 2.4, 3.0%. Flat.
- Overlap: 365 of the 700 data science mentions also mention AI; 74 of the 183 data science jobs are also
  counted as AI jobs.

## 4. How far to trust it

- **School D is missing from section 3.** Its extractor stores no description text (0 of 1,619 postings). That
  is also why its pay coverage reads 0%.
- **Boilerplate.** The rule (a sentence repeated across max(15, 3%) of a school's postings) caught one
  sentence: a research unit's paragraph about itself on 27 School F postings, 12 of which mention AI nowhere
  else. At the large schools 3% is 130 to 240 postings, so smaller stock sentences still count; one AI-use
  policy line is on 28 School E postings. At a cutoff of five repeats the mention counts fall by at most 13%
  (School G 195 to 169, School A 189 to 168, School E 330 to 312) and main-duty counts barely move.
- **"Main duty" over-counts a little.** It also catches support jobs inside an AI or data science unit (an
  adviser, a student-services director). The title column is the strict floor.
- **Data science mentions are weak.** Most are a degree list ("computer science, data science or a related
  field") or a department's name. Read the main-duty column.
- **Term matching holds up** on a sample of sentences. Rare misses: "AI" as artificial insemination in a
  dairy posting, "NLP" as a course platform.

## 5. More comparisons between schools

All on the analysis set, 12 May to 15 November 2026 (26,804 postings on this run). Counts are in `analysis-set/findings_compare.json`.

### Pay stated, all postings in the set

Every posting listed in the window, not only those open on the last day. The three schools in states that require pay in postings stay on top.

| School | Postings | With pay | Share |
| --- | --- | --- | --- |
| School I | 2,955 | 2,743 | 93% |
| School B | 501 | 448 | 89% |
| School F | 782 | 675 | 86% |
| School E | 6,852 | 3,688 | 54% |
| School C | 4,295 | 1,413 | 33% |
| School K | 1,109 | 214 | 19% |
| School G | 5,242 | 887 | 17% |
| School A | 2,245 | 356 | 16% |
| School J | 684 | 36 | 5% |
| School H | 601 | 5 | 1% |
| School D | 1,538 | 0 | n/a |

- School D has no description text stored, so its share is unknown, not zero.

### How long postings stay up, counting the ones still open

Postings first seen from 13 May to 17 August, so each could be followed for at least 90 days. This replaces the closed-only median, which understated the slow schools.

| School | Postings | Median days | Still up at 30 days | At 60 days | At 90 days |
| --- | --- | --- | --- | --- | --- |
| School C | 1,463 | 50 | 65% | 46% | 33% |
| School F | 237 | 47 | 60% | 43% | 28% |
| School D | 536 | 40 | 65% | 32% | 18% |
| School I | 1,166 | 31 | 52% | 28% | 16% |
| School A | 792 | 28 | 48% | 27% | 18% |
| School G | 2,270 | 13 | 29% | 15% | 10% |
| School J | 271 | 14 | 20% | 9% | 7% |
| School H | 268 | 12 | 15% | 7% | 6% |
| School E | 3,067 | 11 | 13% | 4% | 2% |
| School K | 518 | 9 | 8% | 3% | 2% |
| School B | 197 | 14 | 7% | 2% | 2% |

- The gap is far wider than the closed-only medians showed: School C's median is 50 days, not 26, and a third of its postings are still up after three months. At School E, School K and School B almost nothing is.
- Long-running postings are often standing pools (adjuncts, part-time assistants), not single vacancies.

### Job mix by title

Each title is put in the first family whose keywords it matches. The rules are crude, and 7% of titles match none.

| School | Admin & professional | Clinical & health | Research | Faculty & teaching | Student or temp | Facilities & services | IT & data | Athletics | Other |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| School E | 18% | 32% | 12% | 9% | 12% | 6% | 2% | 1% | 8% |
| School G | 22% | 29% | 18% | 14% | 5% | 4% | 2% | 1% | 7% |
| School C | 26% | 2% | 28% | 17% | 9% | 5% | 3% | 4% | 7% |
| School I | 23% | 48% | 12% | 0% | 2% | 2% | 1% | 1% | 9% |
| School A | 47% | 9% | 18% | 1% | 5% | 5% | 7% | 1% | 7% |
| School D | 34% | 4% | 8% | 18% | 19% | 8% | 3% | 1% | 4% |
| School K | 49% | 9% | 25% | 1% | 3% | 2% | 5% | 2% | 4% |
| School F | 39% | 2% | 10% | 24% | 4% | 8% | 6% | 3% | 3% |
| School J | 26% | 11% | 12% | 27% | 12% | 3% | 4% | 3% | 2% |
| School H | 32% | 4% | 20% | 14% | 7% | 11% | 5% | 2% | 5% |
| School B | 49% | 6% | 9% | 9% | 8% | 11% | 2% | 2% | 3% |
| All eleven | 27% | 21% | 17% | 11% | 8% | 5% | 3% | 1% | 7% |

- This compares what is on each job board, not all hiring. School I and School A and School K show almost no faculty postings, which means faculty searches run somewhere the scraper does not look.
- The schools with a medical centre on the same board are plain to see: clinical titles are 48% of School I's postings, 32% of School E's and 29% of School G's, against 2% at School C and School F.

### The same measures by job family, all schools together

Pay share is among postings with a description. Days and the 60-day share use the same cohort as above. Annual pay is the median midpoint after the clean-up described under pay levels.

| Job family | Postings | With pay | Median days up | Still up at 60 days | Median annual pay | Mention remote or hybrid | Mention a doctorate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Admin & professional | 7,203 | 51% | 16 | 14% | $66,500 | 23% | 6% |
| Clinical & health | 5,748 | 51% | 15 | 16% | $59,082 | 8% | 4% |
| Research | 4,425 | 30% | 15 | 22% | $71,000 | 14% | 37% |
| Faculty & teaching | 2,860 | 11% | 20 | 28% | $92,750 | 13% | 61% |
| Student or temp | 2,181 | 35% | 15 | 17% | $60,264 | 16% | 5% |
| Facilities & services | 1,365 | 60% | 13 | 19% | $45,604 | 5% | 0% |
| IT & data | 765 | 50% | 18 | 25% | $100,000 | 43% | 4% |
| Athletics | 394 | 28% | 14 | 17% | $69,117 | 6% | 2% |
| Other | 1,863 | 42% | 15 | 22% | $71,874 | 10% | 7% |

- Faculty postings state pay least often (11%) and stay up longest. IT and data postings mention remote or hybrid work far more than any other family (43%).

### Full time and part time

From the field each site publishes.

| School | Full time | Part time | Not stated |
| --- | --- | --- | --- |
| School E | 71% | 29% | 0% |
| School G | 81% | 19% | 0% |
| School C | 49% | 51% | 0% |
| School I | 83% | 17% | 0% |
| School A | 93% | 7% | 0% |
| School D | 0% | 0% | 100% |
| School K | 89% | 11% | 0% |
| School F | 89% | 6% | 6% |
| School J | 82% | 17% | 0% |
| School H | 88% | 12% | 0% |
| School B | 96% | 4% | 0% |

- School C's 51% part time stands out and has not been checked against the postings; it fits the long-running pools above. School D's extractor does not store the field.

### Postings opened by month

New postings first seen in each month. May starts on the 13th and November ends on the 15th, so read June to October.

| School | May (part) | Jun | Jul | Aug | Sep | Oct | Nov (part) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| School E | 545 | 952 | 1,025 | 1,051 | 979 | 1,226 | 584 |
| School G | 487 | 640 | 733 | 686 | 696 | 758 | 337 |
| School C | 305 | 380 | 555 | 433 | 445 | 395 | 152 |
| School I | 266 | 345 | 365 | 350 | 379 | 351 | 152 |
| School A | 142 | 238 | 285 | 267 | 317 | 362 | 136 |
| School D | 115 | 150 | 165 | 191 | 184 | 240 | 85 |
| School K | 92 | 154 | 200 | 142 | 168 | 173 | 103 |
| School F | 26 | 36 | 113 | 105 | 85 | 116 | 45 |
| School J | 45 | 80 | 72 | 126 | 126 | 115 | 55 |
| School H | 61 | 75 | 91 | 80 | 75 | 96 | 49 |
| School B | 35 | 56 | 74 | 59 | 82 | 89 | 64 |

- June is the lowest full month at ten of the eleven schools, and October the highest at seven. One June-to-October run is a hint of an academic-year rhythm, not proof.

### Remote and hybrid work, from the description text

Postings whose description mentions remote work or hybrid work, after the same boilerplate rule as the AI counts.

| School | Either | Remote | Hybrid |
| --- | --- | --- | --- |
| School A | 23% | 18% | 10% |
| School E | 21% | 12% | 15% |
| School C | 18% | 15% | 9% |
| School F | 14% | 11% | 4% |
| School I | 10% | 5% | 6% |
| School B | 9% | 6% | 7% |
| School K | 9% | 8% | 2% |
| School G | 7% | 5% | 3% |
| School J | 6% | 5% | 2% |
| School H | 6% | 3% | 3% |
| School D | n/a | n/a | n/a |

- Treat these as a floor. School E publishes a work-mode field, and it marks 2,141 of 6,775 postings (32%) as hybrid or remote; the text search finds only 54% of those. It also flags 6% of the postings the field calls on-site.
- A mention can also be a refusal ("this position is not eligible for remote work"); the search does not tell them apart.

### Degrees mentioned

Share of descriptions that mention each level anywhere, required or preferred. A posting can count in several columns.

| School | High school | Bachelor's | Master's | Doctorate |
| --- | --- | --- | --- | --- |
| School E | 30% | 34% | 14% | 13% |
| School G | 20% | 38% | 20% | 19% |
| School C | 8% | 26% | 15% | 20% |
| School I | 44% | 46% | 17% | 8% |
| School A | 28% | 66% | 30% | 13% |
| School D | n/a | n/a | n/a | n/a |
| School K | 19% | 69% | 26% | 21% |
| School F | 12% | 55% | 27% | 31% |
| School J | 21% | 48% | 20% | 16% |
| School H | 17% | 47% | 15% | 28% |
| School B | 23% | 56% | 36% | 16% |

- The differences follow the job mix: School F, School H and School K lean to research and faculty and mention doctorates most; School I's clinical and service postings mention a high-school diploma most.

### Titles that come back

Of postings that closed by 16 October, the share whose exact title was posted again at the same school within 30 days. The second pair of columns keeps only titles used at most three times at that school, which removes generic titles that recur by chance.

| School | Closed postings | Title came back | Closed, distinctive title | Came back |
| --- | --- | --- | --- | --- |
| School F | 236 | 18% | 185 | 6% |
| School G | 2,900 | 25% | 2,115 | 6% |
| School E | 4,542 | 39% | 2,495 | 6% |
| School A | 961 | 13% | 841 | 6% |
| School H | 354 | 14% | 299 | 6% |
| School J | 405 | 12% | 354 | 6% |
| School K | 765 | 34% | 472 | 4% |
| School C | 1,265 | 11% | 1,103 | 4% |
| School D | 594 | 18% | 478 | 4% |
| School I | 1,305 | 11% | 1,115 | 4% |
| School B | 291 | 8% | 261 | 3% |

- With distinctive titles the rate is 3 to 6% everywhere. No school stands out, so this is not a useful way to tell them apart. The all-titles rate mostly measures how generic a school's titles are.

### Pay levels, after a rough clean-up

Median midpoint of the stated range. Clean-up applied here, not in the scraper: School B's figures are monthly and are multiplied by twelve; annual figures under $15,000 or over $1,000,000 and hourly figures outside $7 to $200 are dropped. Medians from fewer than five postings are not shown.

| School | Median annual | Postings | Median hourly | Postings |
| --- | --- | --- | --- | --- |
| School I | $107,918 | 762 | $34.40 | 1,244 |
| School F | $78,160 | 622 | $35.50 | 24 |
| School A | $74,000 | 326 | $23.60 | 16 |
| School G | $67,950 | 371 | $21.20 | 505 |
| School C | $66,252 | 1,311 | $15.00 | 98 |
| School H | n/a | 3 | n/a | 1 |
| School B | $60,867 | 386 | n/a | 1 |
| School J | $57,500 | 22 | $22.50 | 7 |
| School K | $55,844 | 153 | $21.60 | 43 |
| School E | $55,775 | 3,243 | $17.50 | 437 |
| School D | n/a | 0 | n/a | 0 |

- Do not read this as which school pays more. Each median covers only the postings that state pay, which is 93% of School I's and 16% of School A's, and the job mix differs. The by-family table above is the fairer view.

### Not yet trusted

- Between two runs an hour apart, 20 postings dropped out of the set (26,824 to 26,804) after the afternoon test crawl. The likely cause is a reopened posting being given a new first-seen date; it needs checking in the scraper, and a frozen copy of the database would stop the set drifting.
