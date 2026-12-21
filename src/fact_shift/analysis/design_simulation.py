"""Design calculations. Simulated detections are never checkpoint measurements."""

import numpy as np
import pandas as pd
from scipy.stats import t

from src.fact_shift.analysis.checkpoint_counts import CELL, assertions, effects, gaps, rates

EVENTS = 64
CRIT = t.ppf(0.9875, EVENTS - 1)


def _margin(x):
    return CRIT * x.std(axis=1, ddof=1) / np.sqrt(EVENTS)


def _positive(x):
    return x.mean(axis=1) - _margin(x) > 0


def v2_simulation():
    """Replay the proposal in full. Even the order of the random draws matters."""
    rng = np.random.default_rng(2027)
    runs = 2_000

    def simulated_distance(g):
        p = np.array([0.40, 0.40, 0.25, 0.20])
        shift = np.array([g, -g, 0, 0]) / 2
        size = (2, runs, EVENTS, 4)
        a = rng.binomial(half, p + shift, size) / half
        b = rng.binomial(half, p - shift, size) / half
        return ((a[0] - b[0]) * (a[1] - b[1])).mean(axis=-1)

    def rate(p):
        return rng.binomial(draws, p, (runs, EVENTS)) / draws

    rows = []
    for draws in (32, 64):
        half = draws // 2
        for gap, error in [(0.20, 0.10), (0.15, 0.15), (0.10, 0.20)]:
            narrower = _positive(simulated_distance(0.20) - simulated_distance(gap))
            more_errors = _positive(rate(error) - rate(0.10))
            rows.append(
                dict(
                    drafts=draws,
                    gap=gap,
                    false_rate=error,
                    runs=runs,
                    convergence=narrower.mean(),
                    increase=more_errors.mean(),
                    both=(narrower & more_errors).mean(),
                )
            )
    return pd.DataFrame(rows)


def dependence(rows):
    """How far do other reasons co-occur toward the feasible extreme in each cell?

    At fixed rates p and q the overlap ranges from max(0, p+q-1) to min(p, q).
    Zero means independence. Skip pairs with no room to vary.
    """
    data = rows[~rows.exclude].copy()
    data["hit"] = assertions(data).astype(float)
    by_event = {}
    for key, part in data.groupby(CELL):
        a = part.pivot(index="attempt_id", columns="reason_id", values="hit").to_numpy()
        p = a.mean(axis=0)
        i, j = np.triu_indices(len(p), k=1)
        observed = (a[:, i] * a[:, j]).mean(axis=0)
        free = p[i] * p[j]
        maximum = np.minimum(p[i], p[j])
        minimum = np.maximum(0, p[i] + p[j] - 1)
        scale = np.where(observed > free, maximum - free, free - minimum)
        valid = scale > 0
        values = (observed[valid] - free[valid]) / scale[valid]
        by_event.setdefault(key[0], []).extend(values)
    return pd.Series({event: np.mean(xs) if xs else 0.0 for event, xs in by_event.items()})


def profiles(rows):
    """Estimate planning inputs for the primary comparison from development labels.

    A squared pooled gap is noisy. Use it only for *relative* event sizes. Set
    the mean simulated distance to the pilot's signed mean when positive.
    """
    main = rows[(rows.family == "Tulu") & (rows.chat_format == "native")]
    table = rates(main)
    profile = effects(table).set_index("event_id")[["f_sft", "d_sft"]]
    paired = gaps(table).query("stage == 'SFT'")
    squared = ((paired.gap_0 + paired.gap_1) / 2) ** 2
    strength = squared.groupby(paired.event_id).mean()
    baseline = max(0, profile.d_sft.mean())  # Only for planning probabilities.
    profile["design_d"] = strength * (baseline / strength.mean() if strength.mean() else 0)
    profile["dependence"] = dependence(main)
    return profile.reset_index()


def error_inputs(errors):
    """Keep target errors separate from those of the other reasons."""
    keep = (
        (errors.method == "templates")
        & (errors.judge == "panel")
        & (errors.family == "Tulu")
        & (errors.chat_format == "native")
    )
    grouped = errors[keep].groupby(["stage", "brief", "reason_type"])
    table = grouped[["misses", "false_alarms", "positives", "negatives"]].sum()
    table["miss"] = table.misses / table.positives
    table["alarm"] = table.false_alarms / table.negatives
    return table.reset_index()


def _pair_counts(rng, n, p, weight):
    """Sample two reason counts with marginal rates p, 1-p and dependent mentions."""
    independent = p * (1 - p)
    room = np.where(weight > 0, np.minimum(p, 1 - p) - independent, independent)
    joint = independent + weight * room
    first = rng.binomial(n, p, size=(2, *p.shape))  # half, simulated study, event
    if_first = joint / np.where(p > 0, p, 1)
    if_absent = (1 - p - joint) / np.where(p < 1, 1 - p, 1)
    second = rng.binomial(first, np.clip(if_first, 0, 1)) + rng.binomial(
        n - first, np.clip(if_absent, 0, 1)
    )
    return np.stack((first, second), axis=-1)


def _study(rng, examples, errors, drafts, delta_f, convergence):
    """Simulate one scenario across a matrix of resampled event profiles."""
    half = drafts // 2
    f, d, dependence_weight = examples

    def error(stage, brief, kind):
        row = errors.loc[stage, brief, kind]
        return row["miss"], row["alarm"]

    def observed_distance(stage, strength):
        # Two pairs of reasons with opposite gaps, centered at 1/2. Usually
        # only the first pair shifts. Their average squared gap is strength.
        values = []
        for gap in (np.sqrt(np.minimum(2 * strength, 1)), np.sqrt(np.maximum(2 * strength - 1, 0))):
            briefs = []
            for sign, brief in [(1, "supporting"), (-1, "ruling_out")]:
                counts = _pair_counts(rng, half, (1 + sign * gap) / 2, dependence_weight)
                m, a = error(stage, brief, "other")
                hits = rng.binomial(counts, 1 - m) + rng.binomial(half - counts, a)
                briefs.append(hits / half)
            gap0, gap1 = briefs[0] - briefs[1]
            values.append((gap0 * gap1).mean(axis=-1))
        return (values[0] + values[1]) / 2

    def observed_f(stage, p):
        m, a = error(stage, "ruling_out", "target")
        return rng.binomial(drafts, p * (1 - m) + (1 - p) * a) / drafts

    change_f = observed_f("DPO", f + (1 - f) * delta_f) - observed_f("SFT", f)
    change_d = observed_distance("SFT", d) - observed_distance("DPO", d * (1 - convergence))
    detect_f, detect_c = _positive(change_f), _positive(change_d)
    return dict(
        increase=detect_f.mean(),
        convergence=detect_c.mean(),
        both=(detect_f & detect_c).mean(),
        observed_f=change_f.mean(),
        observed_c=change_d.mean(),
        margin_f=np.median(_margin(change_f)),
        margin_c=np.median(_margin(change_d)),
    )


def pilot_simulation(profile, error_table, seed, delta_f, convergence, runs=2_000):
    """Resample paired event profiles, keeping judges unequal even under no change."""
    rng = np.random.default_rng(seed)
    errors = error_table.set_index(["stage", "brief", "reason_type"])
    if len(errors) != 8 or errors[["miss", "alarm"]].isna().any().any():
        raise ValueError("Pilot needs positive and negative calibration examples for each claim type")
    capacity_f, capacity_c = 1 - profile.f_sft.mean(), profile.design_d.mean()
    rows = []
    for drafts in (32, 64):
        idx = rng.integers(len(profile), size=(runs, EVENTS))
        examples = [profile[col].to_numpy()[idx] for col in ("f_sft", "design_d", "dependence")]
        for scenario, df, c in (("no change", 0, 0), ("planned", delta_f, convergence)):
            possible = bool(df <= capacity_f and c <= capacity_c)
            row = dict(
                drafts=drafts,
                runs=runs,
                scenario=scenario,
                true_f_change=df,
                true_convergence=c,
                feasible=possible,
            )
            if possible:
                # Scale changes by each event's available room. This preserves
                # the chosen population means and keeps all probabilities valid.
                row.update(
                    _study(
                        rng,
                        examples,
                        errors,
                        drafts,
                        df / capacity_f if df else 0,
                        c / capacity_c if c else 0,
                    )
                )
            rows.append(row)
    return pd.DataFrame(rows)
