"""Tier labels for local-name list entries (plan Section 5.1, the list-free check and the tiers).

A local language model, used as it is, labels each name that enters any of a campus's lists as campus,
town, state, national or not a name. It sees the name, the campus, its paper and the earliest news
sentence that carries the name, and nothing else (no date, byline or title). The answer is read from the
model's next-token probabilities over the five labels, so one forward pass decides each name and no text
is generated. The primary list keeps campus and town names; state names form a tier reported separately.

Model: Qwen3 at 8 billion parameters (4-bit, MLX), loaded offline from the external drive. No model is
trained. Labels are appended to data/derived/09_collapse_wild/lists/<campus>_name_tiers.jsonl after every
name, so the job can be stopped and restarted. Run it while no other GPU job is running.

Usage, from the repository root (after grounding_v8.py lists has written the names to label):
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/label_names.py cornell --last-year 2026
    caffeinate -i uv run --frozen --group collapse-wild python scripts/09_collapse_wild/label_names.py dartmouth upenn utaustin --last-year 2021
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

from src.collapse_wild.archive_corpus import DERIVED
from src.collapse_wild.local_grounding import TIER_LABELS, tier_path

MODEL = 'mlx-community/Qwen3-8B-4bit'
LISTS = DERIVED / 'lists'

PLACES = {
    'cornell': ('Cornell University', 'The Cornell Daily Sun', 'Ithaca and Tompkins County', 'Ithaca', 'New York'),
    'dartmouth': ('Dartmouth College', 'The Dartmouth', 'Hanover and the Upper Valley', 'Hanover', 'New Hampshire'),
    'upenn': ('the University of Pennsylvania', 'The Daily Pennsylvanian', 'Philadelphia', 'Philadelphia', 'Pennsylvania'),
    'utaustin': ('the University of Texas at Austin', 'The Daily Texan', 'Austin and Travis County', 'Austin', 'Texas'),
    'ucsd': ('UC San Diego', 'The UCSD Guardian', 'San Diego and La Jolla', 'San Diego', 'California'),
}

PROMPT = (
    "You sort names that appear in {paper}, the student newspaper of {college}.\n\n"
    "Decide what the name refers to and choose one label:\n"
    "campus: part of the university or its community, such as a building, office, department, school, program, "
    "student group, team, campus event or course, or a person known through the university (an administrator, "
    "a professor, a student).\n"
    "town: a place, business, organization, official or event of {town} that is not part of the university.\n"
    "state: a place, office, official, law or organization of the state of {state} outside {town_short}, or of "
    "the surrounding region.\n"
    "national: anything national or international, another university, or a person, place or organization "
    "known well beyond the state.\n"
    "not_a_name: a common word or phrase, a date, a job title, or a fragment that is not a name.\n\n"
    "Name: {name}\n"
    "Sentence from the paper: {example}\n\n"
    "Answer with one word: campus, town, state, national or not_a_name."
)


def build_prompt(campus, name, example):
    college, paper, town, town_short, state = PLACES[campus]
    return PROMPT.format(paper=paper, college=college, town=town, town_short=town_short, state=state,
                         name=name, example=example or '(no sentence available)')


class Labeller:
    def __init__(self):
        import mlx.core as mx
        from mlx_lm import load
        self.mx = mx
        mx.set_cache_limit(1024 ** 3)
        self.model, self.tok = load(MODEL)
        first = [self.tok.encode(lab)[0] for lab in TIER_LABELS]
        assert len(set(first)) == len(first), 'label first tokens must differ'
        self.first = first

    def ids(self, prompt):
        text = self.tok.apply_chat_template([{'role': 'user', 'content': prompt}], add_generation_prompt=True,
                                            tokenize=False, enable_thinking=False)
        return self.tok.encode(text)

    def set_prefix(self, campus):
        """Process once the tokens every prompt for this campus starts with (the instructions), and keep
        their key-value cache; each name then needs only its own tokens. The answer is the same as from
        the full prompt, up to floating-point rounding."""
        from mlx_lm.models.cache import make_prompt_cache
        a = self.ids(build_prompt(campus, 'Alpha Hall', 'One sentence.'))
        b = self.ids(build_prompt(campus, 'Zeta Lab', 'Another sentence here.'))
        n = 0
        while n < min(len(a), len(b)) and a[n] == b[n]:
            n += 1
        n -= 1                                  # keep the last shared token out, in case it merges
        self.prefix_ids = a[:n]
        self.cache = make_prompt_cache(self.model)
        self.mx.eval(self.model(self.mx.array(self.prefix_ids)[None], cache=self.cache))

    def __call__(self, prompt):
        mx = self.mx
        ids = self.ids(prompt)
        pre = getattr(self, 'prefix_ids', None)
        if pre and ids[:len(pre)] == pre:
            from mlx_lm.models.cache import trim_prompt_cache
            rest = ids[len(pre):]
            logits = self.model(mx.array(rest)[None], cache=self.cache)[0, -1, :]
            probs = mx.softmax(logits[mx.array(self.first)].astype(mx.float32))
            mx.eval(probs)
            trim_prompt_cache(self.cache, len(rest))
        else:
            logits = self.model(mx.array(ids)[None])[0, -1, :]
            probs = mx.softmax(logits[mx.array(self.first)].astype(mx.float32))
            mx.eval(probs)
        p = probs.tolist()
        mx.clear_cache()
        return TIER_LABELS[max(range(len(p)), key=p.__getitem__)], p, len(ids)


def run(campus, last_year, lab):
    todo_path = LISTS / f'{campus}_to{last_year}_names_to_label.json'
    items = json.loads(todo_path.read_text())
    out = tier_path(campus)
    done = set()
    if out.exists():
        done = {json.loads(l)['name'] for l in out.read_text().splitlines() if l.strip()}
    items = [it for it in items if it['name'] not in done]
    lab.set_prefix(campus)
    print(f'{campus}: {len(items)} names to label ({len(done)} already labelled)', flush=True)
    t0 = time.time()
    counts = {}
    with open(out, 'a') as f:
        for k, it in enumerate(items, 1):
            prompt = build_prompt(campus, it['name'], it['example'])
            tier, p, n_tok = lab(prompt)
            f.write(json.dumps(dict(name=it['name'], tier=tier, probs=[round(x, 4) for x in p], model=MODEL,
                                    prompt_sha=hashlib.sha1(prompt.encode()).hexdigest()[:12])) + '\n')
            f.flush()
            counts[tier] = counts.get(tier, 0) + 1
            if k % 200 == 0 or k == len(items):
                rate = k / (time.time() - t0)
                print(f'  {campus}: {k}/{len(items)}, {rate:.1f} names/s, about '
                      f'{(len(items) - k) / rate / 60:.0f} min left; {counts}', flush=True)
    return counts


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('campuses', nargs='+')
    ap.add_argument('--last-year', type=int, default=2021)
    a = ap.parse_args()
    lab = Labeller()
    for c in a.campuses:
        run(c, a.last_year, lab)
