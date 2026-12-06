# Round 17 interim 1: dev-B first run, frozen (written 2026-12-06 10:57 local time, before any system change)

**What this is.** Item 0. 24 new scenes (dev-B: new wording, seed 17, 1 to 3 patients, siren and engine noise at 20/10/5 dB, 83.7 min, 164 gold entries) were generated and the **unchanged round-16 system** was scored on them. Nothing in `jatayu/` differed from round 16 (commit `8381f70`) when this ran; the commit that carries the scorer and the dev-B generator is `a517b43`, which changes `datagen/` and `eval/` only. Label: **DEV-B synthetic, first run**. No headline.

Rule from here: tune on dev-A only; dev-B is scored once more, after the fixes are committed.

| Measure | DEV-B first run |
|---|---|
| Entry recall / precision | 82.3% / 62.8% (135 of 164 gold matched; 215 predicted) |
| Wrong-patient records | 21, of which **6 had no flag** |
| Patient: carry-over right / wrong | 48 / 14 |
| Route accuracy (matched medications) | 67.2% |
| Dose / unit accuracy | 91.4% / 89.7% |
| Merge: repeats merged / of repeats read, merge precision | 52.2%, 100% (no false merge) |
| Intent accuracy | 56.3% |
| Extra entries from a drug named but not given | 24 |

Files (frozen; sha256 below): `results/r17-scenes/devB_first/{metrics.json,per_scene.csv,silent_wrong_patient.json}`.

```
f2032c3322d6228f53c7de82065177649adfbe56e5eb049ff9c6972ac55f2d29  results/r17-scenes/devB_first/metrics.json
1fa27e0d25e7965e1eea77c2a6ddc2570fa0bf525dcf61fea26d91eaa65941e7  results/r17-scenes/devB_first/per_scene.csv
```

The recogniser's output for these scenes is cached on disk (git-ignored) so that the second dev-B scoring changes only the rules and not the recogniser's run-to-run variation. The dev-B per-entry detail was not read.
