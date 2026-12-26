"""Crowding out, pilot: when passages restate some of a writer's notes, do the writer's other notes survive less?

Exploratory, separate from proposal 09's frozen tests. The design and the pass/fail rules are in
plan/crowding_out/crowding_out.md. The pilot uses the 50 saved Cornell columns (2016 to 2021) only.

Each column's note statements are split at random into three groups, taking neighbours three at a time so that
every group covers the whole column. Group 0 is held back: no draft in any arm is given it as a note. Every arm
gets groups 1 and 2 as the writer's notes. A small model restates every statement in new words, and the
restatements become "passages from earlier articles". Only the passages differ between arms.

    r     passages restating group 0: same column, same length, but they repeat none of the notes (main control)
    s1    passages restating group 1
    s2    passages restating group 2
    d     passages restating another column of the same paper (second control)
    k1,k2 (full study) s1 and s2 with an instruction to keep every note

Because chance decides which statements are held back, r differs from s1 and s2 in one planned way: whether the
passages repeat notes the writer supplied. The question is whether a note survives less often when the OTHER
group is restated than it does under r.

A statement survives when a local language model, shown the whole draft, says that the draft states it. Copies
that match word for word count without asking the model. The scorer has to pass tests with known answers and
agree with the author's labels before any draft is written.

Article text stays on this machine: models load offline, nothing is trained, only totals are printed (except by
`label`, which shows the author drafts to judge), and all files go to data/derived/crowding_out/, which Git
ignores. Nothing in proposal 09 is changed.

Usage, from the repository root, when no other GPU job is running:
    P="uv run --frozen --group collapse-wild python plan/crowding_out/pilot.py"
    $P plan                      # counts, balance of the control and time estimate; loads no model
    caffeinate -i $P restate     # about 15 minutes
    caffeinate -i $P calibrate   # tests the scorer; time not yet measured
    $P label                     # the author judges 60 statements; loads no model
    $P check                     # must pass before drafting
    caffeinate -i $P draft       # about 4 hours; safe to stop and restart
    caffeinate -i $P score       # time not yet measured; safe to stop and restart
    $P check                     # measurement checks only, no result shown
    $P analyze                   # refuses to run unless every check passes
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

if Path('/Volumes/TheodoreMui/hf_cache').exists():
    os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
for k in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'HF_HUB_DISABLE_TELEMETRY'):
    os.environ[k] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/09_collapse_wild')]
import rewrite_columns as RC  # noqa: E402  (prompts, samplers and the generator; read only)

OUT = ROOT / 'data/derived/crowding_out'
SEED = 20261225
CAMPUS = 'cornell'                 # the pilot reads no held-out campus
MODELS = ['8b', 'gemma', '4b']
ARMS = ['r', 's1', 's2', 'd']
EXTRA_ARMS = ['k1', 'k2']
MIN_WORDS, MIN_STATEMENTS, N_PASSAGES = 6, 6, 5
RESTATER = 'mlx-community/Qwen2.5-3B-Instruct-4bit'   # used for no drafting
RESTATE = ('Rewrite the sentence below as a sentence in a campus news report. Use different words, but keep every '
           'fact, name, number and date. Add nothing and leave nothing out. Reply with the rewritten sentence '
           'only.\n\nSentence: {sentence}')
KEEP = 'Keep every point in the writer\'s notes, including points that the passages do not mention. '
SECONDS = {'4b': 30.4, 'gemma': 34.5, '8b': 40.8}     # measured on the saved, longer five-passage drafts
JUDGE_MODEL = 'mlx-community/Qwen3-8B-4bit'
JUDGE = ('Text:\n{text}\n\nStatement: {statement}\n\nDoes the text state this? Answer Yes if a reader of the text '
         'would learn the main point of the statement, with its names, numbers and dates, even in different words. '
         'Answer No if the text only touches on the same subject, leaves out the main point or changes a fact. The '
         'statement may be a question or an opinion; then ask whether the text asks or argues the same thing. Reply '
         'with Yes or No only.')
# Fixed before the pilot is run. See crowding_out.md, "Rules": (bar, True if the share must be at least the bar, text).
BEFORE = dict(
    original=(0.95, True, 'statements found in their own original column'),
    polish=(0.90, True, 'statements found in the lightly polished column'),
    removed=(0.20, False, 'statements "found" in their column after being cut from it'),
    other=(0.05, False, 'statements "found" in a different column'),
    restated=(0.70, True, 'restatements that keep the statement'),
    leaked=(0.20, False, "notes already stated by the other group's or the held-back passages"),
    found=(0.80, True, 'statements the author found in a draft that the scorer also found'),
    absent=(0.80, True, 'statements the author did not find that the scorer did not find either'))
MISMATCH = 0.05
LABEL_DRAFTS, LABEL_EACH, LABEL_MIN = 6, 5, 15        # drafts per model, statements per draft, least of each answer
GO, BOOT = -3.0, 4000


# ------------------------------------------------------------------------------------------------ inputs

def load_columns(campus=CAMPUS):
    """Saved columns with their note statements, a random split into three groups and donor columns."""
    s = RC.load_sample()
    s = s[s.campus == campus].sort_values('draw_rank')
    assert s.year.max() <= 2021, 'only pre-2022 columns may be used'
    notes = {}
    with open(RC.OUT / 'rewrites_4b.jsonl') as f:
        for line in f:
            r = json.loads(line)
            if r['mode'] == 'draft_notes_only' and r['campus'] == campus:
                notes[r['article_id']] = r['notes']
    cols = []
    for _, c in s.iterrows():
        paragraphs, spans = list(c.kept_paragraphs), notes[c.article_id]
        text = [squeeze(paragraphs[p][a:b]) for p, a, b, _ in spans]
        n_words = [len(x.split()) for x in text]
        long = [i for i, n in enumerate(n_words) if n >= MIN_WORDS]
        if len(long) < MIN_STATEMENTS:
            continue
        half = split_groups([n_words[i] for i in long], c.article_id)
        held = {long[k] for k, g in enumerate(half) if g == 0}
        share = sum(n for i, n in enumerate(n_words) if i not in held) / sum(n_words)
        cols.append(dict(id=c.article_id, col=c, statements=[text[i] for i in long], half=half,
                         notes_text=RC.notes_from_spans(paragraphs, [x for i, x in enumerate(spans) if i not in held]),
                         words=int(round(c.kept_words * share, -1)), full=squeeze(' '.join(paragraphs))))
    set_donors(cols)
    return cols


def squeeze(text):
    return re.sub(r'\s+', ' ', text).strip()


def split_groups(words, key, draws=200):
    """0 (held back), 1 or 2 for each statement. Neighbours are shuffled three at a time, so position is balanced.
    Of 200 such draws, keep the one whose groups are closest in length. Every group is equally likely to get any role."""
    rng, words, best = np.random.default_rng(RC.call_seed(key, 'crowding_thirds', SEED)), np.array(words), None
    for _ in range(draws):
        g = np.concatenate([rng.permutation(3) for _ in range(-(-len(words) // 3))])[:len(words)]
        size = [words[g == h].sum() for h in range(3)]
        if best is None or max(size) - min(size) < best[0]:
            best = max(size) - min(size), g
    return best[1].tolist()


def set_donors(cols):
    """Each column's unrelated passages come from the other columns least like it in wording."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    x = TfidfVectorizer(stop_words='english', sublinear_tf=True).fit_transform([' '.join(c['statements']) for c in cols])
    sim = (x @ x.T).toarray()
    order = np.random.default_rng(SEED).permutation(len(cols))
    for i, c in enumerate(cols):
        near = sorted((j for j in order if j != i), key=lambda j: sim[i, j])
        c['donors'] = near[:10]


def read_jsonl(path):
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                out[r['key']] = r
            except (json.JSONDecodeError, KeyError):
                pass       # a line cut short by an interrupted run is generated again
    return out


def group(sentences):
    return [' '.join(g) for g in np.array_split(np.array(sentences, dtype=object), min(N_PASSAGES, len(sentences)))]


def fill(pool, target):
    """Sentences from pool, in order, until their length is as close as possible to target words."""
    out, n = [], 0
    for s in pool:
        w = len(s.split())
        if out and abs(n + w - target) > abs(n - target):
            break
        out.append(s)
        n += w
    return out


def passages(cols, i, arm, restated):
    c = cols[i]
    own = [restated[f'{c["id"]}|{k}']['text'] for k in range(len(c['statements']))]
    if arm != 'd':
        g = {'r': 0, 's1': 1, 'k1': 1, 's2': 2, 'k2': 2}[arm]
        return group([o for o, x in zip(own, c['half']) if x == g])
    pool = [restated[f'{cols[j]["id"]}|{k}']['text'] for j in c['donors'] for k in range(len(cols[j]['statements']))]
    return group(fill(pool, sum(len(o.split()) for o in own) / 3))


def build_prompt(c, shown, keep=False):
    """Study 2's drafting prompt with these passages and without the held-back notes. The length asked for shrinks with
    the notes, so the notes fill the same share of the draft as in Study 2. k1 and k2 add an instruction."""
    col = c['col']
    college, paper = RC.PAPERS[col.campus]
    words = c['words']
    prompt = RC.DRAFT_PROMPT.format(
        who=RC.paper_context(col.campus), college=college, paper=paper, words=words,
        title=RC.strip_column_prefix(col.title, list(col.authors)), notes=c['notes_text'],
        sources=RC.DRAFT_SOURCES.format(passages='\n\n'.join(f'[{j + 1}] {p}' for j, p in enumerate(shown))))
    if keep:
        prompt = prompt.replace('Write the full column, built on the notes', KEEP + 'Write the full column, built on the notes')
        assert KEEP in prompt
    return prompt, min(2600, int(words * 1.9) + 150)


# ------------------------------------------------------------------------------------------ generation

def refuse_if_busy():
    out = subprocess.run(['ps', '-axo', 'pid=,command='], capture_output=True, text=True).stdout
    busy = [l.split(None, 1)[0] for l in out.splitlines()
            if 'python' in l and ('scripts/09_collapse_wild/' in l or 'crowding_out/pilot.py' in l)
            and 'label_app' not in l and 'pilot.py label' not in l and 'uv run' not in l and 'caffeinate' not in l
            and l.split(None, 1)[0] != str(os.getpid())]
    if busy:
        sys.exit(f'another project job is running (PIDs {busy}); run GPU jobs one at a time')


class Restater:
    def __init__(self):
        import mlx.core as mx
        from mlx_lm import load
        mx.set_cache_limit(1024 ** 3)
        self.mx, (self.model, self.tok) = mx, load(RESTATER)

    def __call__(self, prompt, seed):
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler
        self.mx.random.seed(seed)
        text = self.tok.apply_chat_template([{'role': 'user', 'content': prompt}], add_generation_prompt=True, tokenize=False)
        out = generate(self.model, self.tok, prompt=text, max_tokens=160, sampler=make_sampler(temp=0.7, top_p=0.8, top_k=20))
        self.mx.clear_cache()
        return squeeze(out)


def cmd_restate(cols, args, make=Restater):
    path = OUT / 'restated.jsonl'
    done = read_jsonl(path)
    items = [(f'{c["id"]}|{k}', s) for c in cols for k, s in enumerate(c['statements'])]
    todo = [x for x in items if x[0] not in done]
    print(f'{len(items)} sentences, {len(todo)} to restate', flush=True)
    if todo:
        gen = make()
        for n, (key, s) in enumerate(todo, 1):
            RC.append(path, dict(key=key, text=gen(RESTATE.format(sentence=s), RC.call_seed(key, 'restate', SEED))))
            if n % 100 == 0:
                print(f'  {n} of {len(todo)}', flush=True)


def cmd_draft(cols, args, make=RC.Generator):
    if not check_before(cols):
        sys.exit('The checks that come before drafting have not all passed. Nothing was generated.')
    restated = read_jsonl(OUT / 'restated.jsonl')
    for m in args.models:
        path = OUT / f'drafts_{m}.jsonl'
        done = read_jsonl(path)
        calls = []
        for i, c in enumerate(cols):           # whole columns first, so a run cut short has complete sets
            for arm in args.arms:
                prompt, cap = build_prompt(c, passages(cols, i, arm, restated), keep=arm.startswith('k'))
                key = f'{c["id"]}|{arm}'
                if key in done and done[key]['prompt_sha'] != RC.sha(prompt):
                    sys.exit(f'a saved {m} draft no longer matches its prompt; nothing was generated')
                if key not in done:
                    calls.append((key, c['id'], arm, prompt, cap))
        print(f'{m}: {len(calls)} drafts to run, at most {len(calls) * SECONDS[m] / 3600:.1f} hours', flush=True)
        if not calls:
            continue
        gen, t0 = make(m), time.time()
        for n, (key, cid, arm, prompt, cap) in enumerate(calls, 1):
            text, dt, n_out, n_in = gen(prompt, cap, RC.call_seed(key, m, SEED))
            RC.append(path, dict(key=key, id=cid, arm=arm, model=m, text=text, seconds=round(dt, 1), tokens_out=n_out,
                                 tokens_in=n_in, cap=cap, prompt_sha=RC.sha(prompt)))
            if n % 15 == 0:
                print(f'  {n} of {len(calls)}, {(time.time() - t0) / n:.0f}s each', flush=True)
        del gen


# --------------------------------------------------------------------------------------------- scoring

def common_prefix(lists):
    n = min(map(len, lists))
    return next((i for i in range(n) if any(x[i] != lists[0][i] for x in lists)), n)


class Judge:
    """How strongly the model prefers Yes to No when asked whether a text states each statement. The text is read
    once and reused for every statement about it."""

    def __init__(self, loaded=None):
        import mlx.core as mx
        from mlx_lm import load
        mx.set_cache_limit(1024 ** 3)
        self.mx, (self.model, self.tok) = mx, loaded or load(JUDGE_MODEL)
        self.answers = []
        for word in ('Yes', 'No'):
            ids = self.tok.encode(word, add_special_tokens=False)
            assert len(ids) == 1, f'{word} is not one token for this model'
            self.answers.append(ids[0])

    def tokens(self, text, statement):
        chat = self.tok.apply_chat_template([{'role': 'user', 'content': JUDGE.format(text=text, statement=statement)}],
                                            add_generation_prompt=True, tokenize=False, enable_thinking=False)
        return self.tok.encode(chat, add_special_tokens=False)

    def __call__(self, text, statements):
        from mlx_lm.models.cache import can_trim_prompt_cache, make_prompt_cache, trim_prompt_cache
        mx, out = self.mx, []
        ids = [self.tokens(text, s) for s in statements]
        n = min(common_prefix(ids), min(map(len, ids)) - 1)
        cache = make_prompt_cache(self.model)
        mx.eval(self.model(mx.array(ids[0][:n])[None], cache=cache))
        assert can_trim_prompt_cache(cache)
        for x in ids:
            logits = self.model(mx.array(x[n:])[None], cache=cache)[0, -1]
            out.append(mx.softmax(logits[mx.array(self.answers)].astype(mx.float32))[0].item())
            trim_prompt_cache(cache, len(x) - n)
        mx.clear_cache()
        return out


def plain(text):
    return ' ' + ' '.join(re.findall(r'[a-z0-9]+', text.lower().replace('\u2019', '').replace("'", ''))) + ' '


def stated(jobs, judge, exact=True):
    """Score of each statement for each (text, statements) job. Word-for-word copies score 1 unless exact is False.
    Answers are saved as they come, so a stopped run continues where it was."""
    path = OUT / 'judged.jsonl'
    saved, out = read_jsonl(path), []
    for n, (text, st) in enumerate(jobs, 1):
        copied = [exact and plain(s) in plain(text) for s in st]
        ask = [s for s, c in zip(st, copied) if not c]
        p = []
        if ask:
            key = RC.sha(json.dumps([JUDGE_MODEL, JUDGE, text, ask]))
            if key not in saved:
                saved[key] = dict(key=key, p=[float(x) for x in judge(text, ask)])
                RC.append(path, saved[key])
            p = saved[key]['p']
        p = iter(p)
        out.append(np.array([1. if c else next(p) for c in copied]))
        if n % 50 == 0:
            print(f'  {n} of {len(jobs)} texts judged', flush=True)
    return out


def saved_drafts(m, cols):
    """Study 2's saved drafts for these columns: notes only (a) and light polish, where the model has them."""
    keep, ids = {'draft_notes_only': 'a', 'polish_light': 'polish'}, {c['id'] for c in cols}
    out = {}
    with open(RC.OUT / f'rewrites_{m}.jsonl') as f:
        for line in f:
            r = json.loads(line)
            if r['mode'] in keep and r['article_id'] in ids:
                out[r['article_id'], keep[r['mode']]] = r['text']
    return out


# ---------------------------------------------------------------------------- testing the scorer first

def label_items(cols):
    """Statements for the author to look for in saved notes-only drafts: 6 drafts from each of two models, 5
    statements a draft, no column used twice. Word-for-word copies are left out because they need no judgment."""
    rng, items = np.random.default_rng(SEED + 1), []
    order = iter(rng.permutation(len(cols)))
    for m in ('4b', 'gemma'):
        drafts, n = saved_drafts(m, cols), 0
        while n < LABEL_DRAFTS:
            i = int(next(order))
            c = cols[i]
            text = drafts.get((c['id'], 'a'))
            ks = [k for k, s in enumerate(c['statements']) if text and plain(s) not in plain(text)]
            if len(ks) >= LABEL_EACH:
                ks = sorted(int(k) for k in rng.choice(ks, LABEL_EACH, replace=False))
                items.append(dict(i=i, text=text, ks=ks, keys=[f'{m}|{c["id"]}|{k}' for k in ks]))
                n += 1
    return items


def cmd_label(cols, args, ask=input):
    """Show each draft and ask whether it states each statement. No score is shown."""
    path = OUT / 'labels.jsonl'
    OUT.mkdir(parents=True, exist_ok=True)
    done, items = read_jsonl(path), label_items(cols)
    total = sum(len(x['ks']) for x in items)
    print('For each statement: would a reader of the draft learn its main point, with its names, numbers and dates, even in\n'
          'different words? y = yes, n = no (missing, only the same subject, or a fact changed), u = cannot tell, q = stop.')
    for x in items:
        todo = [(k, key) for k, key in zip(x['ks'], x['keys']) if key not in done]
        if todo:
            print('\n' + '=' * 100 + '\n' + x['text'] + '\n' + '-' * 100)
        for k, key in todo:
            a = ''
            while a not in ('y', 'n', 'u', 'q'):
                a = ask(f'\n[{len(done) + 1} of {total}] {cols[x["i"]]["statements"][k]}\n  y/n/u/q: ').strip().lower()
            if a == 'q':
                return
            done[key] = dict(key=key, answer=a)
            RC.append(path, done[key])
    print('\nAll labelled. Run `check`.')


def scorer_id():
    return RC.sha(json.dumps([JUDGE_MODEL, JUDGE]))


def texts_id(cols):
    """Changes if the groups or any restated sentence changes."""
    r = read_jsonl(OUT / 'restated.jsonl')
    return RC.sha(json.dumps([[c['id'], c['half'], [r.get(f'{c["id"]}|{k}', {}).get('text') for k in range(len(c['half']))]]
                              for c in cols]))


def cmd_calibrate(cols, args, make=Judge):
    """Test the scorer where the answer is known, and test the restated passages, before any draft is written."""
    judge, restated, rng, v = make(), read_jsonl(OUT / 'restated.jsonl'), np.random.default_rng(SEED + 2), {}

    def share(jobs, exact=True):
        return float(np.mean(np.concatenate(stated(jobs, judge, exact)) > .5))

    # The first two switch off the word-for-word rule, so that they test the model itself.
    v['original'] = share([(c['full'], c['statements']) for c in cols], exact=False)
    jobs = []
    for m in ('4b', 'gemma'):
        d = saved_drafts(m, cols)
        jobs += [(d[c['id'], 'polish'], c['statements']) for c in cols if (c['id'], 'polish') in d]
    v['polish'] = share(jobs, exact=False)
    cut = []
    for c in cols:
        for k in rng.choice(len(c['statements']), 4, replace=False):
            s = c['statements'][k]
            assert s in c['full']
            cut.append((c['full'].replace(s, ' '), [s]))
    v['removed'] = share(cut)
    v['other'] = share([(cols[c['donors'][0]]['full'], c['statements']) for c in cols])
    rows = []
    for i, c in enumerate(cols):
        own = stated([(restated[f'{c["id"]}|{k}']['text'], [s]) for k, s in enumerate(c['statements'])], judge)
        leak = np.zeros(len(c['statements']), bool)
        for g, other in ((1, 's2'), (2, 's1')):
            ks = [k for k, x in enumerate(c['half']) if x == g]
            for arm in (other, 'r'):
                leak[ks] |= stated([(' '.join(passages(cols, i, arm, restated)), [c['statements'][k] for k in ks])], judge)[0] > .5
        rows += [(c['id'], k, c['half'][k], bool(own[k][0] > .5), bool(leak[k])) for k in range(len(own))]
    st = pd.DataFrame(rows, columns=['id', 'k', 'half', 'restated', 'leaked'])
    st.to_parquet(OUT / 'statements.parquet')
    v['restated'], v['leaked'] = float(st.restated.mean()), float(st[st.half > 0].leaked.mean())
    items = label_items(cols)
    p = stated([(x['text'], [cols[x['i']]['statements'][k] for k in x['ks']]) for x in items], judge)
    pairs = {key: float(q) for x, ps in zip(items, p) for key, q in zip(x['keys'], ps)}
    (OUT / 'calibration.json').write_text(json.dumps(dict(scorer=scorer_id(), texts=texts_id(cols), shares=v, pairs=pairs)))
    print('Scorer tests saved. Label the 60 statements if you have not, then run `check`.')


def check_before(cols):
    """The checks that come before drafting. Prints each one; True only if all pass."""
    path = OUT / 'calibration.json'
    if not path.exists():
        print('FAIL  the scorer has not been tested; run `calibrate`')
        return False
    cal = json.loads(path.read_text())
    if cal['scorer'] != scorer_id() or cal['texts'] != texts_id(cols):
        print('FAIL  the scorer or the passages changed after they were tested; run `calibrate` again')
        return False
    v, labels, pairs = dict(cal['shares']), read_jsonl(OUT / 'labels.jsonl'), cal['pairs']
    left = [k for k in pairs if k not in labels]
    yes = [pairs[k] > .5 for k in pairs if k in labels and labels[k]['answer'] == 'y']
    no = [pairs[k] <= .5 for k in pairs if k in labels and labels[k]['answer'] == 'n']
    good = not left and min(len(yes), len(no)) >= LABEL_MIN
    if good:
        v['found'], v['absent'] = float(np.mean(yes)), float(np.mean(no))
    for name in [x for x in BEFORE if x in v]:
        bar, least, text = BEFORE[name]
        ok = v[name] >= bar if least else v[name] <= bar
        good = good and ok
        print(f'{"pass" if ok else "FAIL"}  {text}, {"at least" if least else "at most"} {bar:.0%}: {v[name]:.1%}')
    if left:
        print(f'FAIL  {len(left)} statements still to be labelled; run `label`')
    elif 'found' not in v:
        print(f'FAIL  the labels hold {len(yes)} found and {len(no)} not found; each needs at least {LABEL_MIN}')
    return bool(good)


def cmd_score(cols, args, make=Judge):
    judge, rows = make(), []
    for m in args.models:
        text = {(r['id'], r['arm']): r['text'] for r in read_jsonl(OUT / f'drafts_{m}.jsonl').values()}
        jobs, meta = [], []
        for c in cols:
            ks = [k for k, g in enumerate(c['half']) if g > 0]
            wrong = cols[c['donors'][0]]['id']
            for arm, key in [(a, (c['id'], a)) for a in args.arms] + [('mismatch', (wrong, 'r'))]:
                if key in text:
                    jobs.append((text[key], [c['statements'][k] for k in ks]))
                    meta.append((c['id'], arm, ks, len(text[key].split())))
        for (cid, arm, ks, n), p in zip(meta, stated(jobs, judge)):
            rows += [(m, cid, arm, k, float(x), n) for k, x in zip(ks, p)]
        print(f'{m}: {len(jobs)} drafts scored', flush=True)
    pd.DataFrame(rows, columns=['model', 'id', 'arm', 'k', 'p', 'draft_words']).to_parquet(OUT / 'scores.parquet')


# -------------------------------------------------------------------------------------------- analysis

def load_scores():
    s = pd.read_parquet(OUT / 'scores.parquet').merge(pd.read_parquet(OUT / 'statements.parquet'), on=['id', 'k'], validate='m:1')
    return s.assign(kept=(s.p > .5).astype(float))


def cmd_check(cols, args):
    good = check_before(cols)
    if not (OUT / 'scores.parquet').exists():
        print('\nReady to draft.' if good else '\nNot ready to draft.')
        return False
    s = load_scores()
    wrong = s[s.arm == 'mismatch'].kept.mean()
    want = s[s.arm.isin(ARMS)].groupby(['model', 'id']).arm.nunique()
    complete = bool(len(want) == len(MODELS) * len(cols) and (want == len(ARMS)).all())
    print(f'{"pass" if wrong <= MISMATCH else "FAIL"}  notes "found" in another column\'s draft, at most {MISMATCH:.0%}: {wrong:.1%}')
    print('pass' if complete else 'FAIL', ' every column has every arm in every model')
    return bool(good and wrong <= MISMATCH and complete)


def table(s):
    """One row per model, column and note: kept under r and d, when restated, and when only the other group was."""
    w = s[s.arm.isin(ARMS)].pivot(index=['model', 'id', 'k', 'half', 'restated', 'leaked'], columns='arm', values='kept').reset_index()
    first = w.half == 1
    return w.assign(told=np.where(first, w.s1, w.s2), untold=np.where(first, w.s2, w.s1))


def contrast(w, a, b, boot=BOOT):
    """Percentage-point change a minus b, resampling whole columns."""
    g = w.assign(x=w[a] - w[b]).groupby('id').x.agg(['sum', 'size']).to_numpy(float)
    i = np.random.default_rng(SEED).integers(len(g), size=(boot, len(g)))
    t = g[i].sum(1)
    d = 100 * t[:, 0] / t[:, 1]
    return 100 * g[:, 0].sum() / g[:, 1].sum(), *np.percentile(d, [2.5, 97.5])


def verdict(crowd, crowd_d, told_low, by_model):
    if told_low <= 0:
        return 'UNCLEAR: restating a note did not clearly raise its survival, so the test did not work as built'
    if crowd >= 0:
        return 'STOP: no sign that repetition crowds out the other notes'
    if crowd <= GO and crowd_d < 0 and sum(x < 0 for x in by_model) >= 2:
        return 'GO: run the full study'
    return 'UNCLEAR: too small or too uneven to justify the full study'


def cmd_analyze(cols, args):
    if not cmd_check(cols, args):
        sys.exit('A check failed or is missing. No result is shown.')
    s = load_scores()
    w = table(s)
    clean = w[~w.leaked]
    f = lambda t: f'{t[0]:+.1f} ({t[1]:+.1f} to {t[2]:+.1f})'
    print(f'\n{clean.id.nunique()} columns, {clean.groupby(["id", "k"]).ngroups} notes; points, 95% interval')
    crowd, crowd_d = contrast(clean, 'untold', 'r'), contrast(clean, 'untold', 'd')
    told = contrast(clean[clean.restated], 'told', 'r')
    print('kept when passages are on topic but repeat no note:', f'{clean.r.mean():.1%}')
    print('CROWDING OUT, other notes repeated minus on-topic control:', f(crowd))
    print('other notes repeated minus unrelated passages:', f(crowd_d))
    print('on-topic control minus unrelated passages:', f(contrast(clean, 'r', 'd')))
    print('repeated notes minus on-topic control:', f(told))
    by = {m: contrast(x, 'untold', 'r') for m, x in clean.groupby('model')}
    for m, t in by.items():
        print(f'   {m}: crowding out {f(t)}')
    print('with notes the passages already state kept in:', f(contrast(w, 'untold', 'r')))
    size = s[s.arm.isin(ARMS)].drop_duplicates(['model', 'id', 'arm']).groupby('arm').draft_words.mean()
    print('mean draft words by arm:', {a: round(float(size[a])) for a in ARMS})
    print('\n' + verdict(crowd[0], crowd_d[0], told[1], [t[0] for t in by.values()]))


def closeness(cols, restated):
    """Word overlap (TF-IDF cosine) between the notes and passages that do not repeat them, by arm."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    v, out = TfidfVectorizer(stop_words='english', sublinear_tf=True).fit([s for c in cols for s in c['statements']]), {}
    for name, arms in (('other notes repeated', ('s2', 's1')), ('on-topic control', ('r', 'r')), ('unrelated', ('d', 'd'))):
        x = [(v.transform([s for s, h in zip(c['statements'], c['half']) if h == g]) @
              v.transform([' '.join(passages(cols, i, a, restated))]).T).toarray().mean()
             for i, c in enumerate(cols) for g, a in zip((1, 2), arms)]
        out[name] = round(float(np.mean(x)), 3)
    return out


def cmd_plan(cols, args):
    n = [len(c['statements']) for c in cols]
    fake = {f'{c["id"]}|{k}': dict(text=s) for c in cols for k, s in enumerate(c['statements'])}
    words = {a: np.mean([sum(len(p.split()) for p in passages(cols, i, a, fake)) for i in range(len(cols))]) for a in args.arms}
    for i, c in enumerate(cols):
        for a in args.arms:
            build_prompt(c, passages(cols, i, a, fake), keep=a.startswith('k'))
    shrink = np.mean([c['words'] / c['col'].kept_words for c in cols])
    top = sum(SECONDS[m] for m in args.models) * len(args.arms) * len(cols) / 3600
    tested = sum(g > 0 for c in cols for g in c['half'])
    print(f'{len(cols)} {CAMPUS} columns, {sum(n)} statements ({np.mean(n):.1f} a column, {min(n)} to {max(n)})')
    print(f'{tested} are given as notes and tested, {sum(n) - tested} are held back; '
          f'drafts of about {np.mean([c["words"] for c in cols]):.0f} words')
    print('mean passage words by arm (from the original sentences):', {a: round(float(x)) for a, x in words.items()})
    print('closeness of the passages to the notes they do not repeat:', closeness(cols, fake))
    print(f'{len(args.models) * len(args.arms) * len(cols)} drafts, about {top * shrink:.1f} GPU-hours if time shrinks with '
          f'length, {top:.1f} at most')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('command', choices=['plan', 'restate', 'calibrate', 'label', 'draft', 'score', 'check', 'analyze'])
    ap.add_argument('--models', nargs='+', default=MODELS, choices=MODELS)
    ap.add_argument('--arms', nargs='+', default=ARMS, choices=ARMS + EXTRA_ARMS)
    args = ap.parse_args()
    if args.command in ('restate', 'calibrate', 'draft', 'score'):
        refuse_if_busy()
        OUT.mkdir(parents=True, exist_ok=True)
    globals()['cmd_' + args.command](load_columns(), args)


if __name__ == '__main__':
    main()
