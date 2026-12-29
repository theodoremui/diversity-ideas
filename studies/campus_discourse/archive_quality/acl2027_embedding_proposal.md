# When the archive changes the trend

*ACL 2027 main-track proposal · December 2026*

**Research question.** When do repeated website recommendations cause embedding and topic models to report a change in public discourse that comes from the archive itself, and can a method that works passage by passage recover the trend supported by the articles?

## How a website can change the apparent past

A newspaper keeps an opinion article online for years. The date above the article stays the same, while the “Read More” links at the bottom change. If a scraper saves the article and those recommendations in one text field, every word in that field inherits the article’s date. A story published in January 2025 can then appear in hundreds of records labeled 2019.

That becomes a research problem when we use the archive to ask how public discussion changed. Embeddings represent text as numbers so researchers can compare how similar documents are, and topic models group texts by recurring patterns. Both can register a repeated recommendation box. If hundreds of articles share the same box, part of their apparent similarity comes from the website. A change in which box appears can then look like a shift in what the authors wrote — even if the article text stays the same.

![A 2019 article sits above a recommendation box with 2025 stories. The scraper combines both into one record dated 2019.](images/embedding-scrape.svg)

## What happened at Princeton

I examined 2,627 distinct Princeton opinion records from 2016–2024 whose stored text contained at least 200 words. Of those, 2,580 ended with one of two recurring “Read More” blocks. Each block contained a recommendation for at least one story published in January 2025. A report about the appointment of a school superintendent appeared in 1,890 of those earlier records. The publisher’s pages establish the dates of the original opinion piece and the later stories. [2016 opinion article](https://www.dailyprincetonian.com/article/2016/01/sweating-in-december) · [January 2025 superintendent report](https://www.dailyprincetonian.com/article/2025/01/princeton-news-town-board-of-education-new-superintendent-public-schools-michael-lasusa) · [January 2025 opinion column](https://www.dailyprincetonian.com/article/2025/01/princeton-opinion-column-wellbeing-days-mental-health)

One version of the box appeared on 264 of 270 qualifying 2019 pages in the analysis sample. The 2024 pages had a much more even mix. I kept the 2,603 articles that still had at least 200 words after removing the two known blocks, then compared the same articles with and without the boxes. In a separate check, I kept the 2019 articles fixed and randomly attached the boxes in the proportions observed in the 2024 records. That alone raised the word-based dispersion score by 0.195 on average, about the size of the original measured increase from 2019 to 2024.

![Box A, Box B, and neither occur 264, 5, and 1 times in 2019. In 2024 the counts are 82, 126, and 1.](images/embedding-block-mix.svg)

The word-based measure went from an apparent **increase** in diversity to a **decrease** once the blocks were removed. MiniLM, a neural embedding model, showed a decline in both versions, with a larger decline after removal. Here “diversity” means the average distance between article representations within a year. These figures describe how the measures responded to the text supplied to them. Establishing how varied the students’ arguments were would require checking their arguments directly.

![Two panels show measured article distances in 2019 and 2024. The word-based measure rises with the boxes and falls after removal. MiniLM falls in both versions, more after removal.](images/embedding-pilot.svg)

There is also a reason to test this beyond Princeton. The newer archive lets us compare legacy and newer extracts of the same article. In an exploratory analysis of Cornell, Dartmouth, and Penn, I found 4,546 linked pairs with matching publication years and substantial text overlap. Across three topic-model settings, 6.6–8.4% of the 1,818 held-out articles changed their top topic when I switched from the newer text to the older extract. Those pairs can differ in several ways, so the result measures sensitivity to the version of the text. The Princeton experiment isolates the effect of removing the two specific boxes.

## How the study would work

### Establish a reference for the article text

Use the matched extracts to find differences cheaply, then check a stratified sample against the publisher’s page or an archived capture. For each disputed passage, two readers independently mark whether it belongs to the article, is clearly a website addition, or needs more evidence. A quotation or a link that an author put inside the article belongs with the text. A related-story card added below it can be removed. If the page was edited after publication and the earlier text cannot be recovered, record that uncertainty and exclude the case from the main comparison.

The unit of evaluation is the article. Where the same page capture is available to several extractors, give them that identical input. Where only the flat legacy text remains, evaluate it in a separate comparison. This keeps a difference between two captures from being credited to the choice of extractor.

### Test a passage-level method against standard cleaning

Work paragraph by paragraph, using HTML boundaries where available. Flag blocks that recur across otherwise unrelated pages from the same publication, especially near a recommendation heading or a run of links. Use a passage embedding to find similar versions whose wording or links changed slightly. Treat a dated recommendation published after the article as extra evidence when both dates can be checked. Require corroboration before dropping a passage, and leave uncertain cases in place while reporting how the estimates change if they are excluded.

Compare the method with an ordinary article extractor, whole-article deduplication, and a simpler passage filter based on exact repetition. Run the same word-based and neural models on each output, using a fixed topic model within each comparison so that a change in topic assignments has a clear interpretation. If the simpler filter performs as well on held-out publications, the results should say so.

![A page is split into passages. The method checks where each passage appears and whether it recurs on other pages, then keeps article passages, removes confirmed website text, and flags uncertain cases.](images/embedding-passage-flow.svg)

### Check that real shifts survive

Set Princeton aside as the discovery case and choose the test publications before looking at their trend results. Use two complementary tests. In the first, compare each method’s estimates against the independently checked article text on those publications. In the second, add real recommendation blocks to the same checked articles in different proportions. Since the underlying text stays fixed in the second test, any change in the resulting trend comes from the added material.

Also include a real shift against which to test the cleaning method. One candidate is the spring 2020 debate about emergency grading, which students covered across several newspapers. Readers would verify which articles discuss grading, and the evaluation would check whether the share of articles on that topic still rises in the relevant months after cleaning. Other candidate topics and time windows should be chosen from an independent sample or checked against dated events before comparing the methods.

The main outcomes should be error in topic share and error in the size of a measured change in article similarity. A reversal or shift in the apparent peak month is worth reporting when the reference data support a clear direction or peak. Report how much original article text each method mistakenly removes, and show results by publication so a large number of copies from one site cannot stand in for replication across sites.

![The evaluation compares unaltered articles with versions containing copied recommendations, and separately checks that a documented change in real coverage survives cleaning.](images/embedding-study-design.svg)

## What would make this an ACL paper

Previous work has shown that related-content modules can leak future information into retrospective forecasts and that duplicated text can alter semantic models. This study asks what happens when repeated fragments inside otherwise different documents change an aggregate finding about language use. It would give researchers a way to evaluate a historical trend against checked source text and to measure how much of the result depends on what the scraper kept. The matched archive makes this comparison possible without changing the authors, years, or articles being studied. [Temporal leakage in retrospective forecasting](https://aclanthology.org/2026.acl-short.65/) · [Effects of text duplication on semantic models](https://aclanthology.org/D17-1290/) · [Comparison of web content extraction methods](https://downloads.webis.de/publications/papers/bevendorff_2023c.pdf)

The first decision is whether the problem survives a good ordinary article extractor on a publication beyond Princeton. If it does, the next question is whether the passage method corrects a meaningful error there while preserving a genuine change in coverage. If the distortion is largely confined to the Princeton extracts or standard extraction already resolves it, the result belongs in the corpus documentation and the threshold for a main-track paper remains unmet.

For the January ARR cycle, I would spend the first two days on that replication and the baseline. Most of the work is matching records and checking passages. The pilot ran on CPU, and the proposed study uses existing encoders. Put any later time into the held-out test before expanding the number of models or topics. The natural area is Computational Social Science and Cultural Analytics, with the methodological contribution carrying the paper. [ACL 2027 main-track call](https://2027.aclweb.org/calls/main/) · [ARR dates](https://aclrollingreview.org/dates)
