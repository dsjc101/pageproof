# University Scoring Report (NIRF 2025 Private & Private Deemed Pool)

## Features and Rationale
- **Outcome gap (`25 pts`, inverted `go_score`)**: Min-max scaled inversely over the pool (`(max_go - go) / (max_go - min_go) * 25`). Universities with lower NIRF Graduation Outcome scores have the strongest upside from structured industry-aligned coding and placement training.
- **4-year UG intake (`25 pts`, `ug4_intake`)**: Min-max scaled directly (`(intake - min_in) / (max_in - min_in) * 25`) using 2023-24 sanctioned 4-year UG intake from each institution's NIRF PDF, capturing addressable undergraduate cohort size.
- **AI headroom (`20 pts`, `ai_headroom`)**: `1` = no AI campus or external AI Centre of Excellence (CoE) partner found (highest white-space opportunity); `0.5` = partial/internal center or narrow degree tie-up; `0` = dedicated AI school/campus or Big-Tech AI CoE/supercomputing already active.
- **Teaching, Learning & Resources (`15 pts`, `tlr_score`)**: Min-max scaled directly (`(tlr - min_tlr) / (max_tlr - min_tlr) * 15`), rewarding campuses with faculty and infrastructure capacity to operationalize a partner lab.
- **Recent AI intent (`15 pts`, `ai_intent`)**: Public 2025 or 2026 AI signal: `1` = major MoU, AI CoE/campus launch, or university-wide rollout; `0.5` = minor conference, FDP, hackathon, or symposium; `0` = none found.

## Worked Calculation (Rank 1: Maharishi Markandeshwar)
Over the 43-university valid pool (`NOT FOUND = 0`), min-max bounds are `GO: 55.35..83.42`, `UG4 intake: 220..11790`, and `TLR: 43.95..79.44`. For **Maharishi Markandeshwar** (`go_score=55.35`, `ug4_intake=1500`, `ai_headroom=1`, `tlr_score=64.11`, `ai_intent=0.5`):
- `pts_gap = (83.42 - 55.35) / (83.42 - 55.35) * 25 = 25.00`
- `pts_intake = (1500 - 220) / (11790 - 220) * 25 = 2.7658 -> 2.77`
- `pts_headroom = 1 * 20 = 20.00`
- `pts_tlr = (64.11 - 43.95) / (79.44 - 43.95) * 15 = 8.5221 -> 8.52`
- `pts_intent = 0.5 * 15 = 7.50`
- **Total Score** = `25.00 + 2.7658 + 20.00 + 8.5221 + 7.50 = 63.79`

## Reasons for Top Five (from CSV values)
1. **Maharishi Markandeshwar (`63.79`)** — Holds the lowest `go_score` in the pool (`55.35`, `25.00` gap pts) alongside `ai_headroom=1` (`20.00` pts), plus minor 2026 intent (`0.5`, `7.50` pts), mid-tier `tlr_score=64.11` (`8.52` pts), and `ug4_intake=1500` (`2.77` pts).
2. **Datta Meghe Institute of Higher Education and Research (`58.47`)** — Combines high headroom (`ai_headroom=1`, `20.00` pts) and wide outcome gap (`go_score=61.69`, `19.35` pts) with solid faculty resources (`tlr_score=68.47`, `10.36` pts) and 2026 clinical AI event intent (`0.5`, `7.50` pts), offsetting `ug4_intake=800` (`1.25` pts).
3. **Manipal University Jaipur (`57.39`)** — Highest-scoring state private university (`ug4_intake=3402`, `6.88` pts; `go_score=64.04`, `17.26` pts; `tlr_score=63.48`, `8.25` pts), boosted by clear 2026 AI MoU intent (`1`, `15.00` pts) and partial headroom (`0.5`, `10.00` pts).
4. **Saveetha Institute of Medical and Technical Sciences (`57.05`)** — Pairs full AI headroom (`1`, `20.00` pts) with strong `tlr_score=76.12` (`13.60` pts), substantial scale (`ug4_intake=3570`, `7.24` pts), `go_score=73.63` (`8.72` pts), and 2026 AI healthcare event intent (`0.5`, `7.50` pts).
5. **Chettinad Academy of Research and Education (`52.13`)** — Earns maximum AI headroom (`1`, `20.00` pts), strong `go_score` upside (`62.00`, `19.08` pts), and high `tlr_score=74.72` (`13.01` pts), despite `ug4_intake=244` (`0.05` pts) and `ai_intent=0` (`0.00` pts).

## Excluded Partners and Non-Private Institutions
- **Excluded Coding Pro partners**: `Sanskriti University` and `TransStadia University` are excluded by rule; verification against `nirfindia.org` confirms neither appears in the NIRF 2025 University Top 100 (`0` in-pool exclusions needed).
- **Non-eligible NIRF Top 100 rows (`57` of `100`)**: Central/state public universities (e.g., IISc, JNU, Jamia Millia, Jadavpur), government-funded deemed institutions (e.g., HBNI, IARI, ICT Mumbai, TISS, SLIET), government-aided deemed universities (`Jamia Hamdard`, `Avinashilingam`), and non-private N-PPP institutions (`IIIT Hyderabad`) were excluded using official UGC and State Private University lists.

## Limits
- **Medical vs. engineering cohort mismatch**: Several health-heavy deemed universities (Chettinad `ug4_intake=244`, DMIHER `800`) derive lower `go_score` or small 4-year UG counts from clinical/MBBS/PG degree mixes rather than 4-year B.Tech placement softness.
- **Scale & lag of `ug4_intake`**: NIRF 2025 reports 2023-24 sanctioned 4-year intake across the reporting campus, lagging newer multi-campus expansions or 3-year BCA/B.Sc programmes.
- **Public search visibility bias & coarse headroom tiers**: `ai_headroom` and `ai_intent` (`0 / 0.5 / 1`) compress heterogeneous partnerships into three buckets based only on publicly indexable English sources; private stealth MoUs or behind-login portals are unseen.
- **Borderline sensitivity**: Ranks 1-4 remain in the Top 5 across all 10 (`+5`/`-5`) weight perturbations, whereas #5 `Chettinad` (`52.13`) and #6 `S.R.M.` (`51.99`) sit `0.14` pts apart and swap in `5/10` runs.
