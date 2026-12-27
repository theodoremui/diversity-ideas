"""Count natural changes in stance and pairwise disagreement in PERSPECTRUM."""
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

root = Path(__file__).resolve().parents[2] / "data/external/perspectrum"
claims = json.loads((root / "perspectrum_with_answers_v1.0.json").read_text())
pool = json.loads((root / "perspective_pool_v1.0.json").read_text())
texts = {p["pId"]: p["text"].lower().strip() for p in pool}


def report(normalize):
    labels = defaultdict(lambda: defaultdict(set))
    for claim in claims:
        for group in claim["perspectives"]:
            for pid in group["pids"]:
                labels[normalize(pid)][claim["cId"]].add(group["stance_label_3"])
    by_pair = defaultdict(lambda: defaultdict(set))
    repeated = flips = ambiguous = 0
    for arg, entries in labels.items():
        valid = {c: next(iter(y)) for c, y in entries.items() if len(y) == 1}
        ambiguous += len(entries) - len(valid)
        repeated += len(valid) >= 2
        flips += len(set(valid.values())) > 1
        for c, d in combinations(sorted(valid), 2):
            by_pair[c, d][valid[c] != valid[d]].add(arg)
    print("Ambiguous entries excluded", ambiguous)
    print("Arguments repeated across claims", repeated, "with both labels", flips)
    print("Claim pairs sharing any argument", len(by_pair))
    print("Claim pairs sharing at least two arguments", sum(
        sum(map(len, groups.values())) >= 2 for groups in by_pair.values()))
    mixed = [ids for ids, groups in by_pair.items() if len(groups) == 2]
    print("Claim pairs with both a flipping and a stable argument", len(mixed))
    print("Distinct four-cell comparisons", sum(
        len(by_pair[ids][True]) * len(by_pair[ids][False]) for ids in mixed))


if __name__ == "__main__":
    print("By normalized text")
    report(texts.__getitem__)
    print("By perspective ID")
    report(lambda pid: pid)
