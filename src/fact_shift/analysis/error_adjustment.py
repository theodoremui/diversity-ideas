"""Use known claims to check target sensitivity to unequal labeling errors."""

import numpy as np
import pandas as pd

from src.fact_shift.analysis.event_intervals import GROUP

# Below 0.10, a one-point perturbation in q moves the answer by over ten points.
MIN_DENOMINATOR = 0.10


def adjusted(q, miss, alarm):
    """Invert q = p(1-m) + (1-p)f. Retain out-of-range values as diagnostics."""
    denominator = 1 - np.asarray(miss) - np.asarray(alarm)
    stable = denominator >= MIN_DENOMINATOR
    return (np.asarray(q) - alarm) / np.where(stable, denominator, np.nan)


def _ratio(a, b):
    return a / np.where(b > 0, b, np.nan)


def _pool(q, errors, indices):
    """Each sampled event brings its own attempts and all its calibration examples."""

    def total(field):
        return errors[field].to_numpy()[indices].sum(axis=-1)

    mean_q = q[indices].mean(axis=-1)
    miss = _ratio(total("misses"), total("positives"))
    alarm = _ratio(total("false_alarms"), total("negatives"))
    return mean_q, miss, alarm, adjusted(mean_q, miss, alarm)


def tipping_points(q_change, p):
    """Error-rate differences that explain a tie at common prevalence p.

    Hold the other error fixed. A stronger difference in that direction can flip
    the sign. Values outside feasible probability ranges are not evidence of bias.
    """
    if not 0 <= p <= 1:
        return np.nan, np.nan
    miss_change = -q_change / p if p > 0 else np.nan
    alarm_change = q_change / (1 - p) if p < 1 else np.nan
    return miss_change, alarm_change


def target_adjustments(frame, calibration, seed, draws=10_000):
    """One target-only check per family, format, brief and calibration source.

    The observed rates are event means. Estimate label errors separately for
    each stage and brief by pooling calibration counts within a resampled group.
    """
    cal = calibration[(calibration.judge == "panel") & (calibration.reason_type == "target")]
    results = []
    for (family, fmt), part in frame.groupby(GROUP, sort=False):
        part = part.sort_values("event_id")
        n = len(part)
        # The first row is the observed sample. Every column uses the same resamples.
        boot = np.random.default_rng(seed).integers(n, size=(draws, n))
        indices = np.vstack([np.arange(n), boot])
        selected = cal[(cal.family == family) & (cal.chat_format == fmt)]
        for method in ("templates", "insertions"):
            for brief, field in (("ruling_out", "f"), ("supporting", "v")):
                data = selected[(selected.method == method) & (selected.brief == brief)]
                row = dict(family=family, chat_format=fmt, method=method, brief=brief, n=n)
                corrected = {}
                for stage in ("sft", "dpo"):
                    errors = data[data.stage == stage.upper()].set_index("event_id", verify_integrity=True)
                    if set(errors.index) != set(part.event_id):
                        raise ValueError(
                            "Missing calibration rows. Record zero counts for unavailable cells."
                        )
                    errors = errors.loc[part.event_id]
                    q = part[f"{field}_{stage}"].to_numpy()
                    seen, m, f, p = _pool(q, errors, indices)
                    corrected[stage] = p
                    available = (errors.positives > 0) & (errors.negatives > 0)
                    vals = dict(
                        q=seen[0],
                        miss=m[0],
                        alarm=f[0],
                        denominator=1 - m[0] - f[0],
                        adjusted=p[0],
                        calibrated_events=int(available.sum()),
                        out_of_range=bool(p[0] < 0 or p[0] > 1),
                    )
                    row.update({f"{k}_{stage}": v for k, v in vals.items()})

                diff = corrected["dpo"] - corrected["sft"]
                row["observed_change"] = row["q_dpo"] - row["q_sft"]
                row["adjusted_change"] = diff[0]
                row["unstable"] = not np.isfinite(diff[0])
                row["reversed"] = None if row["unstable"] else bool(row["observed_change"] * diff[0] < 0)
                row["miss_change_to_tie"], row["alarm_change_to_tie"] = tipping_points(
                    row["observed_change"], row["adjusted_sft"]
                )
                for error in ("miss", "alarm"):
                    required = row[f"{error}_sft"] + row[f"{error}_change_to_tie"]
                    row[f"{error}_tie_feasible"] = bool(0 <= required <= 1)
                if draws:
                    good = np.isfinite(diff[1:])
                    row["unstable_fraction"] = 1 - good.mean()
                    valid = diff[1:][good]
                    row["low"], row["high"] = (
                        np.percentile(valid, [2.5, 97.5])
                        if len(valid) and not row["unstable"]
                        else (np.nan, np.nan)
                    )
                results.append(row)
    return pd.DataFrame(results)
