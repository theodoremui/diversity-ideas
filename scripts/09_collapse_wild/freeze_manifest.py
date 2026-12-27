"""Write the freeze manifest: what a freeze fixes, by hash (plan Section 6.3, freeze and run procedure).

The manifest records the Git commit, the two pinned archive snapshots, a SHA-256 of every frozen code file,
and a SHA-256 of every derived input the frozen run reuses (tier labels, list metadata, panels, the M and
smallest-effect files, the dry-run log). Hashes reveal no article text, so the manifest is committed with
the freeze and cited in the registration. Derived files themselves stay under data/, which Git ignores.

Usage, from the repository root:
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/freeze_manifest.py first
    uv run --frozen --group collapse-wild python scripts/09_collapse_wild/freeze_manifest.py first --check

--check recomputes every hash and reports any file that differs from the committed manifest, which is how
the frozen run confirms that it uses the frozen code and inputs.

Output: notes/ideas/09_collapse_wild/freeze/<which>_freeze_manifest.json
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.collapse_wild.archive_corpus import DERIVED, NEWS_DIR, OPINION_DIR, snapshot_id

OUT = ROOT / 'notes/ideas/09_collapse_wild/freeze'
CODE = ['src/collapse_wild/*.py', 'scripts/09_collapse_wild/*.py', 'tests/collapse_wild/*.py',
        'tests/collapse_wild/*.json', 'pyproject.toml', 'uv.lock']
CAMPUSES = ('cornell', 'dartmouth', 'upenn', 'utaustin')
DERIVED_FILES = (
    [f'lists/{c}_name_tiers.jsonl' for c in CAMPUSES]
    + ['lists/cornell_to2026_lists_meta.json', 'lists/cornell_to2026_consensus_primary.json']
    + [f'lists/{c}_to2021_lists_meta.json' for c in CAMPUSES[1:]]
    + [f'lists/{c}_to2021_consensus_primary.json' for c in CAMPUSES[1:]]
    + [f'lists/{c}_notes_names_v8.json' for c in CAMPUSES]
    + ['grounding_v8/cornell_to2026_panel.parquet']
    + [f'grounding_v8/{c}_to2021_panel.parquet' for c in CAMPUSES[1:]]
    + ['heldout/m_grounding_v8_distinct.json', 'heldout/m_grounding_v8.json',
       'rewrites/sesoi_grounding_v8.json', 'frozen/dry_run_grounding.json', 'frozen/dry_run_grounding.log']
)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True, cwd=ROOT).stdout.strip()


def build():
    code = {}
    for pattern in CODE:
        for p in sorted(ROOT.glob(pattern)):
            code[str(p.relative_to(ROOT))] = sha(p)
    derived = {}
    for rel in DERIVED_FILES:
        p = DERIVED / rel
        derived[rel] = sha(p) if p.exists() else None
    return dict(snapshots=dict(opinion=snapshot_id(OPINION_DIR), news=snapshot_id(NEWS_DIR)),
                git_commit=git('rev-parse', 'HEAD'), uncommitted=git('status', '--porcelain', '--', 'src',
                                                                     'scripts', 'tests').splitlines(),
                code=code, derived=derived)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('which', choices=['first', 'second'])
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    path = OUT / f'{a.which}_freeze_manifest.json'
    now = build()
    if a.check:
        old = json.loads(path.read_text())
        bad = [k for k in ('snapshots',) if old[k] != now[k]]
        for part in ('code', 'derived'):
            bad += [f'{part}:{k}' for k, v in old[part].items() if now[part].get(k) != v]
            bad += [f'{part}:{k} (new file)' for k in now[part] if k not in old[part]]
        print('manifest matches' if not bad else 'differs from the manifest:\n  ' + '\n  '.join(bad))
        sys.exit(1 if bad else 0)
    missing = [k for k, v in now['derived'].items() if v is None]
    if missing:
        print('missing derived files:', missing)
    if now['uncommitted']:
        print(f"note: {len(now['uncommitted'])} code files are uncommitted; commit them, then rerun this")
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(now, which=a.which, created=time.strftime('%Y-%m-%d %H:%M')), indent=1))
    print(f'wrote {path.relative_to(ROOT)}: {len(now["code"])} code files, '
          f'{sum(v is not None for v in now["derived"].values())} derived files')


if __name__ == '__main__':
    main()
