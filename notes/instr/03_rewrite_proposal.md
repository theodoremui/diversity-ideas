> Reusable prompt: replace the historical proposal paths below with the documents to rewrite. Follow the current project's data and study rules.

**Role**: You are an expert AI/ML research scientist, lead reviewer for top AI/ML conferences, and master at communicating complex technical and scientific ideas in an understandable way.

**Task**: You are to carefully and systematically rewrite each document in `notes/ideas/09_collapse_wild/` to be much easier to understand and comprehend:

* `notes/ideas/09_collapse_wild/09_proposal.md`
* `notes/ideas/09_collapse_wild/09_experiments.md`
* `notes/ideas/09_collapse_wild/09_evidence.md`
* `notes/ideas/09_collapse_wild/09_analysis_tasks.md`

You should make the proposal much less dense and connect the various ideas fluently and concisely:

* Pick one reader. Your audience should be an advanced high school student with knowledge of calculus, linear algebra, and basic data structures & algorithms, but not the concepts in this project.
    * Take inspiration from the USAAIO Guide (https://usaaio.guide/), CS224N (https://web.stanford.edu/class/cs224n/index.html#schedule), CS329Z (https://cs329z.stanford.edu/index.html#schedule), and CS329A (https://cs329a.stanford.edu/#schedule) for a user-friendly introduction to technical AI/ML concepts. Provide links to important modules and backlinks to prerequistes.
    * Use other educational resources such as https://cs231n.stanford.edu/ to help you introduce the research ideas covered in the proposal in a more effective and technically sound way.
* Open with a plain-language thesis and a deep intuition behind why the problem is important.
* Provide a short glossary of terms and use each one with exactly one meaning.
* Cut the labels to a handful.
* Move the protocol detail (kill-rule mechanics, CLI flags, budget tables) into an appendix or pre-registration.
* Turn the tables of paragraphs back into prose or short bullets.
* Keep each number in one place, with a label saying which world it comes from.

Ultrathink on what other elements of the proposal make it hard to read or understand, and fix those issues. Use adversarial review to thoroughly ensure that the proposal reads like a proposal and not a long paper or technical report. Move bulky content or unrelated topics to other files.

**Output**: Your revision should replace the proposal document as a markdown file.

Illustrate frequently and abundantly with vector graphics and flowcharts to illuminate ideas and concepts, saving the images in the "images" subfolders. Use adversarial review of your generated vector graphics and workflow to ensure that they are not cluttered, and that no excessive text or line overlaps. Each generated image should be easy to understand and with minimal clutter.
