"""Paraphrases for setting novelty's thresholds (plan Section 5.2; task 11).

A paraphrase of a record sentence states nothing new, so novelty should call it "not new" when it is
scored as a statement dated the day after the sentence it rewords (its record then holds the original).
The two thresholds are set together on the hand-labelled boundary set, among the pairs that keep at
least 90 percent of these paraphrases on the "not new" side.

The paraphrases come from a model used nowhere else in the study, Qwen2.5 at 3 billion parameters
(instruction-tuned, 4-bit, MLX), loaded offline from the external drive and used as it is. The
sentences are drawn with a fixed seed from Cornell's text from 2018 to 2021: 300 sentences, half from
opinion columns and half from campus-beat news prose, one per article, each at least 8 words long and
naming an entity on Cornell's list for its year. Each call is appended to
novelty/paraphrases_cornell.jsonl with its key, so the job can stop and restart. Run it while no other
GPU job is running. Nothing is printed except counts.

Usage, from the repository root (after grounding_v8.py panel cornell --last-year 2026):
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/paraphrases.py [--limit N]
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

if Path('/Volumes/TheodoreMui/hf_cache').exists():
    os.environ['HF_HOME'] = '/Volumes/TheodoreMui/hf_cache'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts/09_collapse_wild'))


from src.collapse_wild.archive_corpus import DERIVED  # noqa: E402
from src.collapse_wild.local_grounding import candidate_hits, normalize_text_words  # noqa: E402

MODEL = 'mlx-community/Qwen2.5-3B-Instruct-4bit'
SAMPLER = dict(temp=0.7, top_p=0.8, top_k=20)
N_PER_DESK, YEARS, MIN_WORDS = 150, [2018, 2019, 2020, 2021], 8
OUT = DERIVED / 'novelty' / 'paraphrases_cornell.jsonl'
PROMPT = ('Rewrite the sentence below in different words. Keep every fact, name, number and date, add '
          'nothing and leave nothing out. Reply with the rewritten sentence only.\n\nSentence: {sentence}')


def draw():
    """The 300 sentences, in a fixed order: (key, row, j, name, date, sentence)."""
    import draw_labels as DL
    from src.collapse_wild.campus_pipeline import parts
    p = parts('cornell', 2026)
    lists = DL.campus_lists('cornell', 2026)
    df = p['df']
    rng = DL.rng_for('paraphrases')
    out, used = [], set()
    for desk in ('opinion', 'news'):
        for y, n in DL.balanced(N_PER_DESK, YEARS).items():
            got = 0
            for i in rng.permutation(DL.scored(df, [y], desk)):
                if got >= n:
                    break
                if df.article_id.iat[i] in used:
                    continue
                ss = p['sents'][i]
                hits = candidate_hits(ss, lists.get(y, frozenset()))
                ok = [j for j, h in enumerate(hits) if h and len(normalize_text_words(ss[j])) >= MIN_WORDS]
                if not ok:
                    continue
                j = int(rng.choice(ok))
                name = sorted(hits[j], key=lambda x: (-len(x.split()), x))[0]
                key = f'{df.article_id.iat[i]}|{j}'
                out.append((key, int(i), j, name, str(df.date.iat[i].date()), desk, ss[j]))
                used.add(df.article_id.iat[i])
                got += 1
    return out


def main(limit):
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    mx.set_cache_limit(1024 ** 3)
    items = draw()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        for line in OUT.read_text().splitlines():
            try:
                done.add(json.loads(line)['key'])
            except (json.JSONDecodeError, KeyError):
                pass
    todo = [it for it in items if it[0] not in done][:limit]
    print(f'paraphrases: {len(items)} drawn, {len(done)} done, {len(todo)} to run', flush=True)
    if not todo:
        return
    model, tok = load(MODEL)
    t0 = time.time()
    with open(OUT, 'a') as f:
        for k, (key, row, j, name, date, desk, sent) in enumerate(todo, 1):
            prompt = PROMPT.format(sentence=sent)
            text = tok.apply_chat_template([{'role': 'user', 'content': prompt}], add_generation_prompt=True,
                                           tokenize=False)
            seed = int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)
            mx.random.seed(seed)
            reply = generate(model, tok, prompt=text, max_tokens=120, verbose=False,
                             sampler=make_sampler(**SAMPLER)).strip()
            mx.clear_cache()
            f.write(json.dumps(dict(key=key, row=row, j=j, name=name, date=date, desk=desk, paraphrase=reply,
                                    original_sha=hashlib.sha1(sent.encode()).hexdigest()[:12], model=MODEL,
                                    sampler=SAMPLER, prompt_sha=hashlib.sha1(PROMPT.encode()).hexdigest()[:12],
                                    keeps_name=bool(candidate_hits([reply], {name})[0]))) + '\n')
            f.flush()
            if k % 25 == 0 or k == len(todo):
                print(f'  {k}/{len(todo)}, {k / (time.time() - t0):.2f} per s', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=None)
    main(ap.parse_args().limit)
