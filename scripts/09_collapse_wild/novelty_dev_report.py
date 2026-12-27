"""Check the Dec 25 novelty rules on Cornell development data before the novelty commit.

It reads Cornell text, Dartmouth text to 2021 as the placebo record, and the two Cornell development label
files. It opens no test-label file. It prints and saves totals only.

    labels         the 140 labelled items under the committed cutoffs, scored on the shown name alone (as the
                   cutoffs were fitted) and under the two-entity rule, through b1_arm
    pieces         a pilot of 100 columns and 100 campus news stories from 2018 to 2021: counts, routes, how
                   many statements repeat within a piece, first-person experience, and speed
    corroboration  the share of the pilot's new statements that later staff news supports, with two controls:
                   paraphrases of a later news sentence (should be supported) and the pilot's statements
                   compared with news about a different entity (should not be)

Output: novelty/dev_report_cornell.json. About 5 minutes on the Apple GPU.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/novelty_dev_report.py
"""
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))

import draw_labels as DL  # noqa: E402
import novelty_cornell as NC  # noqa: E402
from verifier_cornell import NLI  # noqa: E402
from src.collapse_wild import entity_novelty as NV  # noqa: E402
from src.collapse_wild.article_cleaning import writer_key  # noqa: E402
from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402
from src.collapse_wild.local_grounding import candidate_hits  # noqa: E402

CFG = NV.NOVELTY_CONFIG
CUTS = dict(t_excess=CFG['t_excess'], t_trigram=CFG['t_trigram'], number_rule=CFG['number_rule'])
N_PIECES, N_CONTROL = 100, 150


def main():
    t0 = time.time()
    p, _, lists, store, types = NC.campus_store('cornell', 2026)
    _, _, _, pstore, ptypes = NC.campus_store(NC.PLACEBO['cornell'], 2021)
    store.build_trigram_index()
    enc, df = NV.Encoder(CFG['encoder']), p['df']
    import spacy
    nlp = spacy.load('en_core_web_sm')
    print(f'stores and models in {time.time() - t0:.0f} s', flush=True)

    def features(i, text, names, key):
        return [NV.statement_features(text, p['ents'][i], n, df.date.iat[i], store, enc, pstore, types, ptypes,
                                      exclude_article=df.article_id.iat[i], seed_key=f'{key}|{n}') for n in names]

    rep = {}
    # ---- labels
    rows = []
    for name in ('novelty_dev', 'novelty_dev_opinion2'):
        key = pd.read_parquet(DERIVED / 'labels' / f'{name}_key.parquet')
        lab = pd.read_csv(DERIVED / 'labels' / f'{name}_labels.csv').groupby('id').last()['label']
        for r in key.to_dict('records'):
            i, text = int(r['row']), p['sents'][int(r['row'])][int(r['j'])]
            names = sorted(candidate_hits([text], lists.get(int(df.year.iat[i]), frozenset()))[0] | {r['name']})
            fs = features(i, text, names, r['id'])
            one = NV.decide_sentence([fs[names.index(r['name'])]], **CUTS)
            every = NV.decide_sentence(fs, **CUTS)
            rows.append(dict(label=lab[r['id']], desk=r['desk'], stratum=r['stratum'], n=len(names),
                             one=one['new'], one_s=one['score'], every=every['new'], every_s=every['score']))
    d = pd.DataFrame(rows)
    rep['labels'] = dict(items=len(d), two_or_more_names=int((d.n > 1).sum()),
                         decisions_changed=int((d.one != d.every).sum()),
                         changed_by_label=d[d.one != d.every].label.value_counts().to_dict())
    for cut, g in [('all', d), ('follow_ups', d[d.stratum == 'boundary']), ('opinion', d[d.desk == 'opinion']),
                   ('news', d[d.desk == 'news'])]:
        for rule in ('one', 'every'):
            rep['labels'][f'{cut}|{rule}'] = NV.b1_arm(g.label, g[f'{rule}_s'], g[rule])
    print(json.dumps(rep['labels'], indent=1), flush=True)

    # ---- pieces
    rng = DL.rng_for('novelty_dev_report')
    pieces, new_rows = [], []
    for desk in ('opinion', 'news'):
        pool = DL.scored(df, NC.YEARS, desk)
        t1, scored = time.time(), 0
        for i in np.sort(rng.choice(pool, N_PIECES, replace=False)):
            ss, out = p['sents'][i], []
            for j, h in enumerate(candidate_hits(ss, lists.get(int(df.year.iat[i]), frozenset()))):
                if not h:
                    continue
                r = NV.decide_sentence(features(i, ss[j], sorted(h), f'{df.article_id.iat[i]}|{j}'), **CUTS)
                exp = ' I ' in f' {ss[j]} ' and any(types[n][1] == 'campus' for n in h)
                masked = NV.mask_sentence(ss[j], p['ents'][i], store.names)
                out.append(dict(r, text=ss[j], names=h, vec=enc([masked])[0],
                                experience=bool(exp and NV.is_experience(nlp(ss[j]), True))))
                scored += r['n_names']
            c = NV.piece_counts(out, len(ss), df.words.iat[i])
            pieces.append(dict(c, desk=desk))
            piece = dict(text=' '.join(ss), names=set().union(*[s['names'] for s in out]) if out else set(),
                         writers={writer_key(a) for a in df.authors.iat[i]} - {None}, bylines=list(df.authors.iat[i]))
            new = NV.distinct_statements([s for s in out if s['new'] and not s['experience']])
            new_rows += [dict(i=i, desk=desk, s=s, piece=piece) for s in new]
        rep[f'seconds_per_name_{desk}'] = round((time.time() - t1) / max(scored, 1), 3)
    q = pd.DataFrame(pieces)
    for desk, g in q.groupby('desk'):
        t = g.drop(columns='desk').sum()
        rep[f'pieces_{desk}'] = dict(t.astype(int).to_dict(), pieces=len(g),
                                     new_per_1000_words=round(1000 * t.n_new / t.words, 2),
                                     yield_sentences=round(t.n_new_sentences / t.eligible, 3),
                                     repeats_dropped=int(t.n_new_sentences - t.n_new))
        print(desk, json.dumps(rep[f'pieces_{desk}']), flush=True)

    # ---- corroboration
    nli = NLI('deberta', enc.device)
    writers = [{writer_key(a) for a in au} - {None} for au in df.authors]
    ln = NV.LaterNews(store, writers, df.date.max())
    dates = pd.concat([df.date.loc[DL.scored(df, NC.YEARS, k)] for k in ('opinion', 'news')])
    k_art = ln.thinnest(dates)
    rep['corroboration'] = dict(articles_per_piece=k_art)
    by_type = collections.defaultdict(list)
    for n in sorted(store.index):
        by_type[types[n]].append(n)
    for desk in ('opinion', 'news'):
        got, ctl, why = [], [], collections.Counter()
        for r in [x for x in new_rows if x['desk'] == desk]:
            i, s, names = r['i'], r['s'], sorted(r['s']['names'])
            a = dict(date=df.date.iat[i], piece=r['piece'], encoder=enc, nli=nli, k_articles=k_art,
                     seed_key=df.article_id.iat[i])
            c = ln.corroborate(s['text'], p['ents'][i], names, **a)
            got.append(c)
            why.update(c['exclusions'])
            other = [n for n in by_type[types[names[0]]] if n not in s['names']]
            if other:
                ctl.append(ln.corroborate(s['text'], p['ents'][i], [other[int(rng.integers(len(other)))]], **a))
        rep['corroboration'][desk] = dict(
            statements=len(got), mentioned=round(float(np.mean([c['mentioned'] for c in got])), 3),
            supported=round(float(np.mean([c['supported'] for c in got])), 3), articles_excluded=dict(why),
            other_entity_supported=round(float(np.mean([c['supported'] for c in ctl])), 3))
    para = [r for r in NC.statements_paraphrases(p, lists) if r['desk'] == 'news'][:N_CONTROL]
    nobody = dict(text='', names=set(), writers=set(), bylines=[])
    c = [ln.corroborate(r['text'], p['ents'][r['row']], [r['name']], r['date'] - pd.Timedelta(days=2), nobody, enc,
                        nli, 10**9, r['key']) for r in para]
    c = [x for x in c if x is not None]
    rep['corroboration']['paraphrase_of_later_news'] = dict(
        n=len(c), supported=round(float(np.mean([x['supported'] for x in c])), 3))
    print(json.dumps(rep['corroboration'], indent=1), flush=True)
    rep.update(config=CFG, statement=NV.STATEMENT, later=NV.LATER, seconds=round(time.time() - t0))
    (DERIVED / 'novelty' / 'dev_report_cornell.json').write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k.startswith('seconds')}))


if __name__ == '__main__':
    main()
