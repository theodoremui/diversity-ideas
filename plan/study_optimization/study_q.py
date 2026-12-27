"""Study Q: do related articles make an AI draft keep less of the writer's own local detail?

Exploratory, beside proposal 09. The rules are in study_q_rules.md. It drafts new pre-2022 columns from UT Austin
and Cornell with three models in three arms: A (the writer's notes), C (notes and five related passages) and D
(notes and five passages on other subjects from the same paper). The prompt, notes, retrieval and generation come
from scripts/09_collapse_wild/rewrite_columns.py, which is imported and never edited.

Article text stays on this machine in data/derived/study_q/, which Git ignores. Models load offline, nothing is
trained, and only totals are printed.

From the repository root, with P="uv run --frozen --group collapse-wild python plan/study_optimization/study_q.py":

    $P prepare                        choose columns and passages, write study_q_lock.json (CPU, once)
    $P check                          are the tag, the lock and the GPU ready? Changes nothing
    caffeinate -i $P run --until "2026-12-27 06:30"
                                      draft, saving after each one; run again to go on. It ends by itself at --until,
                                      after `stop`, or when another project job takes the GPU
    $P stop                           finish the current draft and end; returns when the GPU is free
    $P status                         counts and speed only
    $P score                          refused until all 2,700 core drafts exist
"""
import argparse
import collections
import fcntl
import hashlib
import inspect
import json
import os
import re
import signal
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/09_collapse_wild')]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import rewrite_columns as RC  # noqa: E402
from src.collapse_wild.cleaning import writer_key  # noqa: E402
from src.collapse_wild.corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = DERIVED.parent / 'study_q'
COLUMNS, DRAFTS, STOP, GPU_LOCK = OUT / 'columns.jsonl', OUT / 'drafts.jsonl', OUT / 'STOP', OUT / 'gpu.lock'
LOCK = HERE / 'study_q_lock.json'
TAG = 'study-q-rules-2026-12-v2'
LOCKED_FILES = ['study_q.py', 'study_q_rules.md', 'test_study_q.py']

CAMPUSES = ['utaustin', 'cornell']
MODELS = ['4b', '8b', 'gemma']
ARMS = {'core': ['A', 'C', 'D'], 'other': ['A', 'C']}
N = {'core': 150, 'other': 30}         # per campus
BLOCK = 5                              # core columns per campus in one block
SEED = 20261226
SOURCES = "These passages are from earlier articles in the paper. Use them where they are useful.\n\n{passages}\n\n"
# (largest difference in local names, largest relative difference in words), tried in order
MATCH = [(0, .15), (0, .30), (1, .30), (1, .50)]
STOPWORDS = set("""the a an and or but of to in on at for with by from as is are was were be been has have had it its this that
these those he she they we you i his her their our your my me us not no do does did so if than then there what which who
when how why where all more most some any can will would should could just about into over out up also only""".split())

COUNT_FLOOR, MARGIN, RESAMPLES = 0.95, 4.0, 10000


# ----------------------------------------------------------------------------------------------- names

def tokens(text):
    t = unicodedata.normalize('NFKD', text.replace('’', "'")).encode('ascii', 'ignore').decode().lower()
    return re.findall(r'[a-z0-9]+', t.replace("'s", ''))


def norm(text):
    return ' '.join(tokens(text))


LONGEST = 16                           # words in a listed name; campus_names checks it


def names_in(text, listed, longest=LONGEST):
    """The listed names whose words appear, in order, in the text."""
    w = tokens(text)
    return {g for i in range(len(w)) for n in range(1, min(longest, len(w) - i) + 1)
            if (g := ' '.join(w[i:i + n])) in listed}


def maximal(names):
    """Drop a name that is part of a longer one in the same set."""
    return sorted(n for n in names if not any(n != k and f' {n} ' in f' {k} ' for k in names))


def campus_names(campus):
    path = DERIVED / f"lists/{campus}_to{2026 if campus == 'cornell' else 2021}_consensus_primary.json"
    names = {norm(x) for v in json.loads(path.read_text()).values() for x in v} - {''}
    assert max(len(n.split()) for n in names) <= LONGEST
    return names


def own_names(notes, title, passages, listed):
    """The writer's own names: listed names in the notes or headline that none of the passages holds."""
    src = set().union(*[names_in(p, listed) for p in passages]) if passages else set()
    return [n for n in maximal(names_in(notes, listed) | names_in(title, listed)) if n not in src]


# -------------------------------------------------------------------------------------- unrelated passages

def content_words(text):
    return {w for w in tokens(text) if len(w) > 2 and w not in STOPWORDS}


def similarity(index, mask, text):
    """TF-IDF cosine of `text` with every paragraph in the mask; NaN outside it."""
    from scipy import sparse
    rows = np.flatnonzero(mask)
    X = index.X[rows]
    idf = np.log((1 + len(rows)) / (1 + np.bincount(X.indices, minlength=X.shape[1]))) + 1
    X = X @ sparse.diags(idf)
    q = np.zeros(X.shape[1])
    for w, n in collections.Counter(RC.bm25_tokens(text)).items():
        if w in index.vocab:
            q[index.vocab[w]] = n * idf[index.vocab[w]]
    length = np.sqrt(np.asarray(X.multiply(X).sum(1)).ravel()) * max(np.linalg.norm(q), 1e-12)
    out = np.full(len(mask), np.nan)
    out[rows] = (X @ q) / np.maximum(length, 1e-12)
    return out


def unrelated(index, names_of, col, title, notes, related, own, rng):
    """Arm D: for each related passage, one on another subject from the same window (last 24 months, or older) and
    desk, with about as many local names and words. It shares no content word with the headline, is no more like the
    headline and notes than the window's median paragraph, and holds none of the writer's own names. Returns None
    if a passage has no match. `names_of` is one set of listed names per paragraph of the index."""
    head, own = content_words(title), set(own)
    keep = index.without({RC.paragraph_key(p) for p in col.kept_paragraphs} | {RC.paragraph_key(p['text']) for p in related})
    record, used = index.window(col, outside=False), {p['article_id'] for p in related}
    held = {index.key[r] for r in np.flatnonzero(record)}
    window = {'record': record & keep, 'outside': index.window(col, outside=True) & keep & index.without(held)}
    pools = {}
    for source, mask in window.items():
        if not mask.any():
            return None
        s = similarity(index, mask, title + ' ' + notes)
        far = np.flatnonzero(mask & (s <= np.nanmedian(s)))
        pools[source] = [r for r in far if not names_of[r] & own and not content_words(index.text[r]) & head]
    out = []
    for p in related:
        k, w, pick = len(p['names']), len(p['text'].split()), None
        for dn, dw in MATCH:
            ok = [r for r in pools[p['source']] if index.desk[r] == p['desk'] and index.aid[r] not in used
                  and abs(len(names_of[r]) - k) <= dn and abs(len(index.text[r].split()) - w) <= dw * w]
            if ok:
                pick = int(ok[int(rng.integers(len(ok)))])
                break
        if pick is None:
            return None
        used.add(index.aid[pick])
        out.append(dict(index.passage(pick, 0.0, p['source']), names=sorted(names_of[pick]), match=[dn, dw]))
    return out


# --------------------------------------------------------------------------------------------- prepare

def eligible(df, used):
    """Study 2's own column rule (rewrite_columns.draw_sample), without its saved sample."""
    url = df.canonical_url.fillna('') + ' ' + df.original_url.fillna('')
    ok = ((df.desk == 'opinion') & df.genre.isin(RC.COLUMN_GENRES) & df.year.between(*RC.YEARS)
          & (df.authors.map(len) == 1) & ~df.authors.map(lambda a: bool(a) and bool(RC.HOUSE_BYLINE.search(a[0])))
          & df.kept_words.between(RC.MIN_WORDS, RC.MAX_WORDS) & ~url.str.contains(RC.SATIRE_URL))
    return df[ok & ~df.article_id.isin(used)]


def quotas(total, years):
    return {y: total // len(years) + (i < total % len(years)) for i, y in enumerate(years)}


def screen(campus, df, used, listed, notes_names, index, names_of):
    """Choose columns in a fixed random order, year by year, one per writer. The core
    is filled first, then the others from what is left. A year that runs short passes its places to the other years.
    Returns (chosen, counts)."""
    rng = np.random.default_rng([SEED, CAMPUSES.index(campus)])
    years = list(range(RC.YEARS[0], RC.YEARS[1] + 1))
    pool = eligible(df, used).sort_values('article_id').set_index('article_id', drop=False)
    order = {y: list(rng.permutation(pool[pool.year == y].index.to_numpy())) for y in years}
    chosen, writers, seen = [], set(), collections.Counter()

    def consider(aid, year, wanted, left):
        col = pool.loc[aid]
        w = writer_key(col.authors[0]) or col.authors[0].lower()
        if w in writers:
            return
        spans = RC.build_notes(col.kept_paragraphs, notes_names.get(str(year), set()))
        notes, title = RC.notes_from_spans(col.kept_paragraphs, spans), RC.strip_column_prefix(col.title, list(col.authors))
        p = RC.column_passages(index, col, title)
        related = p['record'] + p['outside']
        if len(related) < RC.DRAFT_RECORD_PARAGRAPHS + RC.DRAFT_OUTSIDE_PARAGRAPHS or not spans:
            seen['fewer than five related passages'] += wanted == 'core'
            return
        related = [dict(x, names=sorted(names_in(x['text'], listed))) for x in related]
        own = own_names(notes, title, [x['text'] for x in related], listed)
        group = 'core' if len(own) >= 2 else 'other'
        seen[f'screened {group}'] += wanted == 'core'
        if group != wanted:
            return
        other = None
        if group == 'core':
            other = unrelated(index, names_of, col, title, notes, related, own,
                              np.random.default_rng([SEED, RC.call_seed(aid, 'unrelated')]))
            if other is None:
                seen['core without matched unrelated passages'] += 1
                return
        left[year] -= 1
        writers.add(w)
        chosen.append(dict(article_id=aid, campus=campus, group=group, year=int(year), rank=len(chosen), title=title,
                           words=int(col.kept_words), spans=spans, notes=notes, own=own, C=related, D=other))

    for g in N:
        left, todo = quotas(N[g], years), {y: list(order[y]) for y in years}
        for _ in range(3):
            for y in years:
                while todo[y] and left[y] > 0:
                    consider(todo[y].pop(0), y, g, left)
            open_years = [y for y in years if todo[y]]          # hand unfilled places to years with columns left
            left = dict.fromkeys(years, 0) | (quotas(sum(left.values()), open_years) if open_years else {})
    return chosen, dict(seen, pool=len(pool), writers=len(writers))


def assign_blocks(cols):
    """Core columns go into blocks of five per campus, so a stopped run stays balanced. The others come last."""
    for campus in CAMPUSES:
        for g, first in (('core', 0), ('other', 1000)):
            mine = [c for c in cols if c['campus'] == campus and c['group'] == g]
            rng = np.random.default_rng([SEED, 7, CAMPUSES.index(campus), first])
            for k, i in enumerate(rng.permutation(len(mine))):
                mine[i]['block'] = first + k // BLOCK
    return sorted(cols, key=lambda c: (c['block'], CAMPUSES.index(c['campus']), c['article_id']))


def prompt_for(col, arm):
    words = int(round(col['words'], -1))
    shown = {'A': None, 'C': col['C'], 'D': col['D']}[arm]
    src = SOURCES.format(passages=RC.passage_block(shown)) if shown else ''
    text = RC.DRAFT_PROMPT.format(who=RC.paper_context(col['campus']), words=words, title=col['title'],
                                  notes=col['notes'], sources=src)
    return text, min(2600, int(words * 1.9) + 150)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def borrowed():
    """A hash of everything taken from rewrite_columns.py, so that other edits to that file do not matter."""
    parts = [RC.DRAFT_PROMPT, json.dumps({m: [RC.MODELS[m], RC.SAMPLERS[m]] for m in MODELS}, sort_keys=True)]
    parts += [inspect.getsource(f) for f in (
        RC.campus_corpus, RC.ParagraphIndex, RC.column_passages, RC.build_notes, RC.notes_from_spans, RC.split_sentences,
        RC.has_date_word, RC.passage_block, RC.paper_context, RC.strip_column_prefix, RC.Generator, RC.call_seed)]
    return hashlib.sha256('\n'.join(parts).encode()).hexdigest()


def balance(cols):
    """How well D matches C over the core columns. Totals only."""
    core = [c for c in cols if c['group'] == 'core']
    f = lambda arm, g: round(float(np.mean([sum(g(p) for p in c[arm]) for c in core])), 2)  # noqa: E731
    return dict(words={a: f(a, lambda p: len(p['text'].split())) for a in 'CD'},
                local_names={a: f(a, lambda p: len(p['names'])) for a in 'CD'},
                news={a: f(a, lambda p: p['desk'] == 'news') for a in 'CD'},
                recent={a: f(a, lambda p: p['source'] == 'record') for a in 'CD'},
                match_steps=dict(collections.Counter(str(p['match']) for c in core for p in c['D'])))


def choose(campus):
    """One campus's columns with their passages, and the screening counts."""
    t0 = time.time()
    df, listed, names = RC.campus_corpus(campus), campus_names(campus), RC.load_notes_names(campus, False)
    assert df.year.max() <= 2021 and names and not names['stub']
    index = RC.ParagraphIndex(df)
    got, counts = screen(campus, df, set(RC.load_sample().article_id), listed, names['years'], index,
                         [names_in(t, listed) for t in index.text])
    print(campus, json.dumps(counts), f'{time.time() - t0:.0f} s', flush=True)
    return got, counts


def cmd_prepare(_):
    if DRAFTS.exists():
        sys.exit('drafts already exist; the columns cannot be chosen again')
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(len(CAMPUSES)) as pool:
        got = dict(zip(CAMPUSES, pool.map(choose, CAMPUSES)))
    counts = {c: got[c][1] for c in CAMPUSES}
    cols = assign_blocks([x for c in CAMPUSES for x in got[c][0]])
    COLUMNS.write_text(''.join(json.dumps(c) + '\n' for c in cols))
    size = collections.Counter(f"{c['campus']} {c['group']}" for c in cols)
    LOCK.write_text(json.dumps(dict(
        created=time.strftime('%Y-%m-%d %H:%M'), columns=dict(size), drafts={g: len(plan(cols, g)) for g in N},
        screening=counts, balance=balance(cols), snapshots=dict(news=snapshot_id(NEWS_DIR), opinion=snapshot_id(OPINION_DIR)),
        columns_sha256=digest(COLUMNS), borrowed_sha256=borrowed(),
        files={f: digest(HERE / f) for f in LOCKED_FILES}), indent=1) + '\n')
    print(LOCK.read_text())


# ------------------------------------------------------------------------------------------------ run

def load_columns():
    return [json.loads(x) for x in COLUMNS.read_text().splitlines()]


def plan(cols, group):
    """Every draft of a group in running order: block, then model, column and arm."""
    mine = [c for c in cols if c['group'] == group]
    return [(m, c, a) for b in sorted({c['block'] for c in mine}) for m in MODELS
            for c in mine if c['block'] == b for a in ARMS[group]]


def key_of(model, col, arm):
    return f"{model}|{col['article_id']}|{arm}"


def load_drafts(path=None):
    """{key: record}. A last line cut off by a crash is removed, and that draft is written again."""
    path = path or DRAFTS
    if not path.exists():
        return {}
    raw, done, good = path.read_bytes(), {}, 0
    for line in raw.splitlines(keepends=True):
        try:
            r = json.loads(line)
            if not line.endswith(b'\n'):
                break
        except ValueError:
            break
        done[r['key']], good = r, good + len(line)
    if good < len(raw):
        if raw[good:].count(b'\n') > 1:
            raise RuntimeError(f'{path.name} is damaged before its last line; stop and look at it')
        with open(path, 'r+b') as f:
            f.truncate(good)
    return done


def save(rec, path=None):
    with open(path or DRAFTS, 'a') as f:
        f.write(json.dumps(rec) + '\n')
        f.flush()
        os.fsync(f.fileno())


def lock_problems():
    """Differences between the lock and the files here now."""
    if not LOCK.exists():
        return ['study_q_lock.json is missing; run prepare']
    k, bad = json.loads(LOCK.read_text()), []
    bad += [f'{f} changed since the lock' for f, h in k['files'].items() if digest(HERE / f) != h]
    if not COLUMNS.exists() or digest(COLUMNS) != k['columns_sha256']:
        bad.append('the column file is missing or changed')
    if borrowed() != k['borrowed_sha256']:
        bad.append('the parts of rewrite_columns.py that Q uses have changed')
    return bad


def tag_problems():
    """Is this version of the lock and its files tagged in Git?"""
    git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True)  # noqa: E731
    bad = []
    for f in LOCKED_FILES + [LOCK.name]:
        shown = git('show', f'{TAG}:{(HERE / f).relative_to(ROOT)}')
        if shown.returncode or not (HERE / f).exists() or shown.stdout != (HERE / f).read_bytes():
            bad.append(f'{f} is not in tag {TAG} as it is now')
    return bad


def gpu_users(ioreg=None, ps=None):
    """Python processes other than this one that hold the GPU: {pid: command}."""
    ioreg = ioreg if ioreg is not None else subprocess.run(['ioreg', '-r', '-c', 'IOAccelerator', '-l'], capture_output=True,
                                                          text=True, check=True).stdout
    ps = ps if ps is not None else subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True,
                                                  check=True).stdout
    commands = dict(x.strip().split(None, 1) for x in ps.splitlines() if len(x.split(None, 1)) == 2)
    pids = set(re.findall(r'"IOUserClientCreator" = "pid (\d+), [Pp]ython', ioreg)) - {str(os.getpid())}
    return {int(p): commands.get(p, '?')[:120] for p in pids}


def on_battery():
    return 'Battery Power' in subprocess.run(['pmset', '-g', 'batt'], capture_output=True, text=True).stdout


def draft(cols, group, generator, stop, path=None, log=print):
    """Write every missing draft of a group in order, saving each one before the next starts. `generator` turns a
    model key into a function (prompt, max_tokens, seed) -> (text, seconds, tokens out, tokens in). `stop` gives a
    reason to end or None, and is asked before every draft."""
    done, model, gen, n = load_drafts(path), None, None, 0
    todo = [(m, c, a) for m, c, a in plan(cols, group) if key_of(m, c, a) not in done]
    for m, c, a in todo:
        why = stop()
        if why:
            log(f'stopped: {why}; {n} drafts written, {len(todo) - n} {group} drafts left')
            return False
        if m != model:
            gen = None                                          # free one model before loading the next
            gen, model = generator(m), m
        prompt, budget = prompt_for(c, a)
        key = key_of(m, c, a)
        text, seconds, out, given = gen(prompt, budget, RC.call_seed(key, SEED))
        save(dict(key=key, model=m, arm=a, article_id=c['article_id'], campus=c['campus'], group=group, block=c['block'],
                  prompt_sha=RC.sha(prompt), seconds=round(seconds, 1), tokens_out=out, tokens_in=given,
                  cut_off=out >= budget - 1, created=time.strftime('%Y-%m-%d %H:%M:%S'), text=text), path)
        n += 1
        if n % 30 == 0:
            log(f"{time.strftime('%H:%M')}  {len(todo) - n} {group} drafts left, last one {seconds:.0f} s")
    log(f'{group}: complete')
    return True


def ready():
    bad = lock_problems() + tag_problems()
    bad += [f'process {p} holds the GPU: {c}' for p, c in gpu_users().items()]
    if on_battery():
        bad.append('the Mac is on battery; plug it in')
    return bad


def cmd_check(_):
    bad = ready()
    print('\n'.join(['NOT READY'] + ['  ' + b for b in bad]) if bad else 'ready: tag, lock, GPU and power are fine')
    sys.exit(bool(bad))


def cmd_run(args):
    until = pd.Timestamp(args.until) if args.until else None
    if until is not None and until <= pd.Timestamp.now():
        sys.exit(f'--until {until} is in the past')
    bad = ready()
    if bad:
        sys.exit('not started:\n  ' + '\n  '.join(bad))
    lock = open(GPU_LOCK, 'a+')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('study Q is already running')
    STOP.unlink(missing_ok=True)
    asked = []
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: asked.append(1))
    slack = pd.Timedelta(minutes=3)                             # no draft starts this close to --until

    def stop():
        if asked or STOP.exists():
            return 'asked to stop'
        if until is not None and pd.Timestamp.now() + slack >= until:
            return f'--until {until}'
        others = gpu_users()
        return f'another job holds the GPU: {others}' if others else None

    cols = load_columns()
    log = lambda s: print(s, flush=True)  # noqa: E731
    if draft(cols, 'core', RC.Generator, stop, log=log) and args.others:
        draft(cols, 'other', RC.Generator, stop, log=log)


def running():
    if not GPU_LOCK.exists():
        return False
    with open(GPU_LOCK, 'a+') as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return False
        except BlockingIOError:
            return True


def cmd_stop(_):
    if running():
        STOP.touch()
        while running():
            time.sleep(1)
    print('study Q is not running')


def cmd_status(_):
    """Counts and speed only. It says nothing about what the drafts contain."""
    done, cols = load_drafts() if not running() else None, load_columns()
    if done is None:
        lines = DRAFTS.read_bytes().splitlines(keepends=True) if DRAFTS.exists() else []
        done = {r['key']: r for r in (json.loads(x) for x in lines if x.endswith(b'\n'))}
    for g in N:
        p = plan(cols, g)
        print(f"{g}: {sum(key_of(*x) in done for x in p)} of {len(p)} drafts")
    for m in MODELS:
        s = [r['seconds'] for r in done.values() if r['model'] == m]
        if s:
            print(f'  {m}: {len(s)} drafts, median {np.median(s):.0f} s, slowest {max(s):.0f} s')
    print('running' if running() else 'not running')


# --------------------------------------------------------------------------------------------- results

FIELDS = ['own', 'oA', 'oC', 'oD', 'qA', 'wA', 'qC', 'wC', 'qD', 'wD', 'qO', 'wO']
F = {k: i for i, k in enumerate(FIELDS)}


def statistics(T):
    """T holds sums over columns, (..., model, field). Per model: own names kept in points and the ratios of
    distinct local names per word."""
    g = lambda k: T[..., F[k]]  # noqa: E731
    rate = lambda a: g('q' + a) / g('w' + a)  # noqa: E731
    kept = lambda a: 100 * g('o' + a) / g('own')  # noqa: E731
    return {'own C-A': kept('C') - kept('A'), 'own C-D': kept('C') - kept('D'), 'own D-A': kept('D') - kept('A'),
            'count C/A': rate('C') / rate('A'), 'count D/A': rate('D') / rate('A'),
            'count A/human': rate('A') / rate('O'), 'count C/human': rate('C') / rate('O'),
            'count D/human': rate('D') / rate('O'), 'own kept A': kept('A'), 'own kept C': kept('C'), 'own kept D': kept('D')}


def resample(strata, rng):
    """One bootstrap draw: whole columns, within each campus."""
    return np.concatenate([s[rng.integers(len(s), size=len(s))] for s in strata])


def estimates(T, campus, n=RESAMPLES, seed=SEED):
    """{statistic: (estimate, 2.5, 5, 95, 97.5 percentiles)}, models weighted equally. T is column x model x field."""
    rng, strata = np.random.default_rng(seed), [np.flatnonzero(campus == c) for c in np.unique(campus)]
    sums = np.stack([T[resample(strata, rng)].sum(0) for _ in range(n)])
    e, b = statistics(T.sum(0)), statistics(sums)
    return {k: (float(e[k].mean()), *map(float, np.percentile(b[k].mean(-1), [2.5, 5, 95, 97.5]))) for k in e}


def verdict(e):
    """The two tests of study_q_rules.md. The cause is read only if the main test passes."""
    _, lo, _, _, hi = e['own C-A']
    loss, held = hi < 0, e['count C/A'][1] > COUNT_FLOOR
    out = dict(own_names_fall=bool(loss), count_holds=bool(held), main=bool(loss and held))
    if not out['main']:
        return dict(out, cause='not read')
    cd, da = e['own C-D'], e['own D-A']
    if cd[4] < 0:
        cause = 'related articles cost more'
    elif cd[2] > -MARGIN and cd[3] < MARGIN and da[4] < 0:
        cause = 'any added text does this'
    else:
        cause = 'open'
    return dict(out, cause=cause)


def slope(T):
    """Descriptive leveling: how much a draft's local names per 1,000 words rise with the human column's."""
    r = lambda a: 1000 * T[..., F['q' + a]] / np.maximum(T[..., F['w' + a]], 1)  # noqa: E731
    h = r('O') - r('O').mean(0)
    return {a: float(((h * r(a)).sum(0) / (h * h).sum(0)).mean()) for a in 'ACD'}


def own_kept(text, own):
    t = f' {norm(text)} '
    return sum(f' {n} ' in t for n in own)


class Counter:
    """Proposal 09's frozen count, distinct listed local names (score_rewrites.list_distinct), for one campus."""

    def __init__(self, campus, years, cache_dir):
        import score_rewrites as SR
        from src.collapse_wild.grounding import candidate_hits
        from src.collapse_wild.pipeline import groundings, parts
        from src.collapse_wild.settings import HELD_OUT
        SR.RW = Path(cache_dir)                                 # sentence cache in Q's folder, not the project's
        self.SR, self.hits = SR, candidate_hits
        last = 2021 if campus in HELD_OUT else 2026
        self.p = parts(campus, last)
        self.G = groundings(campus, last, self.p, sources=('opinion',))[0]['opinion'][0]
        self.lists = self.G.tiered(self.G.build_all(sorted(set(years)))[0])
        self.pos = {a: i for i, a in enumerate(self.p['df'].article_id)}

    def human(self, aid, year):
        return self.SR.list_distinct(self.hits(self.p['sents'][self.pos[aid]], self.G.candidates), self.lists, year)

    def draft(self, paragraphs, year, cache):
        s = self.SR.sentences_of(paragraphs, cache)
        return self.SR.list_distinct(self.hits(s, self.G.candidates), self.lists, year)


def score_table(cols, texts, cache_dir):
    """column x model x field. `texts` is {(model, article, arm): draft}."""
    import score_rewrites as SR
    ps = {k: SR.split_paragraphs(t) for k, t in texts.items()}
    SR.RW = Path(cache_dir)
    cache = SR.sentence_cache([p for v in ps.values() for p in v])
    T = np.full((len(cols), len(MODELS), len(FIELDS)), np.nan)
    for campus in sorted({c['campus'] for c in cols}):
        K = Counter(campus, [c['year'] for c in cols if c['campus'] == campus], cache_dir)
        for i, c in enumerate(cols):
            if c['campus'] != campus:
                continue
            T[i, :, F['own']], T[i, :, F['qO']], T[i, :, F['wO']] = len(c['own']), K.human(c['article_id'], c['year']), c['words']
            for j, m in enumerate(MODELS):
                for a in 'ACD':
                    k = (m, c['article_id'], a)
                    if k in texts:
                        T[i, j, F['o' + a]] = own_kept(texts[k], c['own'])
                        T[i, j, F['q' + a]] = K.draft(ps[k], c['year'], cache)
                        T[i, j, F['w' + a]] = len(' '.join(ps[k]).split())
    return T


def missing_core(cols, done):
    return [k for k in (key_of(*x) for x in plan(cols, 'core')) if k not in done]


def cmd_score(_):
    cols, done = load_columns(), load_drafts() if not running() else {}
    left = missing_core(cols, done)
    if left:
        sys.exit(f'{len(left)} core drafts are missing; no result is shown until the core is complete')
    bad = lock_problems() + tag_problems()
    if bad:
        sys.exit('not scored:\n  ' + '\n  '.join(bad))
    core = [c for c in cols if c['group'] == 'core']
    ids = {c['article_id'] for c in core}
    T = score_table(core, {(r['model'], r['article_id'], r['arm']): r['text'] for r in done.values() if r['article_id'] in ids}, OUT)
    assert np.isfinite(T).all()
    campus = np.array([c['campus'] for c in core])
    e = estimates(T, campus)
    res = dict(columns=len(core), drafts=len(core) * 9, cut_off=sum(r['cut_off'] for r in done.values() if r['article_id'] in ids),
               verdict=verdict(e), pooled=e, slope_descriptive=slope(T),
               by_model={m: estimates(T[:, [j]], campus) for j, m in enumerate(MODELS)},
               by_campus={c: estimates(T[campus == c], campus[campus == c]) for c in CAMPUSES})
    (OUT / 'results.json').write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('columns', 'drafts', 'cut_off', 'verdict', 'slope_descriptive')}, indent=1))
    for name, x in [('pooled', e), *res['by_model'].items(), *res['by_campus'].items()]:
        print(name, *[f'  {k}: {v[0]:.2f} ({v[1]:.2f} to {v[4]:.2f})' for k, v in x.items()], sep='\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('prepare', 'check', 'run', 'stop', 'status', 'score'):
        sp = sub.add_parser(name)
        if name == 'run':
            sp.add_argument('--until', help='local time after which no draft starts')
            sp.add_argument('--others', action='store_true', help='after the core, the 60 other columns')
    a = ap.parse_args()
    globals()[f'cmd_{a.cmd}'](a)
