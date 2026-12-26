# Study Q: rules

*Fixed before the first draft, by a Git tag on this file, the code, its tests and `study_q_lock.json`. Study Q is an exploratory addition to Study 2 of proposal 09. It changes no frozen file or test.*

*Revised on December 25, 2026, before any draft was written: the core grew from 150 to 300 columns, for precision, after the field test was dropped and freed the time. The measures, tests and pass marks did not change. The first version is tag `study-q-rules-2026-12`.*

## Question

When a model drafts a column from a writer's notes, does adding related articles from the same newspaper make the draft keep less of the writer's own local detail while the total amount of local detail holds up?

## Material

- **Core:** 300 columns from 2016 to 2021, 150 from UT Austin and 150 from Cornell, none used in Study 2, one per writer, spread over the years. Each has at least two of the writer's **own names**: listed local names in the notes or headline that appear in none of the passages shown in any arm.
- **Arms:** A, the notes. C, the notes and five related passages (three from the last 24 months and two older, found with the headline as in Study 2). D, the notes and five passages on other subjects.
- **D's passages** each match one in C on desk, on recent or older, and on local names and words as closely as the archive allows. They share no content word with the headline and are no more like the headline and notes than the median paragraph.
- **Models:** Qwen3 4B, Qwen3 8B and Gemma 3 4B. 2,700 drafts, one each. C and D use the same neutral sentence to introduce the passages.
- **Optional, last:** 60 other columns with fewer than two own names, arms A and C. They enter no test.

## Measures

- **Own names kept:** the share of the writer's own names that appear in the draft.
- **Count:** distinct listed local names per word, proposal 09's frozen measure.

Both are computed for each model over all core columns, then averaged over the three models with equal weight. Intervals come from 10,000 resamples of whole columns within each campus. Every draft counts, including any cut off by the length limit, and their number is reported.

## Main test

It passes only if both hold:

1. Own names kept fall from A to C, with the 95% interval below zero.
2. The count in C divided by the count in A has a 95% interval entirely above 0.95.

## Cause test

It is read only if the main test passes.

| Result | What the paper says |
|---|---|
| C minus D in own names kept has a 95% interval below zero | Related articles cost more |
| Otherwise, the 90% interval for C minus D is within 4 points of zero, and D minus A has a 95% interval below zero | Any added text does this |
| Anything else | The cause is open |

## Descriptive only

Each arm's count against the human column, the draft-to-human slope (leveling), each model and each campus. None of them can pass or fail anything.

## Running

- No result is computed until all 2,700 core drafts exist. The status command shows counts and speed only.
- Drafts are written in blocks of ten columns, each with every arm and model. A stopped run continues where it left off.
- If the core cannot be finished, that is reported and no test is read.
- After the first draft, any change to the rules or code is reported with its reason, and results under the original rules are given first.
