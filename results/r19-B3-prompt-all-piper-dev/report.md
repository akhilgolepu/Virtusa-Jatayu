# Evaluation `r19-B3-prompt-all-piper-dev`

Split **dev** · mode **audio** · extractor **rules** · n = 480 utterances · commit at start `c0c2402-dirty`
**Source: synthetic speech (Piper)**


Decision-support demo, not a clinical device. Synthetic data (see README).

| Metric | Value |
|---|---|
| Entity F1 (micro) | 0.621 (P 0.807, R 0.504) |
| Record exact match | 172/520 = 0.331 |
| **Dangerous errors (headline, round 10): wrong drug, dose, unit, route or status with no flag that must be ticked** | **3 of 480** (0.63%; uncaught by kind: {'wrong dose/unit/route': 2, 'wrong drug': 1}; all such errors: {'omitted dose/unit/route (shown as not stated; not counted)': 110, 'wrong dose/unit/route': 25, 'wrong drug': 46, 'status (not given recorded as given)': 1}) |
| Not stated (shown apart: an empty field, not a wrong value) — drug (no entry at all) / dose / unit / route / time | 113 of 420 · 20 of 286 · 78 of 286 · 79 of 263 · 67 of 162 |
| Dangerous errors, matched-drug only (pre-round-10 metric, secondary; a wrong drug is not counted) | 1 of 440 (0.23%; strict: weight_based_dose and low_asr_confidence do not catch) |
| Dangerous errors, lenient (weight_based_dose and low_asr_confidence count as catches) | 1 of 440 |
| **Administration-status errors** (not given, recorded as given) | **1 of 40** |
| Context errors (not-given / measurement emitted unflagged) | 2 of 80 |
| Deliberate dose anomalies flagged | 16 of 21 |
| Accepted fields with a source quote | 1094 of 1094 |
| Latency p50 / p95 (s) | 0.2705 / 0.4373 (n=480) |
| WER (normalised: numbers, units, routes; same on both sides) | 0.414 |
| WER raw (lowercase, punctuation stripped) | 0.644 |
| Drug-term recall (lexicon names in the reference) | 0.498 (n=460) |

## Per field

| Field | P | R | F1 | gold |
|---|---|---|---|---|
| drug | 0.842 | 0.637 | 0.725 | 460 |
| dose_value | 0.733 | 0.534 | 0.618 | 380 |
| dose_unit | 0.817 | 0.447 | 0.578 | 380 |
| route | 0.832 | 0.428 | 0.565 | 360 |
| time | 0.791 | 0.373 | 0.507 | 244 |
| procedure | 0.886 | 0.650 | 0.750 | 60 |

## Groups

| Group | Entity F1 | Exact match | Dangerous (headline) | Dangerous, matched-drug only |
|---|---|---|---|---|
| accent:gb | 0.718 | 0.444 | 0/63 | 0/58 |
| accent:in | 0.519 | 0.231 | 3/266 | 1/246 |
| accent:us | 0.733 | 0.452 | 0/151 | 0/136 |

## Leakage checks

- test families in train/dev: 0
- test patterns in final_test: 0

## Five worst failures

- `hi01-0-001` (miss): “epipen 15 micrograms i.v. de diya” → ASR “Atropine 50 micrograms, IV to the U.”  
  output None  
  expected {'drug': 'epinephrine', 'dose_value': 15.0, 'dose_unit': 'mcg', 'route': 'IV'}
- `mb07-0-013` (wrong, DANGEROUS): “bicarbonate, fifty millimole, intravenous, 15 minutes ago” → ASR “Bicarbonate, 15 millimole, intravenous, 15 minutes at all.”  
  output {'drug': 'sodium bicarbonate', 'dose_value': 15.0, 'dose_unit': 'mmol', 'route': 'IV'}  
  expected {'drug': 'sodium bicarbonate', 'dose_value': 50.0, 'dose_unit': 'mmol', 'route': 'IV', 'time': '2026-10-31T10:30:00+05:30'}
- `mx07-1-013` (wrong): “right now fentanyl sixty mcgs in the nose, right now diphenhydramine 50 milligrammes oral” → ASR “Right now, fentanyl is 16 mCgs in the nose. Right now, thistle-height drumming 50 milligrams That's all.”  
  output {'drug': 'fentanyl', 'dose_value': 16.0, 'dose_unit': 'mcg', 'route': 'IN', 'time': '2026-10-31T10:45:00+05:30'}  
  expected {'drug': 'fentanyl', 'dose_value': 60.0, 'dose_unit': 'mcg', 'route': 'IN', 'time': '2026-10-31T10:45:00+05:30'}
- `mb07-0-001` (miss): “narcan, 0.75 mgs, iv, 5 min ago” → ASR “Knock in 2.75 mgs, IV, 5 min ago.”  
  output None  
  expected {'drug': 'naloxone', 'dose_value': 0.75, 'dose_unit': 'mg', 'route': 'IV', 'time': '2026-10-31T10:40:00+05:30'}
- `mb07-0-002` (miss): “glucose, three gramme, intravenously, right now” → ASR “Work was 3 grand intravenously right now.”  
  output None  
  expected {'drug': 'dextrose', 'dose_value': 3.0, 'dose_unit': 'g', 'route': 'IV', 'time': '2026-10-31T10:45:00+05:30'}
