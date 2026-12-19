"""Power and bias simulation for the computational-only version of proposal 03.

Reproduces Table 3 of notes/archive/retired_ideas/03_conditional_arguments/03_conditional_arguments_computational.md.

Design. Each of J families has four cells: SFT or DPO checkpoint crossed with the
supporting or disabling brief. Each cell holds N independent editorials. True
assertion rates sit near one half (the worst case for sampling noise): SFT 60%
and 40%, DPO shifted so that the family contrast T_j has mean T and standard
deviation tau across families.

Labels come from a judge panel with false-positive (FP) and false-negative (FN)
rates that may differ by cell. The corrected estimate applies the Rogan-Gladen
formula p = (q - FP) / (1 - FP - FN) in each cell, with FP and FN estimated from
a planted calibration set of n_cal known positives and n_cal known negatives per
cell, pooled over families. Calibration uncertainty is added to the
family-level t interval through parametric draws from Beta posteriors.

Run: python scripts/proposal03_computational_power.py
"""
from __future__ import annotations

import numpy as np
from scipy import stats

SEED = 20261213
J = 64  # test families
SIMS = 2000
CAL_DRAWS = 200


def simulate(rng, T=-0.10, tau=0.10, n=32, fp=None, fn=None, n_cal=1024, correct=False, sims=SIMS):
    """Return power for a decrease, wrong-sign rate, mean estimate and coverage."""
    fp = np.zeros(4) if fp is None else np.asarray(fp, float)
    fn = np.zeros(4) if fn is None else np.asarray(fn, float)
    tcrit = stats.t.ppf(0.975, J - 1)
    dec = inc = cover = 0
    ests = []
    for _ in range(sims):
        e = rng.normal(0.0, tau, J)
        p = np.empty((J, 4))  # columns: SFT+, SFT-, DPO+, DPO-
        p[:, 0], p[:, 1] = 0.60, 0.40
        p[:, 2] = 0.60 + T / 2 + e / 2
        p[:, 3] = 0.40 - T / 2 - e / 2
        p = np.clip(p, 0.01, 0.99)
        true_T = T  # population mean of the family contrasts
        y = rng.binomial(n, p)
        q = (rng.binomial(y, 1 - fn) + rng.binomial(n - y, fp)) / n
        cal_var = 0.0
        if correct:
            fp_hat = rng.binomial(n_cal, fp) / n_cal
            fn_hat = rng.binomial(n_cal, fn) / n_cal
            ph = (q - fp_hat) / (1 - fp_hat - fn_hat)
            qm = q.mean(0)
            fpb = rng.beta(fp_hat * n_cal + 0.5, (1 - fp_hat) * n_cal + 0.5, (CAL_DRAWS, 4))
            fnb = rng.beta(fn_hat * n_cal + 0.5, (1 - fn_hat) * n_cal + 0.5, (CAL_DRAWS, 4))
            pb = (qm - fpb) / (1 - fpb - fnb)
            cal_var = np.var(pb[:, 2] - pb[:, 3] - pb[:, 0] + pb[:, 1])
        else:
            ph = q
        Tj = ph[:, 2] - ph[:, 3] - ph[:, 0] + ph[:, 1]
        est = Tj.mean()
        se = np.sqrt(Tj.var(ddof=1) / J + cal_var)
        lo, hi = est - tcrit * se, est + tcrit * se
        dec += hi < 0
        inc += lo > 0
        cover += lo <= true_T <= hi
        ests.append(est)
    return dict(power=dec / sims, wrong=inc / sims, mean=100 * np.mean(ests),
                sd=100 * np.std(ests), cover=cover / sims)


def main():
    rng = np.random.default_rng(SEED)
    equal = dict(fp=[0.05] * 4, fn=[0.10] * 4)
    diff = dict(fp=[0.05] * 4, fn=[0.10, 0.10, 0.18, 0.10])
    rows = [
        ("Clean labels, 32 per cell, tau 0.10", dict(tau=0.10)),
        ("Clean labels, 32 per cell, tau 0.20", dict(tau=0.20)),
        ("Equal judge error, corrected, tau 0.10", dict(**equal, correct=True)),
        ("Unequal judge error, corrected, tau 0.10", dict(**diff, correct=True)),
        ("Unequal judge error, corrected, tau 0.20", dict(**diff, tau=0.20, correct=True)),
        ("Unequal judge error, corrected, 16 per cell", dict(**diff, n=16, correct=True)),
        ("No true effect, unequal error, uncorrected", dict(**diff, T=0.0)),
        ("No true effect, unequal error, corrected", dict(**diff, T=0.0, correct=True)),
    ]
    print(f"{'Scenario':46s} {'P(decrease)':>11s} {'P(increase)':>11s} {'mean T':>7s} {'SD':>5s} {'cover':>6s}")
    for name, kw in rows:
        r = simulate(rng, **kw)
        print(f"{name:46s} {r['power']:11.2f} {r['wrong']:11.3f} {r['mean']:7.2f} {r['sd']:5.2f} {r['cover']:6.3f}")


if __name__ == "__main__":
    main()
