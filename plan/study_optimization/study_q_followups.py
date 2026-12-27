"""Study Q's follow-ups: whole statements, the "keep every point" instruction, and attempts to break the main result.
The rules are in study_q_followups_rules.md. This file uses study_q.py and never edits it. Totals only are printed.

From the repository root, with P="uv run --frozen --group collapse-wild python plan/study_optimization/study_q_followups.py":

    $P scorer-check        the statement scorer against the saved results (GPU, about 5 minutes; no new draft is read)
    $P stress              attempts to break the main result (CPU)
    $P statements          whole statements in the core drafts (GPU, about an hour)
    caffeinate -i $P keep  draft arm K, saving after each one; run again to go on; study_q.py stop ends it
    $P keep-status         counts only
    $P keep-score          the fix (refused until all 900 drafts exist)
    $P keep-statements     statement score for arm K

stress and statements are refused until the 2,700 core drafts exist."""
import argparse
import fcntl
import json
import signal
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study_q as Q  # noqa: E402

TAG = 'study-q-followups-2026-12'
FILES = ['study_q_followups.py', 'study_q_followups_rules.md', 'test_study_q_followups.py']
KEEP = "Keep every point in the writer's notes, including points that the passages do not mention. "
BEFORE = 'Write the full column, built on the notes'
KEEP_DRAFTS = Q.OUT / 'drafts_keep.jsonl'
NLI_MODEL, LEAST_WORDS, FOUND, WRONG_LIMIT, CLOSED = 'cross-encoder/nli-deberta-v3-base', 6, 0.5, 0.05, -3.0
ARMS = 'ACD'


def refuse_unless(ok, why):
    if not ok:
        sys.exit(why)


def tagged():
    """These rules must be in Git as they are now before any follow-up result."""
    bad = []
    for f in FILES:
        r = subprocess.run(['git', 'show', f'{TAG}:{(Q.HERE / f).relative_to(Q.ROOT)}'], cwd=Q.ROOT, capture_output=True)
        if r.returncode or r.stdout != (Q.HERE / f).read_bytes():
            bad.append(f'{f} is not in tag {TAG} as it is now')
    return bad


def core():
    """The core columns and drafts, or stop. Nothing is read from an unfinished core."""
    refuse_unless(not Q.running(), 'drafting is still running')
    cols, done = Q.load_columns(), Q.load_drafts()
    left = Q.missing_core(cols, done)
    refuse_unless(not left, f'{len(left)} core drafts are missing; no result is shown until the core is complete')
    bad = tagged() + Q.lock_problems() + Q.tag_problems()
    refuse_unless(not bad, 'not scored:\n  ' + '\n  '.join(bad))
    return [c for c in cols if c['group'] == 'core'], done


# ------------------------------------------------------------------------------------------ statements

def statements(notes):
    """The note sentences of six words or more, as the prompt shows them."""
    return [s for s in (x[2:].strip() for x in notes.split('\n') if x.startswith('- ')) if len(s.split()) >= LEAST_WORDS]


def candidates(text, wanted):
    """For each statement, the text's two closest single sentences and two closest runs of three sentences."""
    import re
    from sklearn.feature_extraction.text import TfidfVectorizer
    if not text.strip() or not wanted:
        return [[] for _ in wanted]
    ss = re.split(r'(?<=[.!?])\s+', text.strip())
    u = ss + [' '.join(ss[i:i + 3]) for i in range(max(1, len(ss) - 2))]
    v = TfidfVectorizer().fit(u + wanted)
    z = (v.transform(wanted) @ v.transform(u).T).toarray()
    return [[u[j] for j in list(np.argsort(-r[:len(ss)])[:2]) + [len(ss) + i for i in np.argsort(-r[len(ss):])[:2]]] for r in z]


def found(jobs, nli):
    """jobs is a list of (text, statements). Returns one array of yes or no per job. `nli` maps (premise,
    hypothesis) pairs to the chance that the first states the second."""
    pairs, where = [], []
    for j, (text, wanted) in enumerate(jobs):
        for k, cs in enumerate(candidates(text, wanted)):
            pairs += [(c, wanted[k]) for c in cs]
            where += [(j, k)] * len(cs)
    p, best = nli(pairs) if pairs else [], [np.zeros(len(w)) for _, w in jobs]
    for (j, k), x in zip(where, p):
        best[j][k] = max(best[j][k], x)
    return [b > FOUND for b in best]


class NLI:
    def __init__(self):
        import torch
        from sentence_transformers import CrossEncoder
        self.torch, self.model = torch, CrossEncoder(NLI_MODEL, device='mps', max_length=256)
        self.yes = next(k for k, v in self.model.config.id2label.items() if v.lower().startswith('entail'))

    def __call__(self, pairs):
        out = self.model.predict(pairs, batch_size=64, show_progress_bar=False)
        return self.torch.softmax(self.torch.tensor(out), 1)[:, self.yes].numpy()


def statement_table(cols, texts, nli, arms=ARMS):
    """column x model x kind x (statements, found in each arm, found in another column's A draft). Kind 0 is every
    statement of the writer's own, kind 1 those that hold none of the writer's own names."""
    jobs = [(' '.join(p['text'] for p in c['C'] + c['D']), statements(c['notes'])) for c in cols]
    mine = [[s for s, known in zip(st, k) if not known] for (_, st), k in zip(jobs, found(jobs, nli))]
    plain = [np.array([Q.own_kept(s, c['own']) == 0 for s in st], bool) for c, st in zip(cols, mine)]
    T = np.zeros((len(cols), len(Q.MODELS), 2, len(arms) + 2))
    for j, m in enumerate(Q.MODELS):
        jobs = [(texts[m, c['article_id'], a], mine[i]) for a in arms for i, c in enumerate(cols)]
        jobs += [(texts[m, cols[i - 1]['article_id'], 'A'], mine[i]) for i in range(len(cols))]
        for n, f in enumerate(found(jobs, nli)):
            a, i = divmod(n, len(cols))
            T[i, j, :, 0] = len(f), plain[i].sum()
            T[i, j, :, a + 1] = f.sum(), (f & plain[i]).sum()
    return T


def statement_estimates(T, campus, arms=ARMS, n=Q.RESAMPLES):
    """{kind: {statistic: (estimate, 2.5, 97.5 percentiles)}} in points, models weighted equally."""
    def stats(S):
        r = 100 * S[..., 1:] / S[..., :1]
        s = {f'found {a}': r[..., i] for i, a in enumerate(arms)} | {'found in another column': r[..., -1]}
        return s | {f'{x}-{y}': s[f'found {x}'] - s[f'found {y}'] for x, y in ('CA', 'CD', 'KA', 'KC') if x in arms and y in arms}
    rng, strata = np.random.default_rng(Q.SEED), [np.flatnonzero(campus == c) for c in np.unique(campus)]
    B = np.stack([T[Q.resample(strata, rng)].sum(0) for _ in range(n)])
    out = {}
    for k, name in enumerate(['all statements', 'statements without own names']):
        e, b = stats(T[:, :, k].sum(0)), stats(B[:, :, k])
        out[name] = {x: (float(e[x].mean()), *map(float, np.percentile(b[x].mean(-1), [2.5, 97.5]))) for x in e}
    return out


def statement_verdict(e):
    every, plain = e['all statements'], e['statements without own names']
    if every['found in another column'][0] > 100 * WRONG_LIMIT:
        return 'not used: the scorer finds too many statements in the wrong column'
    if every['C-A'][2] >= 0:
        return 'no clear loss of whole statements'
    return 'whole statements are lost, not only names' if plain['C-A'][2] < 0 else 'statements are lost, not shown apart from names'


def texts_of(done):
    return {(r['model'], r['article_id'], r['arm']): r['text'] for r in done.values()}


def show(name, res):
    (Q.OUT / f'results_{name}.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def cmd_statements(_):
    cols, done = core()
    refuse_unless(not Q.gpu_users(), 'another job holds the GPU')
    campus = np.array([c['campus'] for c in cols])
    T = statement_table(cols, texts_of(done), NLI())
    np.save(Q.OUT / 'statements.npy', T)
    e = statement_estimates(T, campus)
    show('statements', dict(verdict=statement_verdict(e), pooled=e, statements=int(T[:, 0, 0, 0].sum()),
                            by_model={m: statement_estimates(T[:, [j]], campus) for j, m in enumerate(Q.MODELS)},
                            by_campus={c: statement_estimates(T[campus == c], campus[campus == c]) for c in Q.CAMPUSES}))


def cmd_scorer_check(_):
    """Saved held-out drafts, already scored on Dec 25 with the same method, scored again with this code."""
    refuse_unless(not Q.gpu_users(), 'another job holds the GPU')
    import pandas as pd
    sys.path.insert(0, str(Q.ROOT / 'plan/claude/crowding_out/checks'))
    from common import drafts, statements as old
    nli, mode = NLI(), dict(A='draft_notes_only', C='draft_record_outside')
    for m in Q.MODELS:
        s, X, notes = drafts((m,))
        d, jobs, want = pd.read_parquet(Q.ROOT / f'plan/claude/local/rescore_{m}.parquet'), [], []
        s, rng = s[s.campus != 'cornell'], np.random.default_rng(20261225)
        pick = {}
        for a in s.index:
            st = old(s.loc[a], notes[a])
            pick[a] = [st[k] for k in sorted(rng.choice(len(st), min(6, len(st)), replace=False))]
        for a, g in d.groupby('a'):
            for arm, v in mode.items():
                jobs.append((X[m, a, v], pick[a]))
                want.append(g.sort_values('k')[arm].to_numpy() > FOUND)
        got = found(jobs, nli)
        print(m, 'decisions', sum(map(len, want)), 'different', int(sum((x != y).sum() for x, y in zip(got, want))))


# ----------------------------------------------------------------------------------- stress on the main result

def without_headline(cols, texts):
    """Own names kept when names that are also in the headline are left out: column x model x (own, A, C, D)."""
    T = np.zeros((len(cols), len(Q.MODELS), 4))
    for i, c in enumerate(cols):
        own = [n for n in c['own'] if f' {n} ' not in f" {Q.norm(c['title'])} "]
        for j, m in enumerate(Q.MODELS):
            T[i, j] = [len(own)] + [Q.own_kept(texts[m, c['article_id'], a], own) for a in ARMS]
    return T


def column_shares(T):
    """Each column's own names replaced by shares, so that every column weighs the same."""
    U = T.copy()
    for k in ('oA', 'oC', 'oD'):
        U[..., Q.F[k]] = T[..., Q.F[k]] / T[..., Q.F['own']]
    U[..., Q.F['own']] = 1
    return U


def cut_columns(cols, done):
    ids = {r['article_id'] for r in done.values() if r['cut_off']}
    return np.array([c['article_id'] in ids for c in cols])


def stress(T, campus, cut, headline, n=Q.RESAMPLES):
    """The two parts of the main test under each change. The verdict of the locked rules is not touched."""
    def line(X, c):
        e = Q.estimates(X, c, n)
        return {k: [round(x, 3) for x in (e[k][0], e[k][1], e[k][4])] for k in ('own C-A', 'count C/A', 'own C-D')}
    out = {'as in the rules': line(T, campus), 'every column equal': {k: v for k, v in line(column_shares(T), campus).items() if k != 'count C/A'}}
    out |= {f'without {m}': line(np.delete(T, j, 1), campus) for j, m in enumerate(Q.MODELS)}
    out |= {f'only {m}': line(T[:, [j]], campus) for j, m in enumerate(Q.MODELS)}
    out |= {f'only {c}': line(T[campus == c], campus[campus == c]) for c in np.unique(campus)}
    if cut.any() and not cut.all():
        out[f'without {int(cut.sum())} columns with a cut-off draft'] = line(T[~cut], campus[~cut])
    H = T.copy()
    H[..., [Q.F[k] for k in ('own', 'oA', 'oC', 'oD')]] = headline
    out['without headline names'] = {k: v for k, v in line(H, campus).items() if k != 'count C/A'}
    return out


def cmd_stress(_):
    cols, done = core()
    texts, campus = texts_of(done), np.array([c['campus'] for c in cols])
    T = Q.score_table(cols, {k: v for k, v in texts.items() if k[2] in ARMS}, Q.OUT)
    show('stress', stress(T, campus, cut_columns(cols, done), without_headline(cols, texts)))


# --------------------------------------------------------------------------------------------- the fix

def keep_prompt(col, prompt_for=Q.prompt_for):
    """The C prompt with the instruction added before the final sentence."""
    text, budget = prompt_for(col, 'C')
    assert text.count(BEFORE) == 1
    return text.replace(BEFORE, KEEP + BEFORE), budget


def keep_draft(cols, generator, stop, path=None, log=print):
    """Q.draft's own loop, with K as the only arm and the prompt above."""
    old = Q.ARMS, Q.prompt_for
    Q.ARMS, Q.prompt_for = {**old[0], 'core': ['K']}, lambda c, _: keep_prompt(c, old[1])
    try:
        return Q.draft(cols, 'core', generator, stop, path or KEEP_DRAFTS, log)
    finally:
        Q.ARMS, Q.prompt_for = old


def missing_keep(cols, done):
    return [k for c in cols for m in Q.MODELS if (k := Q.key_of(m, c, 'K')) not in done]


def cmd_keep(_):
    cols, _ = core()
    bad = Q.ready()
    refuse_unless(not bad, 'not started:\n  ' + '\n  '.join(bad))
    lock = open(Q.GPU_LOCK, 'a+')                               # the same lock, so study_q.py stop works here too
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit('study Q is already running')
    Q.STOP.unlink(missing_ok=True)
    asked = []
    for s in (signal.SIGTERM, signal.SIGINT):
        signal.signal(s, lambda *_: asked.append(1))

    def stop():
        if asked or Q.STOP.exists():
            return 'asked to stop'
        others = Q.gpu_users()
        return f'another job holds the GPU: {others}' if others else None
    keep_draft(cols, Q.RC.Generator, stop, log=lambda s: print(s, flush=True))


def keep_done():
    refuse_unless(not Q.running(), 'drafting is still running')
    cols, done = core()
    extra = Q.load_drafts(KEEP_DRAFTS)
    left = missing_keep(cols, extra)
    refuse_unless(not left, f'{len(left)} drafts of arm K are missing; the fix is not read until all exist')
    return cols, done, extra


def cmd_keep_status(_):
    raw = KEEP_DRAFTS.read_bytes().count(b'\n') if KEEP_DRAFTS.exists() else 0
    print(f'arm K: {raw} of {300 * len(Q.MODELS)} drafts;', 'running' if Q.running() else 'not running')


def keep_estimates(T, campus, n=Q.RESAMPLES):
    """T comes from Q.score_table with arm K's drafts in place of D's, so Q's D fields hold K here."""
    e = Q.estimates(T, campus, n)
    flip = lambda x: (-x[0], -x[4], -x[1])  # noqa: E731
    ends = lambda x: (x[0], x[1], x[4])  # noqa: E731
    return {'own C-A': ends(e['own C-A']), 'own K-C': flip(e['own C-D']), 'own K-A': ends(e['own D-A']), 'own kept A': ends(e['own kept A']),
            'own kept C': ends(e['own kept C']), 'own kept K': ends(e['own kept D']), 'count C/A': ends(e['count C/A']), 'count K/A': ends(e['count D/A'])}


def keep_verdict(e):
    if e['own C-A'][2] >= 0:
        return 'not read as a fix: own names did not clearly fall'
    if e['own K-C'][1] <= 0:
        return 'no clear help from the instruction'
    return 'the instruction closes the loss' if e['own K-A'][1] > CLOSED else 'the instruction helps but does not close the loss'


def borrowed_names(cols, texts, arm):
    """Mean number of the related passages' listed names in a draft, leaving out names in the notes or headline."""
    n = []
    for c in cols:
        given = f" {Q.norm(c['notes'])} {Q.norm(c['title'])} "
        names = [x for x in Q.maximal(set().union(*[set(p['names']) for p in c['C']])) if f' {x} ' not in given]
        n += [Q.own_kept(texts[m, c['article_id'], arm], names) for m in Q.MODELS]
    return float(np.mean(n))


def cmd_keep_score(_):
    cols, done, extra = keep_done()
    texts, campus = texts_of(done) | texts_of(extra), np.array([c['campus'] for c in cols])
    use = {(m, a, 'D' if arm == 'K' else arm): t for (m, a, arm), t in texts.items() if arm != 'D'}
    T = Q.score_table(cols, use, Q.OUT)
    e = keep_estimates(T, campus)
    show('keep', dict(verdict=keep_verdict(e), pooled=e, by_model={m: keep_estimates(T[:, [j]], campus) for j, m in enumerate(Q.MODELS)},
                      by_campus={c: keep_estimates(T[campus == c], campus[campus == c]) for c in Q.CAMPUSES},
                      words={a: float(T[..., Q.F[f]].mean()) for a, f in dict(A='wA', C='wC', K='wD').items()},
                      names_from_passages={a: borrowed_names(cols, texts, a) for a in 'ACK'},
                      cut_off=sum(r['cut_off'] for r in extra.values())))


def cmd_keep_statements(_):
    cols, done, extra = keep_done()
    refuse_unless(not Q.gpu_users(), 'another job holds the GPU')
    T = statement_table(cols, texts_of(done) | texts_of(extra), NLI(), arms='ACK')
    show('keep_statements', statement_estimates(T, np.array([c['campus'] for c in cols]), arms='ACK'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['scorer-check', 'stress', 'statements', 'keep', 'keep-status', 'keep-score', 'keep-statements'])
    a = ap.parse_args()
    globals()['cmd_' + a.cmd.replace('-', '_')](a)
