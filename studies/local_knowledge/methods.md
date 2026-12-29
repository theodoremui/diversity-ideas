# Methods

The [notebook](../../notebooks/local_knowledge/01_cornell_development.ipynb) studies Cornell news and opinion articles from 2016 through 2026. It inspects coverage, removes repeated and other non-article page material, and uses the remaining text to construct a local-name measure. A legacy extract is compared with matched archive articles as an extraction check.

## Local-name lists

spaCy and GLiNER identify candidate names in Cornell news and opinion. Names are normalized by removing titles, possessives, leading articles and punctuation. For each study year, Cornell news from a three-year window provides two lists, each based on a fixed half of the news articles. Each list uses a seeded sample of up to 780 articles.

A candidate is included when it appears in at least three sampled Cornell news articles and its article frequency is at least four times the smoothed frequency of the same phrase in other campuses' opinion articles from the corresponding years. The reference counts add 0.5 to the number of matching articles. Bare names such as Cornell, Ithaca and the Sun are excluded by default. The comparison uses opinion rather than news from other campuses, so it can confuse differences in genre with local distinctiveness.

## Article score and comparisons

The score is the share of kept sentences containing at least one recognized name from the list. Sentences under three words are excluded; an article needs at least three kept sentences for the primary score. A news article is scored using the list built from the other news half. Each opinion article is scored against both lists and the scores are averaged.

The notebook explores a semester-by-semester comparison of opinion with news and a comparison within columnists who wrote both before and after late 2022. It also examines topic mix, page-template changes, the legacy extract and AI-associated wording. These are development checks on the same campus used to choose the method, not independent tests.

See [limitations](limitations.md) before interpreting the scores or their trends.
