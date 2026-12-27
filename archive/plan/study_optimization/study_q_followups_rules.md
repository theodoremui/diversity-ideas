# Study Q: rules for the two follow-ups

*Written on December 25, 2026, while study Q's core was being drafted and before any of its results existed. They are secondary: neither can change whether the main test in [`study_q_rules.md`](study_q_rules.md) passes. That file and its code are not edited.*

## 1. Are whole statements lost, or only names?

It uses the core drafts. No new drafts are written.

- **Statements:** every sentence of six words or more in the writer's notes. A statement that any of the ten passages already states is left out, because it is not the writer's alone.
- **Found in a draft:** a language-inference model (DeBERTa v3 base, used as it is) gives more than 0.5 that a passage of the draft states it. Each statement is compared with the draft's two closest single sentences and its two closest runs of three sentences. On saved text this finds 99.7% of statements that are present and 2.0% of statements from another column.
- **Check on the scorer:** each statement is also looked for in a draft of another column. If more than 5% are found there, the result is not used.
- **Statistic:** the share of statements found in C minus the share found in A, for each model over all core columns, then averaged over the three models. 95% intervals resample whole columns within each campus.

| Result | What the paper says |
|---|---|
| The interval for all statements is below zero, and so is the interval for statements that hold none of the writer's own names | Whole statements are lost, not only names |
| Only the first interval is below zero | Statements are lost, but we cannot show it apart from the names in them |
| The first interval is not below zero | We found no clear loss of whole statements |

C minus D is descriptive.

## 2. Does a simple instruction fix it?

One new arm, K, is the C prompt with one sentence added before the final instruction: *"Keep every point in the writer's notes, including points that the passages do not mention."* It is drafted for all 300 core columns by the three models, 900 drafts, after the core is complete and scored.

It is run whatever the main result. It is read as a fix only if own names fall from A to C.

| Result, own names kept | What the paper says |
|---|---|
| K minus C has a 95% interval above zero, and K minus A has a 95% interval entirely above -3 points | The instruction closes the loss |
| K minus C has a 95% interval above zero, but the second part does not hold | The instruction helps but does not close the loss |
| Anything else | We found no clear help from the instruction |

Descriptive: the count of local names per word in K against C and A, draft length, how many of the passages' local names K still uses compared with C, and the statement score for K.

If fewer than 900 drafts exist by December 31, the fix is reported as unfinished and is not read.

## 3. Attempts to break the main result

All descriptive, reported next to the main test whatever they show:

- each model and each campus alone, and each model left out in turn;
- every column given equal weight, instead of every name;
- without columns that have any draft cut off by the length limit;
- without names that also appear in the headline, which every arm shows twice.
