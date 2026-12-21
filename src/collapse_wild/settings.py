"""Settings shared by the notebook and the scripts. Values copied from the notebook's SETTINGS."""
SEED = 20261219

CLEANING = dict(
    shingle_words=5,
    near_duplicate_jaccard=0.75,
    minhash_permutations=128,
    repeat_min_articles=3,
    repeat_min_words=5,
    tail_paragraphs=3,
    furniture_max_words=90,
)

OPINION_GENRES = ['column', 'guest_essay', 'op_ed', 'opinion', 'viewpoint', 'editorial']
COLUMN_GENRES = ['column', 'guest_essay', 'op_ed', 'opinion', 'viewpoint']

# Campuses whose news was collected with the same code as their opinion pages. Kept in this order
# because the rewrite sample's seeds depend on it.
CAMPUSES_WITH_NEWS = ['cornell', 'dartmouth', 'upenn', 'utaustin', 'ucsd']

# The campuses the paper analyses (decided Dec 21, 2026): Cornell for development and three held-out
# campuses. UC San Diego (thinnest three-year news window 271 articles, about 135 per half-list) and the
# six opinion-only campuses are left out of the analysis; other campuses' text still enters the
# reference sample that decides whether a name is common elsewhere.
PAPER_CAMPUSES = ['cornell', 'dartmouth', 'upenn', 'utaustin']
DEVELOPMENT_CAMPUS = 'cornell'
HELD_OUT = ['dartmouth', 'upenn', 'utaustin', 'ucsd']

PAPERS = {
    'cornell': ('Cornell University', 'The Cornell Daily Sun'),
    'dartmouth': ('Dartmouth College', 'The Dartmouth'),
    'upenn': ('the University of Pennsylvania', 'The Daily Pennsylvanian'),
    'utaustin': ('the University of Texas at Austin', 'The Daily Texan'),
    'ucsd': ('UC San Diego', 'The UCSD Guardian'),
}

RELEASE_DATE = '2022-11-30'
