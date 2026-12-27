import csv

BASE_WEIGHTS = {"gap": 25.0, "intake": 25.0, "headroom": 20.0, "tlr": 15.0, "intent": 15.0}
NUM_COLS = ("go_score", "tlr_score", "ug4_intake", "ai_headroom", "ai_intent")


def is_valid(row):
    """Return True if all numeric inputs exist and parse cleanly without NOT FOUND."""
    for col in NUM_COLS:
        val = row[col].strip()
        if not val or val.upper() == "NOT FOUND":
            return False
        try:
            float(val)
        except ValueError:
            return False
    return True


def minmax(vals, invert=False):
    """Scale values to [0, 1] over the valid pool; invert flips high values to low."""
    lo, hi = min(vals), max(vals)
    if hi == lo:
        return [0.0 for _ in vals]
    return [(hi - v) / (hi - lo) if invert else (v - lo) / (hi - lo) for v in vals]


def build_normalized(valid_rows):
    """Compute [0, 1] normalized feature values and return (records, bounds)."""
    go = [float(r["go_score"]) for r in valid_rows]
    intake = [float(r["ug4_intake"]) for r in valid_rows]
    tlr = [float(r["tlr_score"]) for r in valid_rows]
    norms = {
        "gap": minmax(go, invert=True),
        "intake": minmax(intake),
        "headroom": [float(r["ai_headroom"]) for r in valid_rows],
        "tlr": minmax(tlr),
        "intent": [float(r["ai_intent"]) for r in valid_rows],
    }
    bounds = {"go": (min(go), max(go)), "intake": (int(min(intake)), int(max(intake))), "tlr": (min(tlr), max(tlr))}
    records = [{**r, "norm": {k: norms[k][i] for k in BASE_WEIGHTS}} for i, r in enumerate(valid_rows)]
    return records, bounds


def score_pool(records, weights):
    """Return records sorted descending by weighted total score with per-feature points."""
    scored = []
    for r in records:
        pts = {k: r["norm"][k] * weights[k] for k in weights}
        total = sum(pts.values())
        scored.append({**r, **{f"pts_{k}": round(v, 2) for k, v in pts.items()}, "raw_total": total, "total_score": round(total, 2)})
    scored.sort(key=lambda r: (-r["raw_total"], int(r["nirf_rank"]), r["name"]))
    return [{**r, "score_rank": idx + 1} for idx, r in enumerate(scored)]


def sensitivity(records, base_top5):
    """Perturb each weight by +5 and -5, rescale to 100, and track top-5 retention."""
    stays = {name: 0 for name in base_top5}
    scenarios = []
    for feat, w in BASE_WEIGHTS.items():
        for delta in (5.0, -5.0):
            raw = {k: (v + delta if k == feat else v) for k, v in BASE_WEIGHTS.items()}
            scale = 100.0 / sum(raw.values())
            rescaled = {k: v * scale for k, v in raw.items()}
            ranked = score_pool(records, rescaled)
            top5 = [r["name"] for r in ranked[:5]]
            for name in base_top5:
                if name in top5:
                    stays[name] += 1
            scenarios.append((f"{feat} {'+5' if delta > 0 else '-5'}", rescaled, top5))
    return scenarios, stays


def main():
    rows = list(csv.DictReader(open("data/universities_raw.csv", encoding="utf-8")))
    valid = [r for r in rows if is_valid(r)]
    unscored = [r for r in rows if not is_valid(r)]
    print(f"Pool size: {len(rows)} | Scored: {len(valid)} | NOT FOUND (unscored): {len(unscored)}")
    for r in unscored:
        missing = [c for c in NUM_COLS if r[c].strip().upper() == "NOT FOUND" or not r[c].strip()]
        print(f"  UNSCORED: {r['name']} (NIRF #{r['nirf_rank']}) missing={missing}")

    records, b = build_normalized(valid)
    print(f"Pool bounds -> GO: {b['go'][0]}..{b['go'][1]} | UG4: {b['intake'][0]}..{b['intake'][1]} | TLR: {b['tlr'][0]}..{b['tlr'][1]}")
    ranked = score_pool(records, BASE_WEIGHTS)
    cols = ["score_rank", "name", "city", "state", "type", "nirf_rank", "go_score", "tlr_score", "ug4_intake",
            "ai_headroom", "ai_intent", "pts_gap", "pts_intake", "pts_headroom", "pts_tlr", "pts_intent", "total_score"]
    with open("data/universities_scored.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(ranked)

    print("\nTOP 25 UNIVERSITIES:")
    print(f"{'Rk':>2} | {'University':<48} | {'NIRF':>4} | {'Gap':>5} | {'UG4':>5} | {'Hdr':>5} | {'TLR':>5} | {'Int':>5} | {'Total':>6}")
    print("-" * 107)
    for r in ranked[:25]:
        nm = r["name"][:46] + ".." if len(r["name"]) > 48 else r["name"]
        print(f"{r['score_rank']:>2} | {nm:<48} | {r['nirf_rank']:>4} | {r['pts_gap']:>5.2f} | {r['pts_intake']:>5.2f} | {r['pts_headroom']:>5.2f} | {r['pts_tlr']:>5.2f} | {r['pts_intent']:>5.2f} | {r['total_score']:>6.2f}")

    base_top5 = [r["name"] for r in ranked[:5]]
    scenarios, stays = sensitivity(records, base_top5)
    print("\nSENSITIVITY SCENARIOS (+5/-5 rescaled to 100):")
    for label, _, top5 in scenarios:
        print(f"  {label:<12}: " + " ; ".join(f"{i+1}.{n[:22]}" for i, n in enumerate(top5)))
    print("\nTOP-5 STABILITY (out of 10 runs):")
    for name in base_top5:
        print(f"  {stays[name]:>2}/10 | {name}")


if __name__ == "__main__":
    main()
