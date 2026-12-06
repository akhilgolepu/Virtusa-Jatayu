# Round 17 interim 2: dev-B scored once after the fixes (written 2026-12-06, after commit `dfa190f`)

**What this is.** The fixes were tuned on dev-A only. dev-B (held out) was then scored once with the committed system and the cached recogniser output of the first run. Label: **DEV-B synthetic, after**. No headline.

| Measure | dev-B first run | dev-B after |
|---|---|---|
| Wrong-patient records / silent | 21 / **6** | 14 / **0** |
| Entry recall / precision | 82.3% / 62.8% | 81.7% / 78.8% |
| Route accuracy | 67.2% | 77.4% |
| Repeats merged (merge precision) | 52.2% (100%) | 73.9% (100%) |
| False entries per chatter-minute | 3.96 | 0.43 |

The silent target (0) was met on dev-B, but because every carry-over entry is now flagged, not because attribution got better: 14 wrong-patient records remain, all flagged; only 12 of 59 "patient assumed" flags were really wrong (20.3%). Nothing was changed after this run. Full tables: `results_tables.md`.
