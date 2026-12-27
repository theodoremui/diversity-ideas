"""Would a measure that compares only pieces on the same question notice lost ideas?

Uses the saved ArgKP embeddings and the known-change corpora. Three measures, all on pairs that share a
question, each question weighted by its number of pairs:

    distance      mean cosine distance on the same question
    reader        share of same-question pairs that differ in side or reason, by the human labels
    noisy reader  the same with a reader that calls 20% of same-idea pairs different and 20% of the others the same

Also: how the usual score's reaction shrinks as the number of questions grows.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import known_change as K  # noqa: E402  (imports torch only when it has to encode)

d = K.load(); e = np.load(K.OUT / 'argkp_mpnet.npy'); rng = np.random.default_rng(K.SEED)
q = pd.factorize(d.topic)[0]; idea = pd.factorize(d.topic + '|' + d.stance.astype(str) + '|' + d.key_point)[0]
rows = []
for w in range(300):
    v, T = K.worlds(d, rng)
    for name, i in v.items():
        a, b = np.triu_indices(len(i), 1); s = q[i][a] == q[i][b]; a, b = a[s], b[s]
        diff = idea[i][a] != idea[i][b]; flip = rng.random(len(a)) < .2
        x = e[i]; rows.append((w, name, K.mpd(x), 1 - (x[a] * x[b]).sum(1).mean(), diff.mean(), (diff ^ flip).mean(), s.mean()))
r = pd.DataFrame(rows, columns=['w', 'v', 'usual score', 'distance', 'reader', 'noisy reader', 'same'])
print(f'{T} questions; {100 * r[r.v == "full"].same.mean():.1f}% of pairs share a question')
names = ['again', 'questions', 'agenda', 'sides', 'reasons', 'collapse']
print(f'{"change, percent (how often noticed)":38s}' + ''.join(f'{x:>16s}' for x in names))
for c in ('usual score', 'distance', 'reader', 'noisy reader'):
    p = r.pivot(index='w', columns='v', values=c); lo = p['full'].quantile(.05)
    print(f'{c:38s}' + ''.join(f'{100 * (p[x] / p["full"] - 1).mean():+8.1f} ({100 * (p[x] < lo).mean():3.0f}%)' for x in names))
iu = np.triu_indices(len(d), 1); cos = (e @ e.T)[iu]; same = q[iu[0]] == q[iu[1]]; si = idea[iu[0]] == idea[iu[1]]
far, near, one = 1 - cos[~same].mean(), 1 - cos[same].mean(), 1 - cos[si].mean()
print('\nIf every writer on a question made the same argument, the usual score would fall by (percent):')
print('  ' + ' | '.join(f'{T} questions {100 * (near - one) / T / (far * (1 - 1 / T) + near / T):.2f}' for T in (5, 10, 20, 50, 100, 200)))
