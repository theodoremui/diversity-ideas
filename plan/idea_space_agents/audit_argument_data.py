"""Reproduce the structural checks and word-count baselines. Public data only."""

import json, csv, subprocess, collections, itertools, io

C = collections.Counter


def get(url):
    return subprocess.check_output(["curl", "-fsSL", "--retry", "2", url]).decode(
        "utf-8-sig"
    )


def p(n):
    return json.loads(
        get(
            "https://raw.githubusercontent.com/CogComp/perspectrum/b42c27b85f20f2a35c0a0895698fa242ccf160ab/data/dataset/"
            + n
            + "_v1.0.json"
        )
    )


norm = lambda x: " ".join(x.lower().split())
data = p("perspectrum_with_answers")
split = p("dataset_split")
pool = {x["pId"]: x for x in p("perspective_pool")}
sets = collections.defaultdict(set)
for c in data:
    for group in c["perspectives"]:
        sets[split[str(c["cId"])]].update(group["pids"])
print(
    "perspective IDs shared",
    [(a, b, len(sets[a] & sets[b])) for a, b in itertools.combinations(sets, 2)],
)
print("test overlaps", len(sets["test"]), len(sets["test"] & sets["train"]))
print(
    "multi-cluster",
    sum(
        (lambda a: len(a) != len(set(a)))(
            [i for g in c["perspectives"] for i in g["pids"]]
        )
        for c in data
    ),
)
for phase in ["train", "test"]:
    stats = C()
    for c in data:
        if split[str(c["cId"])] != phase:
            continue
        for g, h in itertools.combinations_with_replacement(c["perspectives"], 2):
            if g["stance_label_3"] != h["stance_label_3"]:
                continue
            for i, j in (
                itertools.combinations(g["pids"], 2)
                if g is h
                else itertools.product(g["pids"], h["pids"])
            ):
                stats[
                    g is h, sum(pool[x]["source"] == "paraphrase" for x in (i, j))
                ] += 1
    print(phase, stats)
u = "https://huggingface.co/datasets/NLP-Debater-Project/IBM-Debater-ArgKP/resolve/48706e70cf131a77a57dd83801185a5ff2423975/ArgKP_combined.csv"
d = list(csv.DictReader(io.StringIO(get(u))))
print(
    len(d),
    C(x["label"] for x in d),
    len(set(x["topic"] for x in d)),
    len(set(x["argument"] for x in d)),
    len(set(x["key_point"] for x in d)),
)
print(
    "cross exact",
    len(
        set(norm(x["argument"]) for x in d)
        & set(norm(x["text"]) for x in pool.values())
    ),
)
groups = collections.defaultdict(list)
for x in d:
    groups[(x["topic"], x["stance"], x["argument"])].append(x["label"])
print("positive matches", C(sum(l == "1" for l in y) for y in groups.values()))

print("overlap train or dev", len(sets["test"] & (sets["train"] | sets["dev"])))
print(
    "test claims with train ID",
    sum(
        bool({i for g in c["perspectives"] for i in g["pids"]} & sets["train"])
        for c in data
        if split[str(c["cId"])] == "test"
    ),
)
extra = {x["topic"] for x in d if x["label"] == "-1"}
for more in [False, True]:
    z = [x for x in d if (x["topic"] in extra) == more]
    print(
        "topics with undecideds?",
        more,
        len(set(x["topic"] for x in z)),
        C(x["label"] for x in z),
        C(
            sum(l == "1" for l in y)
            for k, y in groups.items()
            if (k[0] in extra) == more
        ),
    )
used = {norm(pool[i]["text"]) for i in sets["dev"] | sets["train"]}
num = C()
import re, math, statistics


def sim(a, b):
    x, y = [C(re.findall(r"\w+", norm(t))) for t in (a, b)]
    den = math.sqrt(sum(k * k for k in x.values()) * sum(k * k for k in y.values()))
    return sum(v * y[t] for t, v in x.items()) / den if den else 0.0


def rank(a, b, c):
    u, v = sim(a, b), sim(a, c)
    return 1.0 if u > v else 0.5 if u == v else 0.0


scores = []
for c in sorted(data, key=lambda c: c["cId"]):
    if split[str(c["cId"])] != "test":
        continue
    count = C(norm(pool[i]["text"]) for g in c["perspectives"] for i in g["pids"])
    for a, b in itertools.permutations(c["perspectives"], 2):
        if a["stance_label_3"] != b["stance_label_3"]:
            continue

        def ids(g):
            return [
                i
                for i in g["pids"]
                if (t := norm(pool[i]["text"])) and count[t] == 1 and t not in used
            ]

        choices = [
            (i, j, k)
            for i, j in itertools.permutations(ids(a), 2)
            for k in ids(b)
            if pool[j]["source"] == pool[k]["source"]
        ]
        if choices:
            scores.append(rank(*(pool[i]["text"] for i in choices[0])))
            num["claims"] += 1
            used.update(norm(pool[i]["text"]) for i in choices[0])
            break
print("greedy matched triplet support", num)

print("perspectrum lexical", C(scores), statistics.mean(scores))
arg = collections.defaultdict(lambda: collections.defaultdict(list))
for x in d:
    arg[x["topic"], x["stance"], x["argument"]][x["label"]].append(x["key_point"])
for more in [False, True]:
    results = collections.defaultdict(list)
    for (topic, side, a), labels in arg.items():
        if (topic in extra) != more or not labels["1"] or not labels["0"]:
            continue
        results[topic].append(
            statistics.mean(
                rank(a, b, c) for b, c in itertools.product(labels["1"], labels["0"])
            )
        )
    print(
        "argkp with undecided topics?",
        more,
        "topics",
        len(results),
        "valid arguments",
        sum(map(len, results.values())),
        "macro",
        statistics.mean(statistics.mean(x) for x in results.values()),
    )

# How often can the same anchor be tested with easy and misleading foils?
# This second eligibility scan excludes train/dev text but allows test-test reuse.
excluded = {norm(pool[i]["text"]) for i in sets["dev"] | sets["train"]}
avail = C()
for claim in data:
    if split[str(claim["cId"])] != "test":
        continue
    gs = claim["perspectives"]
    cnt = C(norm(pool[i]["text"]) for g in gs for i in g["pids"])
    valid = [
        [
            i
            for i in g["pids"]
            if cnt[norm(pool[i]["text"])] == 1 and norm(pool[i]["text"]) not in excluded
        ]
        for g in gs
    ]
    conditions = set()
    for ai, anchor in enumerate(gs):
        for i, j in itertools.permutations(valid[ai], 2):
            options = {
                rank(pool[i]["text"], pool[j]["text"], pool[k]["text"])
                for bi, b in enumerate(gs)
                if bi != ai and b["stance_label_3"] == anchor["stance_label_3"]
                for k in valid[bi]
                if pool[k]["source"] == pool[j]["source"]
            }
            if options:
                conditions.add("any")
            if 0 in options:
                conditions.add("misleading")
            if 0 in options and 1 in options:
                conditions.add("both")
    avail.update(conditions)
print("PERSPECTRUM claim coverage by foil type", avail)

for more in [False, True]:
    support = C()
    for (topic, side, a), labels in arg.items():
        if (topic in extra) != more:
            continue
        if any({0.0, 1.0} <= {rank(a, b, c) for c in labels["0"]} for b in labels["1"]):
            support[topic] += 1
    print(
        "ArgKP with undecided topics?",
        more,
        "both foils",
        sum(support.values()),
        "topics",
        len(support),
    )
