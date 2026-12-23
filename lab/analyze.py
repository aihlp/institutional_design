"""Test the hypotheses of a study against its stored data.

Usage: python -m lab.analyze S001            writes studies/S001/result.json
       python -m lab.analyze S001 --check    recomputes and compares with the stored result
"""
import csv
import hashlib
import sys
from collections import defaultdict

import numpy as np

from lab.common import STUDIES, read_json, write_json

OUTCOMES = ["merged_fast", "merged_slow", "rejected", "open"]


def load(study, windows):
    rows = []
    for w in windows:
        with (STUDIES / study / "data" / f"{w}.csv").open(encoding="utf-8", newline="") as f:
            rows += list(csv.DictReader(f))
    return rows


def group_strata(rows):
    """One stratum is one repository in one week, so agents and humans are compared under the same rules."""
    groups = defaultdict(list)
    for r in rows:
        groups[(r["window"], r["repo"])].append(r)
    out = []
    for (window, repo), items in sorted(groups.items()):
        is_agent = np.array([r["group"] == "agent" for r in items])
        if is_agent.any() and not is_agent.all():
            codes = np.eye(4)[[OUTCOMES.index(r["outcome"]) for r in items]]
            reviewed = np.mean([int(r["agent_reviewed"]) for r in items if r["group"] == "agent"])
            out.append({"window": window, "repo": repo, "agent": is_agent, "codes": codes, "reviewed": reviewed})
    return out


def differences(strata):
    return np.array([s["codes"][s["agent"]].mean(0) - s["codes"][~s["agent"]].mean(0) for s in strata])


def tvd(diff):
    """Total variation distance: 0 means identical outcomes, 1 means nothing in common."""
    return 0.5 * np.abs(diff).sum(-1)


def permuted_gaps(strata, n, rng):
    """Gaps expected by chance: labels are shuffled inside each repository and week."""
    total = np.zeros((n, 4))
    for s in strata:
        size, k = len(s["agent"]), int(s["agent"].sum())
        picked = rng.random((n, size)).argsort(1) < k
        agent_sum = picked @ s["codes"]
        total += agent_sum / k - (s["codes"].sum(0) - agent_sum) / (size - k)
    return tvd(total / len(strata))


def gap_test(strata, n, rng):
    raw = tvd(differences(strata).mean(0))
    null = permuted_gaps(strata, n, rng)
    return raw - null.mean(), (1 + (null >= raw - 1e-12).sum()) / (n + 1), null.mean()


def resample(strata, n, rng):
    """Bootstrap weights that keep all weeks of one repository together."""
    repos = {r: i for i, r in enumerate(sorted({s["repo"] for s in strata}))}
    index = np.array([repos[s["repo"]] for s in strata])
    counts = rng.multinomial(len(repos), np.full(len(repos), 1 / len(repos)), size=n)
    return counts[:, index]


def interval(values):
    return [float(x) for x in np.percentile(values, [2.5, 97.5])]


def weighted(weights, values):
    return weights @ values / weights.sum(1, keepdims=True)


def decide(estimate, ci, minimum, significant):
    if estimate >= minimum and significant:
        return "supported"
    return "refuted" if ci[1] < minimum else "inconclusive"


def run_controls(strata, c, alpha, rng):
    """Run the same test where the answer is known: no difference, and a planted difference."""
    human = [s["codes"][~s["agent"]] for s in strata]
    human = [h for h in human if len(h) >= 2]
    hits = {"false_positive": 0, "detection": 0}
    for _ in range(c["trials"]):
        fake = []
        for codes in human:
            label = rng.permutation(len(codes)) < max(1, len(codes) // 2)
            fake.append({"agent": label, "codes": codes})
        hits["false_positive"] += gap_test(fake, c["resamples"], rng)[1] < alpha
        planted = []
        for s in fake:
            codes = s["codes"].copy()
            change = s["agent"] & (codes[:, 0] == 1) & (rng.random(len(codes)) < c["planted_shift"])
            codes[change] = np.eye(4)[2]
            planted.append({"agent": s["agent"], "codes": codes})
        hits["detection"] += gap_test(planted, c["resamples"], rng)[1] < alpha
    fp, det = (int(hits[k]) / c["trials"] for k in ("false_positive", "detection"))
    return {"false_positive_rate": fp, "detection_rate": det, "groups_used": len(human),
            "passed": fp <= c["false_positive_max"] and det >= c["detection_min"]}


def analyze(study):
    protocol = read_json(STUDIES / study / "protocol.json")
    windows, n = protocol["windows"], protocol["resamples"]
    rng = np.random.default_rng(protocol["seed"])
    rows = load(study, windows)
    strata = group_strata(rows)
    controls = run_controls(strata, protocol["controls"], protocol["alpha"], rng)

    gap, p, bias = gap_test(strata, n, rng)
    weights = resample(strata, n, rng)
    found = {"outcome_gap": (gap, interval(tvd(weighted(weights, differences(strata))) - bias),
                             p < protocol["alpha"], p)}

    ends = [[s for s in strata if s["window"] == w] for w in (windows[0], windows[-1])]
    gaps, gap_boot, share, share_boot = [], [], [], []
    for part in ends:
        g, _, b = gap_test(part, n, rng)
        w = resample(part, n, rng)
        reviewed = np.array([[s["reviewed"]] for s in part])
        gaps.append(g)
        gap_boot.append(tvd(weighted(w, differences(part))) - b)
        share.append(reviewed.mean())
        share_boot.append(weighted(w, reviewed)[:, 0])
    for name, value, boot in (("gap_reduction", gaps[0] - gaps[1], gap_boot[0] - gap_boot[1]),
                              ("agent_review_growth", share[1] - share[0], share_boot[1] - share_boot[0])):
        ci = interval(boot)
        found[name] = (value, ci, ci[0] > 0, None)

    results = []
    for h in protocol["hypotheses"]:
        value, ci, significant, p_value = found[h["metric"]]
        status = decide(value, ci, h["minimum_effect"], significant) if controls["passed"] else "invalid"
        results.append({**h, "estimate": round(float(value), 4), "interval_95": [round(x, 4) for x in ci],
                        "p_value": None if p_value is None else round(float(p_value), 5), "status": status})

    all_windows = sorted(f.stem for f in (STUDIES / study / "data").glob("*.csv"))
    series = []
    for w in all_windows:
        part = group_strata(load(study, [w]))
        dist = {g: np.mean([s["codes"][s["agent"] == (g == "agent")].mean(0) for s in part], 0)
                for g in ("agent", "human")}
        series.append({"window": w, "in_test": w in windows, "repositories": len(part),
                       "pull_requests": sum(len(s["agent"]) for s in part),
                       "gap": round(float(gap_test(part, n, np.random.default_rng(protocol["seed"]))[0]), 4),
                       "agent_reviewed_share": round(float(np.mean([s["reviewed"] for s in part])), 4),
                       **{g: {o: round(float(x), 4) for o, x in zip(OUTCOMES, d)} for g, d in dist.items()}})
    data = {w: hashlib.sha256((STUDIES / study / "data" / f"{w}.csv").read_bytes()).hexdigest() for w in all_windows}
    return {"study": study, "pull_requests": len(rows), "repositories": len({s["repo"] for s in strata}),
            "controls": controls, "hypotheses": results, "series": series, "data_sha256": data}


def main():
    study = sys.argv[1]
    path = STUDIES / study / "result.json"
    result = analyze(study)
    if "--check" in sys.argv:
        if result != read_json(path):
            raise SystemExit(f"{study}: the stored result does not match the data.")
        print(f"{study}: result reproduced exactly from the stored data.")
        return
    write_json(path, result)
    print("controls:", result["controls"])
    for h in result["hypotheses"]:
        print(h["id"], h["status"], h["estimate"], h["interval_95"], h["p_value"])


if __name__ == "__main__":
    main()
