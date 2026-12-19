# Which campuses to re-crawl and which to add (Dec 17, 2026)

This note decides which student newspapers to collect from 2010 to 2026 for the campus opinion analysis. It rests on three things: an inventory of what is already on disk, a check of each paper's terms of use, robots.txt and archive depth (about 60 papers, read on Dec 17, 2026, policy pages and at most two listing pages per site, no article bodies), and a literature sweep on campus AI rollouts, free-speech rankings, prior work and student-paper AI policies.

## 1. What we already have

The newest archive snapshot on the external drive (`/Volumes/TheodoreMui/opinions_2010_2026/0134305b...`) is the same snapshot the repo's `data/archive/opinions_2010_2026/current` points to. The other eleven snapshots on the drive are older copies. Nothing else on the drive holds newspaper text.

The repo's `data/` folder also holds legacy Parquet files from Jan 2026 with full article bodies:

| Paper | Legacy text, years | Notes |
|---|---|---|
| Brown | 2009 to 2024 (4,750) | Publisher now requires express permission for automated collection |
| Cornell | 2013 to 2024 (3,574) | Fills the archive's 2015 to 2019 hole (162 to 467 a year) |
| Dartmouth | 2000 to 2024 (12,062) | |
| Harvard | 2009 to 2024 (columns 3,591, editorials 2,055, op-eds 3,026) | Prior permission required to copy text |
| Princeton | 2000 to 2024 (10,291) | Express permission required |
| Penn | 2005 to 2024 (6,492) | |
| Yale | 2000 to 2024 (12,183); also 6,059 in the archive's `historical/` folder | Live site sits behind a Vercel bot challenge |
| Stanford | 2010 to 2024 (5,121) | Titles only, no bodies |

Placeholder files (empty) exist for the UC campuses, Oregon, Swarthmore and UT Austin.

Archive plus legacy, opinion pieces per year, 2016 to 2026 minimum: Cornell 241, UC Davis 187, UT Austin 185, Penn 166, Dartmouth 164, Oregon 107, UC Riverside 93, UCSB 55, Swarthmore 48, UCSD 40, UC Santa Cruz 16. Brown, Harvard, Princeton and Yale stop at 2024.

## 2. What makes a campus valuable for this analysis

1. **Permission.** The terms and robots.txt must not bar automated collection. A ban on AI training alone is acceptable, because the pipeline only runs frozen local models and never trains on the text.
2. **Volume and depth.** About 150 or more opinion pieces a year from 2016 to 2026, ideally from 2010, with a separate opinion section.
3. **Variety.** Region, public or private, selectivity, religious affiliation, campus politics.
4. **Timing of campus-wide AI access.** Campuses gave every student a licensed chatbot at very different times. That spread lets the study compare early, middle and late campuses instead of relying on one national before-and-after break. This is the strongest new design element we found.
5. **Contrast on campus climate.** FIRE's College Free Speech Rankings give a yearly outside measure (for example Chicago near the top, Penn and Columbia near the bottom), which can be set against measured opinion diversity.
6. **Paper AI policies.** Some papers banned AI-written op-eds on a known date (UCSD Guardian, Swarthmore Phoenix Oct 2025, Williams Record, UConn Mar 2026, Daily Californian Aug 2026, Stanford Daily 2025-26, Michigan Daily for staff). These dates are useful shocks.

Two findings from the literature make the multi-campus panel worth building. First, the Amherst Student audited its own opinion section in Apr 2026 with an AI detector and flagged 0 of 997 pieces before ChatGPT and 33 of 109 in 2025-26, with news sections flagged far less. Second, no public corpus of student newspaper text exists, and no peer-reviewed study has compared opinion pages across many campuses.

### Campus-wide AI access dates (students)

| Group | Campus and date |
|---|---|
| Early (2023 to 2024) | Michigan, U-M GPT, Aug 2023. UNC, Copilot, Feb 2024. Yale, Clarity, Aug 2024. Chicago, PhoenixAI, Sep 2024. Stanford, AI Playground, Oct 2024. Harvard FAS, ChatGPT Edu pilot, fall 2024 |
| Middle (2025) | NYU, Gemini, Feb 2025. Cal State campuses, ChatGPT Edu, Mar to Jun 2025 (SDSU Mar, SJSU Apr 18, Stanislaus Jun 1). Notre Dame, Gemini, Mar 2025. Duke, GPT-4o, Jun 2025. UCSD, TritonGPT, Jun 2025. Texas A&M, Aug 2025. Ohio State, Aug 2025. Arizona State, ChatGPT Edu, Oct 2025. Dartmouth, Claude, Dec 2025 |
| Late or none by mid 2026 | UT Austin, Jul 2026. Penn, PennChat portal, Jul 2026. CU system, Aug 2026. UC system (Davis, Riverside, Santa Barbara, San Diego, UCLA), ChatGPT Edu contract from Dec 2026. Cornell, early 2027 |

Two national events touch every campus at once and must be treated as confounders: free ChatGPT Plus for US college students (Mar 31 to May 31, 2025) and free Gemini for Education (Jun 30, 2025). Access is not use, so this design is a secondary analysis, not the headline.

## 3. Re-crawl list (papers already in the archive), 2010 to 2026

| Priority | Paper | Policy status | What to crawl | AI access group |
|---|---|---|---|---|
| 1 | **Cornell Daily Sun** | No terms page at all. The only AI wording is the SNworks robots.txt comment "no AI model training on our content". Analysis is not restricted. | Resume 3,273 pending URLs (2015 to 2019: 1,911, already covered by legacy text, so this re-fetch verifies it). Retry 10 failures. | Late (2027): a clean comparison campus |
| 2 | **UT Austin, Daily Texan** | Clear: no terms page, no AI rules | 1,485 pending (2010 to 2013: 1,037; 2014 to 2026: 448) | Late (Jul 2026) |
| 3 | **UC Davis, California Aggie** | Clear (reproduction on web or in print needs permission) | Discovery pass for about 294 legacy items never found (2016 to 2024). Note robots.txt disallows `/archives`. Retry 11 failures. | Late (UC, Dec 2026) |
| 4 | **Dartmouth** | Training-only robots ban, but its copyright notice forbids storing the material "in a retrieval system" without written permission | 1,273 pending (2010 to 2013) plus a discovery pass for about 274 legacy items (2017 to 2024). Ask the publisher for permission in parallel. | Middle (Dec 2025) |
| 5 | **Penn, Daily Pennsylvanian** | Training-only robots ban, but terms limit use to "personal, non-commercial" and forbid copying "to a server" without written consent | 3,364 pending (2016 to 2026: 526). Ask for permission in parallel. | Late (Jul 2026) |
| 6 | **Oregon, Daily Emerald** | Clear | 126 pending (2012 to 2013) plus about 62 legacy items (2022 to 2023). Retry 5 failures. | Late (Copilot only) |
| 7 | **UCSD Guardian** | Clear. Bans AI-written submissions, a useful policy shock | 1,002 pending (2016 to 2026: 337) | Middle (Jun 2025) |
| 8 | **UC Riverside, Highlander** | Clear | About 115 legacy items (2015 to 2018, 2022 to 2023). Retry 4 failures. | Late (UC) |
| 9 | **Swarthmore Phoenix** | Clear. Banned AI-written pieces in Oct 2025 | Retry 15 failures only. Counts are complete but small (48 to 88 a year after 2020). | Small-college case |
| 10 | **UC Santa Cruz, City on a Hill** | Clear | Retry 2 failures only. Too small for the main panel. | |

**All ten:** run a top-up from each paper's latest stored date (Nov 18 to Dec 14, 2026) through Dec 31, 2026, so that 2026 is a full year.

**Hold, do not re-crawl now:**

- **UCSB Daily Nexus.** The live site returned a Cloudflare 403, so its current terms could not be read. A search snippet of its legal page forbids reproduction without written permission. Its counts are complete for what it publishes, and its post-2020 drop is real.
- **Yale Daily News.** The site is behind a Vercel bot challenge, which should not be bypassed. We already hold 2010 to 2024 text. Yale is an early AI campus (Aug 2024), so it is worth asking the paper for 2025 and 2026 access.
- **Brown, Princeton, Harvard.** The publishers require permission. Legacy text for 2010 to 2024 sits in `data/`, but using it is a decision for you, given those policies. Harvard is an early AI campus, so a permission request is worthwhile.
- **Stanford.** Written permission required; we hold titles only.

## 4. Papers to add, ranked

All verdicts below come from reading each site's terms page and robots.txt on Dec 17, 2026. "Clear" means no clause against copying, automated access or AI use was found; copyright still applies.

### Wave 1: add now (ready for extraction by about Dec 21 if crawled quickly)

| Rank | Paper | Why it matters | Policy | Archive and volume | AI access group |
|---|---|---|---|---|---|
| 1 | **Michigan Daily** (michigandaily.com) | Earliest campus-wide rollout in the US, Midwest flagship | Training-only (robots blocks AI crawlers; no terms page) | From Jul 2015, about 4,800 opinion posts, about 20 to 35 a month | Early (Aug 2023) |
| 2 | **Daily Tar Heel, UNC** (dailytarheel.com) | Southern flagship public, early access, high volume | Training-only (Cloudflare content signal ai-train=no; no terms page) | From 2000, about 34 a month since 2015 | Early (Feb 2024) |
| 3 | **Daily Bruin, UCLA** (dailybruin.com) | Highest volume found; adds a large UC campus to the late group | Clear (no terms, robots sets no rules) | 14,228 opinion posts, about 40 a month; depth before 2016 not verified | Late (UC) |
| 4 | **Badger Herald, Wisconsin** (badgerherald.com) | Midwest public with no known campus rollout | Clear | From 2001, about 25 a month since 2011 | Not found (likely late) |
| 5 | **The Hoya, Georgetown** (thehoya.com) | Catholic, Jesuit, Washington DC | Clear (no terms page) | From 2001, about 4,400 items, about 20 a month | Opt-in Gemini |
| 6 | **The Reveille, LSU** (lsureveille.com) | Deep South public in a conservative state | Clear | From 2008, about 30 a month on average, about 12 now | Not found |

### Wave 2: add for the camera-ready or a follow-up

| Paper | Why | Policy | Archive and volume |
|---|---|---|---|
| **Chicago Maroon** (chicagomaroon.com) | FIRE rank 1 in 2027; early AI access (Sep 2024) | Clear (legal page allows non-commercial use of unaltered excerpts) | From 2001, about 4,500 items; only about 8 a month now |
| **Duke Chronicle** (dukechronicle.com) | Elite private in the South; AI access Jun 2025 | Training-only | From at least 2013, about 13 a month |
| **Washington Square News, NYU** (nyunews.com) | FIRE last place in 2027; AI access Feb 2025 | Clear | From 2012, about 24 a month |
| **Crimson White, Alabama** (thecrimsonwhite.com) | Deep South public | Clear (the university copyright page it links to returned 404) | From 2010, about 16 a month |
| **Oberlin Review** (oberlinreview.org) | Liberal arts, progressive | Clear | From Dec 2009, weekly, about 10 to 15 a month |
| **Daily Utah Chronicle** (dailyutahchronicle.com) | Mountain West public | Clear | From 2008, about 8 a month now |
| **Vanderbilt Hustler** (vanderbilthustler.com) | Elite private in the South | Clear | From 2016, about 11 a month |
| **UConn Daily Campus** (dailycampus.com) | Zero-tolerance AI policy from Mar 2026 | Clear, provisionally (three policy documents on SharePoint unread) | From 2015, about 4,250 items |
| **The Battalion, Texas A&M** (thebatt.com) | Conservative public, pairs with UT Austin; AI access Aug 2025 | Clear | Thin before 2020 (about 6 a month); about 16 a month now. Use from 2020 only |
| **Rice Thresher** (ricethresher.org) | Private in Texas | Training-only (the only terms page reached names a different paper) | From 2011, about 13 a month |
| **Cal State group**, pooled: State Hornet (statehornet.com), Long Beach Current (lbcurrent.com, the former Daily 49er), Daily Aztec (thedailyaztec.com), Mustang News (mustangnews.net) | Same system, ChatGPT Edu switched on campus by campus in 2025 | All clear | Each only about 4 to 8 a month, so usable only pooled. Daily Aztec shows a bot challenge after a few requests |
| **Williams Record** (williamsrecord.com) | Liberal arts; bans AI-assisted submissions | Clear | Weekly; true start date unverified |
| **Bowdoin Orient** (bowdoinorient.com) | Liberal arts | Clear | From Feb 2017 only |

### Not vetted yet but worth checking

- **The Amherst Student**: the paper's own Apr 2026 audit makes it a natural validation site.
- **HBCUs other than Howard and Morehouse**: none we checked has a usable archive (see below). Candidates to check next: the Famuan (FAMU), the Hampton Script, the A&T Register.

### Do not add

| Reason | Papers |
|---|---|
| Terms ban robots, spiders or data mining | Columbia Spectator, Daily Titan (Cal State Fullerton), Independent Florida Alligator, Red & Black (Georgia), Middlebury Campus |
| Terms forbid copying or allow only one transitory personal copy (permission needed) | Notre Dame Observer, Baylor Lariat, BC Heights, Daily Illini, Minnesota Daily, Indiana Daily Student, UMass Daily Collegian, Emory Wheel, Rutgers Daily Targum, Daily Californian |
| Archive too thin, dormant or broken | BYU Daily Universe (no opinion since Apr 2024), Howard Hilltop (stops Dec 2024, site errors), Morehouse Maroon Tiger (about 70 items since 2019), Ohio State Lantern (about 2 a month), MIT The Tech (about 1 a month), Spartan Daily (old domain now redirects to a gambling site; online archive starts Dec 2018) |
| Bot challenge; terms unreadable (do not bypass) | Daily Northwestern, Hillsdale Collegian, Yale Daily News, UCSB Daily Nexus |
| Undecided | Liberty Champion (no terms found; its opinion section mixes in news) |

## 5. Gaps that remain

- **HBCU.** No viable HBCU paper so far. If this matters for the paper, check the three candidates above or ask the Hilltop for its back archive.
- **Conservative religious campus.** Baylor needs permission and BYU is dormant. A permission request to the Baylor Lariat is the only quick route.
- **Strict readings.** Dartmouth and Penn terms, read strictly, require written permission for a stored corpus, even though neither mentions AI. Whether research use counts as fair use is a legal question. A short request email to each, sent now, removes the doubt.

## 6. Suggested order

1. Re-crawl the ten archive papers (Section 3), with the Dec 31 top-up last.
2. Crawl Wave 1: Michigan, UNC, UCLA, Wisconsin, Georgetown, LSU. That gives three early or opt-in campuses, three late ones, two Southern publics, a Catholic school and two Midwest publics.
3. Send permission requests to Penn, Dartmouth, Yale, Harvard and Baylor.
4. Crawl Wave 2 after the ARR submission.

## Sources

- AI access: calstate.edu/csu-system/news/Pages/CSU-AI-Powered-Initiative.aspx ; sdsu.edu/news/2025/03/sdsu-open-ai-chat-gpt-edu-rollout ; news.umich.edu/u-m-debuts-generative-ai-services-for-campus/ ; its.unc.edu/2024/02/22/expanded-access-to-copilot/ ; statepress.com/article/2025/09/chatgpt-free-asu-students-edu ; news.yale.edu/2024/08/28/yale-announces-150-million-support-leadership-ai ; news.stanford.edu/stories/2025/01/ai-playground-offers-a-safe-place-to-explore-and-experiment ; thedailytexan.com/2026/06/22/claude-chatgpt-now-free-for-ut-community/ ; statements.cornell.edu/2026/20261026-new-ai-tools.cfm ; ndsmcobserver.com/article/2025/04/notre-dame-gives-students-access-to-google-ai-tools-gemini-and-notebooklm ; news.osu.edu/ohio-state-google-announce-access-to-ai-tools-for-students-faculty-staff/
- FIRE rankings: fire.org/research-learn/2025-college-free-speech-rankings and the yearly report PDFs on fire.org
- Prior work: amherststudent.com/article/letter-to-the-editor-the-opinions-section-has-an-ai-problem/ ; mdpi.com/2078-2489/15/6/307 ; arxiv.org/abs/2508.06445 ; arxiv.org/abs/2510.18774 ; arxiv.org/abs/2502.09747
- Paper policies: the terms, about and policy pages and robots.txt files of each paper listed above, read Dec 17, 2026. Copies of the current papers' policy pages are in the session scratchpad (`policy/` and `vet/`).
