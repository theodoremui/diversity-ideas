"""Does study Q's scorer give the saved scores? It rescores the saved core drafts of UT Austin and Cornell with study_q.score_table and compares
own names and proposal 09's distinct-name count with the saved values. Totals only. CPU, about two minutes. Run after masking.py."""
import json, pickle, shutil, sys, tempfile
sys.path.insert(0, 'plan/study_optimization')
import numpy as np, pandas as pd, study_q as Q
R = Q.DERIVED / 'rewrites'; MODE = dict(A='draft_notes_only', C='draft_record_outside')
s = Q.RC.load_sample().set_index('article_id'); q = pd.read_parquet(Q.HERE / 'local/columns.parquet'); z = pd.read_parquet(R / 'rewrite_scores_v8.parquet')
P = json.load(open(R / 'draft_passages.json'))['columns']; X = {}; N = {}
for m in Q.MODELS:
    for r in map(json.loads, open(R / f'rewrites_{m}.jsonl')):
        X[m, r['article_id'], r['mode']] = r['text']
        if r['mode'] == MODE['A']: N[r['article_id']] = r['notes']
cols = []
for c in Q.CAMPUSES:
    U, k = Q.campus_names(c), q[(q.campus == c) & (q.own >= 2)].drop_duplicates('a').set_index('a').own
    for a, n in k.items():
        o = s.loc[a]; own = Q.own_names(Q.RC.notes_from_spans(o.kept_paragraphs, N[a]), P[a]['query'], [x['text'] for v in ('record', 'outside') for x in P[a][v]], U)
        cols.append(dict(article_id=a, campus=c, group='core', year=int(o.year), words=len('\n\n'.join(o.kept_paragraphs).split()), own=own, saved=n))
print('own-name lists of the saved size:', sum(len(c['own']) == c['saved'] for c in cols), 'of', len(cols))
with tempfile.TemporaryDirectory() as d:
    shutil.copy(R / 'cache_en_core_web_trf.pkl', d)
    T = Q.score_table(cols, {(m, c['article_id'], a): X[m, c['article_id'], v] for m in Q.MODELS for c in cols for a, v in MODE.items() if (m, c['article_id'], v) in X}, d)
gap, n = {}, 0
for i, c in enumerate(cols):
    h = z[(z.article_id == c['article_id']) & (z['mode'] == 'original')].iloc[0]; gap.setdefault('human count', []).append(abs(T[i, 0, Q.F['qO']] - h.qd)); gap.setdefault('human words', []).append(abs(T[i, 0, Q.F['wO']] - h.words))
    for j, m in enumerate(Q.MODELS):
        for a, v in MODE.items():
            if (m, c['article_id'], v) not in X: continue
            r = z[(z.article_id == c['article_id']) & (z['mode'] == v) & (z.model_key == m)].iloc[0]; o = q[(q.a == c['article_id']) & (q.m == m)].iloc[0]; n += 1
            gap.setdefault('count', []).append(abs(T[i, j, Q.F['q' + a]] - r.qd)); gap.setdefault('words', []).append(abs(T[i, j, Q.F['w' + a]] - r.words)); gap.setdefault('own kept', []).append(abs(T[i, j, Q.F['o' + a]] - o['o' + a]))
print(n, 'drafts; largest difference from the saved value:', {k: float(np.max(v)) for k, v in gap.items()})
