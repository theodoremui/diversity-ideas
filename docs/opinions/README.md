# Campus opinion coverage, 2010–2026

[Open the interactive heatmap](coverage.html) locally. Switch between accepted
articles, new URLs, legacy rows, unmatched rows, historical-only copies and
unresolved dated URLs. Each measure has its own scale. Select a cell or use
the arrow keys to inspect all 12 months. The [annual counts](coverage.csv), [monthly checks](monthly.csv),
[quality statistics](quality.csv), [audit counts](audit.csv) and [coverage limitations](limitations.csv) contain
aggregate results only. The [collection guide](../../src/ingest/opinions/README.md)
describes how to reproduce them. The research archive and comparison tables are private.

## Reading the counts

* An accepted record has a title, prose, publication evidence and a source fingerprint.
  Canonical aliases share one record. Exact or closely related texts at distinct
  addresses are retained and grouped for analysis. The duplicate check compares
  five-word sequences using Jaccard similarity of at least 0.75 after candidate selection.
* Published captions, cartoonist disclaimers, gallery codes, poll graphics, audio
  descriptions and video question menus can appear in opinion indexes. The
  archive excludes these when the page contains no written piece. A transcript
  or a written argument accompanying a player can qualify. The private URL
  table records the reason for each exclusion. A broken attachment with no
  identifiable format remains a gap.
  Penn's older opinion pages can pair a drawing with a short, unstyled
  contributor biography. The biography must match the name in the headline
  and any printed byline. A missing byline requires an explicit art label.
  A video introduction with only links to earlier columns or episodes
  also falls outside the written collection.
* Within an article, `repeated_source_block` marks a passage kept once after
  checking a duplicate against its framing. Examples include a response
  repeated with its heading, two copies fused at the author biography, or
  consecutive identical blocks of three or more complete Oregon paragraphs
  totaling at least 100 words. A single long quotation can be intentional.
  The `long_repeated_passage` flag retains the text for review when a paragraph
  of at least 80 words repeats or distinct repeated paragraphs of at least
  40 words total 100 or more. These checks are separate from grouping similar
  articles across URLs.
* Separate publisher notes retain credits, disclaimers and republication notices.
  The genre accounts for explicit satire notices in the Nexus's Morning Stack
  and the Emerald's Shallot series. A Cornell editorial credit that names
  the editors responsible for writing the statement together supports
  editorial board authorship even when posted under a department account.
  Some older UC Davis articles contain production labels. The collector
  preserves those lines as notes and uses a matching headline to recover
  a deck or byline. A second copy of a draft is removed only after
  comparing the complete paragraphs and checking the surrounding credits.
  For example, Swarthmore pieces identified as coming from The Daily Gazette
  carry a syndication flag. The author list can include names explicitly
  supplied in a publisher note. Such records retain a missing byline when
  no actual byline is printed. Class years earlier than the publication year
  cannot establish student status.
* Some migrated articles retain a generic publishing account in the byline.
  The authors field can preserve a different list of signatories when the
  article explicitly names them. Swarthmore class years qualify as student
  evidence only for these signed letters, with at least two names and class years
  spanning the publication year through five years later. Staff titles alone do
  not establish enrollment. An unknown author type can still have a known name.
  For Penn group letters, the full signature list must match any stated
  count. A separate faculty roster must associate every name with a printed
  academic role. On Dartmouth letters, a series of class-year signatures
  can be confirmed by the same names in the closing biography. A surname
  alone does not identify an individual.
  Texas Firing Lines compilations keep their published groupings.
  `partial_signature_list` identifies records that mix signed contributions
  and unattributed comments. A historical selection published again in 2016
  is flagged for possible syndication with the date of the republication.
  Older California Aggie columns sometimes print a name only in a closing
  message. A lone emphasized name corroborated by the contact line or a named
  sign-off can supply an author, with a review flag. No name is built from an
  email address. A personal message stays in the body.
* The archive checks source order before normalizing text. Some Daily Gazette
  reprints contain accented characters or punctuation decoded twice. Only
  reversible character sequences are corrected. The `repaired_encoding` flag
  marks these records. An `encoding` flag indicates damage that may remain.
  In Cornell and Riverside articles, a standalone quotation can be part of
  the argument. The parser keeps qualifying quotes in place if the same text
  appears only once in the article. The `unique_pullquote` flag identifies them.
* The baseline contains 60,011 in-range rows across all 16 papers, including eight
  staged Git LFS objects. It has 38,278 dates recorded on the first of the month.
  Old day values serve only as comparison data. Missing rows include changed
  addresses and non-article links. Newly discovered addresses can include migrations.
  Davis moved dated paths and removed some quotation marks. Twenty-one legacy
  addresses were matched by date and text. One matched the second of two
  different letters with the same title and date. The private records preserve original addresses
  and comparison results. Confirmed matches do not count as new articles.
* The Aggie's [Humor](https://theaggie.org/category/humor) and
  [Dear Aggie](https://theaggie.org/category/advice-column) indexes supplement
  the main feed. The [2020 Senior Issue](https://theaggie.org/senior-issue-2020)
  links to three essays. Its separate [column index](https://theaggie.org/category/senior2020)
  confirms 15, including all three. For legacy links the archive also recognizes
  the paper's own dated Senior Issue notice if the year agrees with the URL.
  Separate notes preserve the notice and a flag records this evidence.
* A section with no pagination controls can be checked against a category
  record linked by the publisher. The name, identifier, URL and total must
  match the previously recorded set of distinct article links. This confirms
  five small listings at Swarthmore, UC San Diego and UT Austin. Two Santa
  Barbara sections also appear in its broader opinion index. Their category
  totals remain unconfirmed after an access challenge. Davis's advice page
  also lacks an independent total.
* A populated month can still have gaps. A zero requires separate evidence before
  it is marked verified empty. A publisher API confirmation requires a complete
  category index, independent discovery, no conflicting inventory evidence
  and a dated query returning both an empty list and an explicit zero total.
  A library record for a print issue leaves the month incomplete even after a
  zero result online, pending a separate check of the print run.
  Independent discovery uses the section listing or the Riverside post sitemaps
  when the section server returns HTTP 500. A month in progress remains open. Historical-only
  records are older local copies without a current publisher check. They are
  shown on their own heatmap layer and omitted from current counts. Failure totals include articles held back for access
  reasons and separate counters identify actual extraction failures.
* For Oregon, UC San Diego and UT Austin, the collector also checks the
  publisher's post sitemaps. A matching phrase in the address or tags is a
  lead. Acceptance still requires evidence on the page. Oregon uses numeric
  addresses across decades, so the collector checks the public WordPress
  publication date against both the post ID and the exact link before skipping
  older material. An omitted entry still gets a page check. Sitemap modification
  dates are used only to detect changes.
* Each accepted paragraph is checked against the page during HTML extraction. The
  audit checks stored hashes, structure, dates and flags. Validation replays the
  publication date and its source using the original evidence. A visible dateline
  takes priority over a conflicting timestamp. For Cornell, Dartmouth and Penn stories
  without a full date, the collector checks the date on the exact story card.
  It retains the listing URL and falls back to the month if the cards disagree.
  Penn can display relative times on both the article and the section page.
  In this case the collector checks for one exact headline and address in the
  dated search results. The printed time must agree with the creation timestamp
  to the minute, and the UTC and Philadelphia calendar dates must coincide.
  A creation or modification date by itself never supplies the publication day.
  Greater precision is used only when it agrees with the higher-priority source.
  The audit ranks article IDs using
  the fixed seed in the manifest and selects up to three per populated institution-year,
  plus every flagged record. This is an automated audit. The private audit table
  preserves source links and issues that merit human review.
* The quality report flags large changes from the longest matching historical
  record. A shorter record must lose over 25% and at least 750 characters, even
  after adding back its subtitle and publisher notes. A longer article must
  gain over 50% and at least 1,000 characters. Growth can indicate successful
  recovery of a previously truncated text. The thresholds are review criteria,
  and length alone never excludes a story.

## Historical date checks

The [date comparison](inventory_dates.csv) covers the existing inventory.
It reports how often a recorded first of the month agrees with an independent
source, differs from it or remains unresolved. In the private
`metadata/legacy.parquet`, the original year, month and day are unchanged.
The `file` and one-based `ordinal` locate the row in the original Parquet.

The check uses a dated article permalink or a printed timestamp in a
recognizable Dartmouth, Penn or Princeton header in the existing file.
It ignores updates and dates mentioned in the prose. `permalink_date` and
`header_date` record the evidence. Where available, `header_section` preserves
the local header label, which can include cartoons. A day is supported only
when year and month agree across the available sources. A conflict reduces
`supported_date` to the common precision or leaves it empty. Non-article
URLs are counted separately. The `date_comparison` field records the outcome.
These checks cover calendar evidence alone. They do not establish whether a
historical record is an opinion article, whether its text is complete or
whether it can be reproduced.

The [publisher date comparison](source_dates.csv) matches historical rows
to accepted articles by institution and normalized URL. A link to multiple
distinct articles is ambiguous and supplies no date. The private legacy
table records the unique match in `article_id`. Each old row counts once,
including repeated links in the old files.

* `confirmed_first` and `changed_first` compare the complete recorded date
  against the matched publisher date. Rows without two complete dates go
  into `unresolved_first` when the recorded day was the first. These counts
  change as new matches arrive.
* `other_date_changes` counts differences when the recorded day was another
  day of the month.
* `compared_evidence` counts rows with day-level dates on both the accepted
  article and the independent historical calendar check. `different_evidence`
  counts disagreements within this group. `publisher_one_day_earlier` measures
  a common discrepancy between an older permalink and a displayed dateline.
  A difference alone cannot identify the cause. Inspect `date_evidence`
  before using either day in a time-sensitive analysis.

## Access review in December 2026

The article files are private research material. [Cornell](https://www.cornellsun.com/robots.txt),
[Dartmouth](https://www.thedartmouth.com/robots.txt) and
[Penn](https://www.thedp.com/robots.txt) expressly prohibit AI model training
on their content. The snapshot manifest records these notices and the
applicable collection limits. An unlisted restriction does not grant reuse
rights. Penn also limits downloads to personal use.

| Paper | Source and finding |
| --- | --- |
| Brown | [Publisher terms](https://legacy.browndailyherald.com/page/terms) require permission for automated collection. The [Brown library](https://cds.lib.brown.edu/cds-project/brown-daily-herald-digital-archive) describes selected issues. The repository requested verification. Only the existing inventory was used. |
| Princeton | [Terms](https://www.dailyprincetonian.com/page/terms-and-conditions) require express permission for automated collection. The [university repository](https://papersofprinceton.princeton.edu/robots.txt) disallows this crawler. Only the existing inventory was used. |
| Harvard | The [permissions page](https://www.thecrimson.com/about/permissions/) limits copying. The collector uses [annual issue indexes](https://www.thecrimson.com/sitemap/) and section pages for URL metadata only. |
| Stanford | [Publication policy](https://stanforddaily.com/privacy-policy/) requires written permission for reproduction. Public opinion indexes and WordPress link, category and date fields were used. The [library guide](https://guides.library.stanford.edu/c.php?g=1311993&p=10285909) describes archives through 2014. The archive returned HTML for its robots file. The old short texts remain unresolved. |
| Yale | The publisher challenged the research client at its robots file. [Yale Library](https://library.yale.edu/news/dig-history-search-more-140-years-yale-daily-news-now-online) describes digitized issues. [Archive directives](https://ydnhistorical.library.yale.edu/robots.txt) disallow this crawler. |
| Penn | [Publisher terms](https://www.thedp.com/page/terms) limit downloads to personal use. Source rights notices are retained with the private records. The collector checks both columns in the main section grid and special issues labeled as opinion columns, including senior reflections. The older [letters](https://www.thedp.com/section/letters) and [senior farewell columns](https://www.thedp.com/section/senior-farewell-columns) have separate indexes. An index introducing other contributions is excluded from the article count. The [university listing](https://onlinebooks.library.upenn.edu/webbin/serial?id=dailypennsylvanian) describes complete issues through 2002. |
| Cornell | The [library guide](https://guides.library.cornell.edu/researchingcornell/news) reports incomplete access to older print issues. The digitized library archive predates this study and [disallows collection](https://cdsun.library.cornell.edu/robots.txt). The publisher’s [advanced archive search](https://www.cornellsun.com/search) supplies older article URLs with missing section tags. See the search checks below. |
| Dartmouth | The [Rauner Library guide](https://researchguides.dartmouth.edu/darthist/start) describes an index for the study period. The publisher is the full-text source. Its staff, guest and senior columns and Verbum Ultimums supplement the main index. Staff Columns also appears on Arts and Sports articles. Those need an explicit Opinion tag. The [publisher’s section guide](https://www.thedartmouth.com/page/join-us) places Through the Looking Glass in the Mirror magazine. Only pieces also filed as Opinion qualify. |
| Swarthmore | The [library guide](https://researchguides.swarthmore.edu/News/Phoenix) lists archived issues through 2011. The TriCollege repository requested interactive verification. The paper reused a board account for unrelated pieces. For uncategorized posts the collector checks headings, tags, signatures and explicit statements of authorship. The permalink and the text must agree for letters identified by their addresses. The Staff Editorial label and The Phoenix byline together identify board pieces. Empty months require a second check for uncategorized posts. The five-part photo diary preserves all 30 written entries in order. Fifteen addresses returning HTTP 404 have only local historical copies. |
| UC Davis | The [library catalog](https://library.ucdavis.edu/archives-and-special-collections/collection/california-aggie-web-archives/) lists 2010–13 web captures and explains how to request access. The [California Digital Newspaper Collection](https://cdnc.ucr.edu/robots.txt) disallows this research client. Opening paragraphs migrated into headshot captions are recovered when corroborated by the public page description. Senate endorsement text in a portrait caption must match the candidate named in the preceding heading and the photo label. For a humor photo essay, a sequence of caption jokes is retained when the introduction identifies the sequence and each image’s alternative text agrees with its caption. Image-only posts with disallowed media paths remain unresolved. |
| UC Riverside | [UCR Library](https://insideucr.ucr.edu/stories/2022/04/25/digitized-newspaper-archives-offer-record-ucr-history) describes a digitized run of The Highlander from 1954. [Calisphere](https://calisphere.org/collections/82/) returned HTTP 202 for its robots file. The publisher’s complete post supplied the 15 sections of a paginated 2017 election guide. Only two months have articles before January 2012. No earlier month is verified empty. When the section pages return HTTP 500, all [post sitemaps](https://www.highlandernews.org/sitemap_index.xml) must complete, every opinion category result must have a date, and a separate all-post category check must find no opinion or unclassified posts before a later month can be marked empty. |
| UC San Diego | The [library collection](https://library.ucsd.edu/dc/collection/bb4847930p) links its issue list through a [disallowed search path](https://library.ucsd.edu/robots.txt). The publisher’s own attachment index supplied a two-page letter from March 2020. In older Quick Takes posts, a single page may contain several signed arguments. The archive preserves their order and signatures together. For a faculty statement, the named signers are recorded individually. Signers identified only by their position remain in the signature block. Two May 2011 placeholders have no article prose in either the page or its public WordPress record. |
| Oregon | Migrated commentary found only in a caption requires a column label, a matching signature and at least 100 words. Shorter signed columns need 60–99 words of prose and at least three sentence endings. The length check excludes the signature. Brief pieces with at least two sentence endings need a separate review if they do not meet those thresholds. A stored hash ties the decision to the exact normalized caption at its original URL. Each recovered caption carries a review flag. An opening Opinion summary followed by a standalone dash divider is kept in the subtitle field. Credits in submission notes are retained separately from the published byline. The [letter archive](https://dailyemerald.com/category/letters-to-the-editor/) and [op-ed archive](https://dailyemerald.com/category/op-ed/) have independent category IDs. Explicit guest viewpoints retain their genre under Letters to the Editor. The [editor’s notes](https://dailyemerald.com/category/editors-note/) include a separate magazine, Ethos. Those items are excluded. A standalone note signed by the Daily Emerald editor-in-chief carries the flag `standalone_editor_note`. The [university catalog](https://oregonnews.uoregon.edu/lccn/2004260239/) lists a run through 2012. Its [last digitized issue](https://oregonnews.uoregon.edu/lccn/2004260239/2006-01-09/ed-1/) predates the study. |
| UC Santa Cruz | The [library guide](https://guides.library.ucsc.edu/ucsc-campus-history/articles) points to microfilm and the publisher. The opinion category begins in November 2012. The paper [accepts letters](https://cityonahillpress.com/submit-2/). Migrated letters require an explicit heading or a letter salutation and matching permalink. For articles before October 2013, a search for columns and editorials supplies candidates. The opening paragraphs must identify the piece as a column or editorial, or the paper must take an explicit position in its own name under its institutional byline. A shared publishing account alone cannot establish who wrote the article. Three pieces in Elections and Other Stories carry a verified editorial board byline. These classifications carry review flags. No zero before October 2013 is inferred from the category index. Later zero months require a second check for posts lacking categories. |
| UC Santa Barbara | The [library guide](https://www.library.ucsb.edu/special-collections/ucsb-daily-nexus-and-antecedent-newspapers) points to the publisher for recent issues. The digital library returned HTTP 403 for its robots file. The [print archive](https://dailynexus.com/archives) starts in 2015, leaving a 2014 print-only gap. The [publisher taxonomy](https://dailynexus.com/wp-json/wp/v2/categories?parent=1604) places Weather under Opinion. Spanish-language Opinión and Science Opinion have separate parent sections. The collector uses HTML and rendered WordPress posts after cross-checks. Two older comparisons have the flag `legacy_difference_unverified` because a later source review encountered an access challenge. |
| UT Austin | The [Daily Texan guide](https://guides.lib.utexas.edu/dailytexan/search) describes a collection through 2019. The repository returned HTTP 403 for its robots file. The publisher places [Firing Lines](https://thedailytexan.com/category/opinion/firing-lines/) in the Opinion section. These submissions are classified as reader letters, with open letters and explicitly headed guest pieces distinguished. The separate [30 Column](https://thedailytexan.com/category/30-column/) series contains farewell columns by departing staff. Those appearing only there retain the original section and the flag `standalone_farewell_column` for optional exclusion. One September 2018 page contains only a placeholder in the article and the public WordPress record. |

## Migrated categories and signatures

The University of Oregon describes the Emerald's [2012 publishing change](https://news.uoregon.edu/oq/the-oregon--daily--emerald).
The paper continued online and changed its print schedule. The publisher's
2013 post index has just 326 entries across desks, including 126 in the Ethos
magazine path. None carries the configured opinion categories. A second check
uses the [Wayback index](https://archive.org/help/wayback_api.php) and the
[archived letters desk](https://web.archive.org/web/20130404234301/http://dailyemerald.com/section/opinion/letters-to-the-editor/).
The contemporary site sometimes labeled the opinion URL “Community” and
mixed other desks into those pages. A Community card alone cannot establish
opinion status. In the older category layout, the heading, the card's
Opinion category and the requested subcategory must agree. These pages
include dedicated indexes for columns, editorials, letters and Shallot.
The Shallot category identifies satire. When a matched archived article
retains a specific desk, `archive_desk_check` records the comparison and
`archived_desks` in the evidence preserves the labels.
In the later layout the collector checks for an explicit genre, a match under
Letters or Opinion, or a column with the same post ID, headline and signed
surname. On matched Community pages the paper also identifies guest writers
in explicit credits. An institutional position requires an Emerald byline,
an “Our Stance” or election recommendation heading and corresponding
language in the article. The author type remains unknown unless the source
identifies the board. The collector compares a full publication date or
the visible weekday, month and day to the dated permalink. When a newer
edition has moved, a matching title and slug,
a date within one day and at least 85% shared five-word sequences in both
versions link the old URL to one article. When the slug has changed, the
same title and publication window must be accompanied by at least 50 words
matching in full and in order after case and punctuation normalization.
The archive retains the word sequence hash with the date evidence.
Category links in an embedded Related panel are removed only when the
panel contains no additional prose. Any conflicting migrated date
stays in the evidence alongside the verified earlier edition and a review flag.
If migration left only a house account, the credited name printed with the
archived dateline can supply the author. The original line is retained in
`date_evidence`, and `author_in_archived_byline` marks that source. This
rule leaves named authors and the current byline intact.
In the general Opinion section, the standardized genre becomes a column
when a headline begins with the bylined writer's surname and a colon.
This requires one named writer. Existing labels such as letters, op-eds
and satire take precedence. In Mailbag compilations posted by the house
account, a closing dash followed by a name and explicit student role can
identify the contributor. Compilations stay together as published.
The quality table counts an older Emerald timestamp pattern under
`fixed_import_time`. Both machine-readable publication fields show 22:00 UTC
on many pages through 2018. The flag alone leaves the date unchanged.
`archive_date_check` counts articles with a matched earlier publication date,
including those where both editions agree. An article can have both flags.
These selected captures leave gaps. Automated checks for empty months begin in
November 2014, when regular coverage resumes. The generic Archives category
alone cannot establish a post's subject.

The Emerald has separate categories for
[Columns](https://dailyemerald.com/category/columns/) and
[sports columns](https://dailyemerald.com/category/columns-sports/).
The latter category contained 189 posts. Six also had Opinion labels.
A seventh was a reader letter with a printed name and a writer biography.
The archive records its signature separately from the publishing account.
Other supporting evidence includes a named editor in the headline of a
newsroom letter and an explicit invitation to contribute to the next
installment of an established opinion series.

Some Oregon pages use a second article container after the opening paragraph.
Cornell imports can interleave paragraphs with untagged prose and inline links.
The Sun also prints some signatures in separate aligned blocks and occasional
author biographies in single-cell tables. The collector checks the signature
format or confirms the printed name before retaining those blocks. When a phrase
contains four or more adjacent words with distinct links and no intervening
spaces, it restores the spaces and records `separated_link_words`.
Some Texas manuscripts mix paragraph tags with styled blocks inside a quotation.
The collector joins these parts in document order. When restoring omitted
passages from saved pages, we checked the source hash and confirmed that each
previously extracted paragraph still appeared in sequence.

On Oregon pages a trailing line containing only a
masked contact address moves to publisher notes. A number of 2011 attachment
links now resolve to unrelated baseball photographs from 2022 or 2024.
Those pages remain unresolved unless the publisher identifies the work as
a cartoon without written commentary.

In 2011–2014 Emerald pages, paired `@@` markers contain copy edits or
source citations. The marked spans and standalone audio or gallery codes
are preserved in `publisher_notes` after checking the original paragraphs
against the source. Ambiguous boundaries remain in the body for review.
Exclude `publisher_notes` when analyzing authors' prose.

UC San Diego's [Editorials](https://ucsdguardian.org/category/editorials/) and
[Op-Ed](https://ucsdguardian.org/category/op-ed/) archives contain material
outside the main Opinion category. The collection also checks the separate
Community Statements, Letter from the Editor and Letters to the Editor indexes.
The older Editorials index includes some sports reports and film features.
Written pieces filed only under Editorials retain that label and carry
`standalone_editorials_category` so researchers can review or omit them.
Image-only campus calendars are excluded.
The publisher filed many early letters under News or Uncategorized. The collector
checks phrases in titles and text through the publisher's metadata search,
reviews the first eight months of 2010 across desks and checks the default
category in post ID order. A passing mention of an editor is insufficient.

The original category stays in `section`. A greeting and sign-off can identify a
letter. Several letters printed under one headline stay together, with the
signatures in reading order. The group is classified as students only if every
letter has a signature and all named signers have an explicit student role
or a qualifying class year. A mixed group retains an unknown author type.
A signed exchange with multiple writers
and an opinion editor qualifies as a roundtable. The named Quick Takes series
also qualifies with at least two signed contributions. Both receive
`signed_opinion_roundtable` when found outside the opinion index. The account
byline remains distinct from the signatures. Explicit guest notices can supply
names and student roles. Generic staff and guest credits alone cannot establish
student status. Unmarked commentary can still be missed.

Before July 2013, some Guardian articles begin with text that survives only
in the publisher's introductory field. For uncategorized articles, the collector
checks this field before downloading the article. If a letter starts there,
the article page must supply both the continuation and a signature. The
permalink, publication time and modification time must agree. The opening,
post ID, retrieval time and index checksum are preserved in private notes.
The [public post index](https://ucsdguardian.org/wp-json/wp/v2/posts) also
supplies missing introductory text for accepted articles after collection.
The checks ignore truncated previews, repeated text and media.
It keeps a narrative opening in the body (`publisher_excerpt_lead`), joins a
split sentence (`publisher_excerpt_split`) or saves a possible summary as
the subtitle (`publisher_excerpt_deck`). Placement is inferred. All three
decisions are flagged for review. The HTML hash stays in `source_hash`.
The post index is recorded in `source_archive` with its response hash and
the original HTML retrieval time in the introductory text notes.

For Swarthmore, the [Op-Ed](https://swarthmorephoenix.com/category/op-ed/)
and [Letters](https://swarthmorephoenix.com/category/review-2/letters/)
categories supplement the main opinion listings. The Voices and Columnists indexes
also contain features, news and reviews. A Voices item identified as an open
letter in its published headline keeps its original labels.

Expanding the category set invalidates earlier empty-month checks. The new
checks compare the complete category listings with the publisher's dated post
counts. A second all-post check looks for missing categories. WordPress category
1 is usually a catch-all. The Highlander identifies it as
[News](https://www.highlandernews.org/category/news/). The collector verifies
the published category identity before using it in a Riverside check.

## Oregon archive checks

The Emerald retains some stories under [archives](https://dailyemerald.com/category/archives/)
or Uncategorized, including two 2015 editorials. The collector checks those
public category records by ID, verifies the number of distinct addresses
against the published total and checks the page for each unclassified item.
Oregon's date-ordered archive repeated 38 entries where pages split groups
with the same timestamp. The collector uses descending post IDs for that
index and a separate check of the opinion categories. Those checks cover
the full date range even during incremental collection.
Title and phrase searches also find candidates on other desks. A post that
quotes an opinion writer, a job description, an advertisement or a separate
Ethos magazine piece does not qualify on that evidence.

Review flags identify a signed letter from the editor that discusses the
newsroom, an explicit board statement, a signed open letter or a piece
headed Commentary. A publisher statement of the board's position or a final
board signature supports board authorship even if an individual editor appears
in the byline. An editorial headline alone leaves the author type unknown.
The named Blrbs series also has an entry in the Opinion
index. A first-person column under the paper's generic account requires a
matching surname in the heading and the author's own full name in the text.
For a signed opinion blog post the writer must identify the Opinion staff
and the blog. Named signatures can add a second editor to the list of
authors. The printed byline stays unchanged. The archive retains social
media prompts and office contact lines in the publisher notes.

For letters under the Daily Emerald account, the entire closing block must
pair each signer with a printed role or affiliation. A separate endorsement
list does not establish authorship. Names stay in reading order, with
`repeated_signature` when a name appears under several roles. A student
classification requires explicit student roles for all signers.

The Oregon archive also has pieces missing their original desk labels.
The standalone heading “Letter:” must have a matching letter permalink and
at least 100 words. “This Week in Thumbs” must contain both of its recurring
subheadings. Weekend columns require either the printed name and opening
or the matching surname heading and recurring sign-off. Those patterns
also appear in the paper's Opinion index. In each case `section` retains
the original archive label. A desk account stays in the byline when the
page gives no personal credit.

## Guest pieces and author roles

The genre records the paper's label. For instance, a Guest Opinion responding
to a letter is a guest essay. A guest essay can also have a student author.
When biographies supply the evidence, each contributor must have a matching
student biography for the whole piece to receive the student label. A shared
surname alone cannot identify a contributor. Missing or mixed evidence leaves
the role unknown unless the paper supplies another applicable credit.

## Penn and Dartmouth search checks

The main Penn Opinion listing jumps from September 2011 to June 2009.
The collector queries individual months from January 2010 through September
2011. It also checks the separate [Opinion Columns](https://www.thedp.com/section/opinion-columns),
[Staff Editorials](https://www.thedp.com/section/staff-editorials) and
[Guest Opinion Columns](https://www.thedp.com/section/guest-opinion-columns)
indexes. The first 20 Opinion Columns links agreed at both page sizes, and
the first two 60-story pages contained 120 distinct links. The first 300
Columns links, 300 Guest Columns links and 20 Staff Editorials links also
matched in groups of 20 at both page sizes. Page layout can change the order
within each group. These four indexes now use the 60-story pager with checks
for truncation and changes in page size. In both dated searches
the collector checks the date bounds, result count, page controls and distinct
addresses in each month. A search with 1,000 results needs narrower dates
before it can be considered complete. Headlines with a vertical bar occur in
Penn sports coverage as well. Acceptance requires evidence from the article.
For an otherwise undated Penn letter, an exact title and URL plus independent
clock agreement can support a full day. The clock and headline hash stay
with the date evidence.

For Penn special editions containing several desks, the collector follows
article links in the Opinion group. The index is excluded from article
counts. The publisher [lists Voices of Penn as a newsletter](https://www.thedp.com/page/about).
The collector records dated newsletter redirects and their destinations
without following them outside the publisher domain. Any newsletter-only
content remains unverified. Standalone sketchbook panels with no prose
are excluded from written coverage.

The [Dartmouth search](https://www.thedartmouth.com/search) checks March
through December 2013 because the Opinion listings jump from March to October.
Some pages retain only a homepage label. In the existing 2012–14 Dartmouth
data, 801 of 839 records have both an Opinion header and a colon in the title.
For the 2013 gap, a surname heading matching a single byline is tagged
`signed_column`. A Verbum Ultimum needs the editorial board signature.
A Vox Clamantis letter needs a salutation to the editor. These inferences
carry review flags, and the original homepage label stays visible. Articles
from other desks and unmarked pieces can remain outside the collection.

## Print issue references

The [California Digital Library](https://help.oac.cdlib.org/support/solutions/articles/9000101639-calisphere-apis)
directs researchers to the [DPLA metadata export](https://pro.dp.la/developers/bulk-download).
Its December 2026 release lists 290 Highlander issues and 550 Guardian issues
within the study period. The library records include 32 Highlander issues in
each of 2010 and 2011. Their persistent identifiers lead back to Calisphere.
The Guardian records supply direct library references without querying its
restricted search. The [university's terms](https://www.ucsd.edu/about/terms-of-use.html)
limit copying from official sites. The archive keeps the references separately
from articles collected at the newspapers.

In the annual and monthly CSVs, `library_issue_records` groups references
by the displayed issue date. A blank means no issue index was imported for
that paper. A zero means the imported records have no issues for that period.
`library_date_conflicts` counts discrepancies with a supplied sorting date.
In the monthly CSV, `print_review_pending` identifies a zero online result
that still needs a check against known issues. The private
`metadata/notes.parquet` rows with category `library issue` keep the link,
catalog identifier, date evidence, release path and source record hash.
These dates do not determine article dates or count toward article totals.

For the Guardian, compare a newspaper page with its corresponding issue
when a web label is missing or inconsistent. The comparison looks for an
Opinion heading in the top tenth of the page and a unique matching headline.
The usual text check requires 30 shared seven-word sequences and at least
half of the distinct web sequences. For a title under 12 normalized
characters the headline cannot establish a match. The flag `print_text_only`
requires the same issue date, an uncategorized page, a large Opinion heading,
at least 200 sequences and 60% overlap. Every other page in the issue
must match less than a third as many sequences.
For an uncategorized article that continues on a later page, the opening
must have a prominent matching title of at least 20 normalized characters,
an Opinion heading of at least 30 points, and at least 30 sequences covering
20% of the web text. The later page must independently match at least half
of the web sequences. Two consecutive Opinion pages can split the article
more evenly. That case requires a prominent matching headline of at least
three words, the same publication day, the second page's running Opinion
header, and at least 100 sequences covering one third of the web article on
each page. The counts are never added. Both page numbers are retained for
records flagged `print_continuation`.
The issue and publication dates must agree except for a verified next-day
web posting. That case requires an uncategorized page, an independently
dated web address, a prominent title of at least 20 normalized characters,
a 30-point or larger Opinion heading, at least 100 matching sequences and
90% overlap with the web text. The flag `print_precedes_web_date` identifies
these articles. The archive keeps the publication date from the website.
Headline-only matches require a large Opinion heading, four words and
24 normalized letters or digits. A title that also matches in display type
of at least 14 points can qualify with three words and 20 letters or digits.
A competing web desk also requires a prominent
title in print. See `print_opinion_page` and `print_headline_only` in the
review flags. A heading alone does not establish board authorship.

The private `Guardian print placement` notes contain the issue link, file
hash, page number, heading measurements and match statistics. No library
PDF or text from a library issue is included. The newspaper supplies the
full text, including any separate opening that matches the article revision.
For example, a June 2010 voting guide labeled Lifestyle online appeared on
the print Opinion page. The original desk stays in `section`, and
`section_labels` preserves both. A print section without a matching web
article remains a gap. An issue with no machine-readable heading cannot
prove that a section was absent.

## Cornell search checks

The Sun’s regular Opinion index has sparse coverage before September 2015.
The collector also scans the dated search through that month. For each range,
it checks the paper’s result total, the active page number, the date bounds,
the number of entries, the last page and the distinct article addresses. The
search form and pager use different parameter names. Following the displayed
next link directly can return a blank form. The collector preserves the original
search fields and checks the pager against the expected offset. After a full
block of 60 entries, it uses the paper's 60-result pages to reduce requests.
The page number can then repeat at the new size. The URL records the size,
and the final check counts distinct articles against the published total.
[January through August 2015](https://www.cornellsun.com/search?a=1&s=&ti=&ts=2015-01-01&te=2015-09-01&au=&tg=&ty=article&o=date&dir=desc)
returned just 13 articles across all desks. Missing months remain unverified.

The search contains news as well as opinion. The collector records exclusions,
checks articles with missing excerpts directly, and uses only article pages
for text and publication evidence. A search timestamp can differ from the
dateline by a day. For items labeled Uncategorized, the parser looks for
explicit format headings, letters addressed to the editor, signed board
credits, a column schedule, a named columnist’s own description of the piece
or a closing credit directing readers to the opinion desk. An unmarked
commentary can still be missed. Review flags identify the evidence.
A named credit in a migrated story is stored separately from the displayed
publishing account. The archive retains the original section label.

When the byline is a publishing account, the archive looks for a signed
letter or a closing biography. The biography must identify a contributor
whose name matches the heading or appears with a contact or publication
notice in a recognized series. Named bylines take priority. A class year
alone does not establish enrollment. When the descriptions identify only
some coauthors as students, the group keeps an unknown author type and
a `mixed_author_roles` flag. Names are preserved as printed, including
pseudonyms. The archive does not try to identify people behind them.

Other evidence includes the paper’s own endorsement followed by offices
and candidates, a signed public editor column and recurring opinion headings
such as [KVETCH](https://www.cornellsun.com/article/2008/01/kvetch).
An introduction without any entries counts as a missing body. A signed
column with the same series schedule as
[a syndicated installment](https://www.cornellsun.com/article/2011/11/we-cant-wait-helping-manage-student-loan-debt)
gets a possible syndication flag. Version 1.3 stores a Cornell headline with
escaped formatting in `publisher_title` when rendering it changes `title`.
Both retain the words in a strikethrough. The `headline_strikethrough` flag
identifies cases where typography can change the meaning.

The collection does not download issues from [Issuu](https://issuu.com/legal/terms).

Keep the January 2027 incremental run and a fresh verified backup on the research
checklist. Publisher restrictions and site structure can change between runs.
