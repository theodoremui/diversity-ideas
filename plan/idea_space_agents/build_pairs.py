"""Build the public matching experiment from PERSPECTRUM v1.0.

Uses only the three pinned public JSON files. No model calls or campus inputs.
Default output is aggregate counts. --output NEW_DIRECTORY also writes the
stimulus manifest (IDs only) and a separate answer key, for the scorer only.
"""
import argparse
import collections
import hashlib
import itertools
import json
import math
import pathlib
import re
import random
import subprocess

REV = "b42c27b85f20f2a35c0a0895698fa242ccf160ab"
BASE = f"https://raw.githubusercontent.com/CogComp/perspectrum/{REV}/data/dataset/"
SEED = 2026


def fetch(name):
    url = BASE + name + "_v1.0.json"
    return json.loads(subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--retry", "2",
         "--max-time", "45", url]))


def normalize(text):
    return " ".join(text.casefold().split())


def select(claim, pool, rng):
    # Randomize within every role, but require seven genuinely different strings.
    groups = collections.defaultdict(list)
    incidence = collections.Counter(
        normalize(pool[i]["text"]) for p in claim["perspectives"] for i in set(p["pids"]))
    for p in claim["perspectives"]:
        ids = sorted(i for i in set(p["pids"]) if incidence[normalize(pool[i]["text"])] == 1)
        rng.shuffle(ids)
        groups[p["stance_label_3"]].append(ids)
    sides = sorted(groups)
    rng.shuffle(sides)
    for side in sides:
        g = groups[side]
        big = [i for i, ids in enumerate(g) if len(ids) >= 2]
        rng.shuffle(big)
        others = list(range(len(g)))
        rng.shuffle(others)
        for a, b, c in itertools.permutations(big, 3):
            for d in others:
                if d in (a, b, c):
                    continue
                for x, y, z, t in itertools.product(
                    itertools.combinations(g[a], 2), itertools.combinations(g[b], 2),
                    itertools.combinations(g[c], 2), g[d]):
                    ids = list(x + y + z) + [t]
                    texts = {normalize(pool[pid]["text"]) for pid in ids}
                    if len(texts) == 7 and "" not in texts:
                        return side, ids, texts
    return None


def make_case(cid, side, ids, rng):
    # Internal order A1 A2 B1 B2 C1 C2 D1. Never expose roles to inference.
    letters = list("ABCDEFG")
    rng.shuffle(letters)
    aliases = dict(sorted(zip(letters, ids)))
    role = dict(zip(letters, "aabbccd"))
    def pair(i, j):
        return "".join(sorted([letters[i], letters[j]]))

    schedules = [
        [pair(0, 1), pair(2, 3)],
        [pair(0, 2), pair(1, 3)],
        [pair(0, 3), pair(1, 2)]]
    for sched in schedules:
        rng.shuffle(sched)
    rng.shuffle(schedules)
    probes = [pair(4, 5), pair(4, 6)]
    rng.shuffle(probes)
    gold = {x: int(role[x[0]] != role[x[1]])
            for x in probes + sum(schedules, [])}
    bg = set(letters[:4])
    assert all(set("".join(s)) == bg for s in schedules)
    assert all(not set(x) & bg for x in probes)
    assert sorted(gold[x] for x in probes) == [0, 1]
    assert sorted([sorted(gold[x] for x in s) for s in schedules]) == [[0,0],[1,1],[1,1]]
    assert len(gold) == 8
    return dict(claim=cid, side=side, aliases=aliases,
                schedules=schedules, probes=probes), dict(claim=cid, different=gold)


def lexical_route(row, pool):
    # Pure function of the four available statements. No cluster keys or probe text.
    def vector(alias):
        content = pool[row["aliases"][alias]]["text"]
        return collections.Counter(re.findall(r"\w+", content.casefold()))

    def cosine(pair):
        x, y = map(vector, pair)
        norm = math.sqrt(sum(v*v for v in x.values()) * sum(v*v for v in y.values()))
        return sum(x[t]*y[t] for t in x)/norm if norm else 0.0

    scores = [sum(map(cosine, s)) for s in row["schedules"]]
    return scores.index(max(scores)), scores.count(max(scores)) > 1


def natural_route(claim, pool):
    """Draw four statements without selecting a cluster pattern, equal weight per claim."""
    rng = random.Random(f"unrestricted:{SEED}:{claim['cId']}")
    entries = [(pid, j, group["stance_label_3"])
               for j, group in enumerate(claim["perspectives"])
               for pid in sorted(set(group["pids"]))]
    counts = collections.Counter(normalize(pool[i]["text"]) for i, _, _ in entries)
    sides = collections.defaultdict(list)
    for pid, label, side in entries:
        name = normalize(pool[pid]["text"])
        if name and counts[name] == 1:
            sides[side].append((pid, label))
    choices = sorted(s for s in sides if len(sides[s]) >= 4)
    if not choices:
        return None
    items = rng.sample(sides[rng.choice(choices)], 4)
    lookup = dict(zip("ABCD", items))
    schedules = [["AB", "CD"], ["AC", "BD"], ["AD", "BC"]]
    rng.shuffle(schedules)
    row = dict(aliases={k: v[0] for k, v in lookup.items()}, schedules=schedules)
    idx, _ = lexical_route(row, pool)
    same = [sum(lookup[x][1] == lookup[y][1] for x, y in schedule)
            for schedule in schedules]
    return same[idx], sum(same)


def build():
    split = fetch("dataset_split")
    data = fetch("perspectrum_with_answers")
    pool = {p["pId"]: p for p in fetch("perspective_pool")}
    assert len(data) == len(split) == 907
    assert len({c["cId"] for c in data}) == len(data)
    seen = set()
    rows, keys = [], []
    stats = {}
    for phase in ["test", "train", "dev"]:
        counts = collections.Counter()
        sides = collections.Counter()
        for c in sorted(data, key=lambda x: x["cId"]):
            cid = c["cId"]
            if split[str(cid)] != phase:
                continue
            counts["claims"] += 1
            rng = random.Random(f"{SEED}:{cid}")
            if phase != "test":
                unrestricted = natural_route(c, pool)
                if unrestricted is not None:
                    counts["unrestricted_claims"] += 1
                    counts["lexical_matches_of_two"] += unrestricted[0]
                    counts["all_matches_of_six"] += unrestricted[1]
            selected = select(c, pool, rng)
            if selected is None:
                continue
            counts["eligible"] += 1
            side, ids, texts = selected
            texts.add(normalize(c["text"]))
            if seen.intersection(texts):
                counts["overlap"] += 1
                continue
            seen.update(texts)
            row, key = make_case(cid, side, ids, rng)
            idx, tie = lexical_route(row, pool)
            if phase != "test":
                counts["lexical_ties"] += int(tie)
                selected_schedule = row["schedules"][idx]
                counts["lexical_both_same"] += int(
                    all(key["different"][edge] == 0 for edge in selected_schedule))
            rows.append(dict(split=phase, lexical_schedule=idx, **row))
            keys.append(key)
            counts["kept"] += 1
            sides[side] += 1
        stats[phase] = {**counts, **sides}
    return rows, keys, stats


def encode(records):
    return "".join(json.dumps(r, sort_keys=True) + "\n" for r in records).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=pathlib.Path)
    args = parser.parse_args()
    cases, answers, summary = build()
    print(json.dumps(summary, indent=2))
    if args.output:
        args.output.mkdir(exist_ok=False)
    for name, records in [("pairs", cases), ("scorer_only", answers)]:
        payload = encode(records)
        print(name, len(records), hashlib.sha256(payload).hexdigest())
        if args.output:
            (args.output / (name + ".jsonl")).write_bytes(payload)
