"""Do the chosen columns obey study_q_rules.md? Totals only. CPU, seconds. Run after study_q.py prepare."""
import collections, sys
sys.path.insert(0, 'plan/study_optimization')
import pandas as pd, study_q as Q
cols = Q.load_columns(); core = [c for c in cols if c['group'] == 'core']; used = set(Q.RC.load_sample().article_id); U = {c: Q.campus_names(c) for c in Q.CAMPUSES}
assert len({c['article_id'] for c in cols}) == len(cols) and not {c['article_id'] for c in cols} & used
assert all(2016 <= c['year'] <= 2021 for c in cols) and all(p['date'] < '2022' for c in cols for a in 'CD' for p in c[a] or [])
for c in core:
    t = [p['text'] for a in 'CD' for p in c[a]]; assert len(c['own']) >= 2 and Q.own_names(c['notes'], c['title'], t, U[c['campus']]) == c['own']
    assert len(c['C']) == len(c['D']) == 5 and not {p['article_id'] for p in c['C']} & {p['article_id'] for p in c['D']} and c['article_id'] not in {p['article_id'] for a in 'CD' for p in c[a]}
    assert not any(Q.content_words(p['text']) & Q.content_words(c['title']) for p in c['D']) and [p['desk'] for p in c['C']] == [p['desk'] for p in c['D']]
print('all rules hold for', len(core), 'core columns; by campus and year:', dict(sorted(collections.Counter((c['campus'], c['year']) for c in core).items())))
print('own names a column:', pd.Series([len(c['own']) for c in core]).describe().round(1).to_dict())
for p in Q.CAMPUSES: print(p, 'own names', sum(len(c['own']) for c in core if c['campus'] == p))
