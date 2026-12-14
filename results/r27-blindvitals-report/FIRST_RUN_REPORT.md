# Blind vitals v1: first-run report

Written 2026-12-14. **First and only untuned run** of the evaluator's 8 scenes (`eval/scenes_blind_vitals_v1.yaml`, SHA-256 `ef8aa4dbee306ca846dc5808f78f96f3fa676a043def0e5f84c067cabaaed173`, the value the round gave).
- Build: `df49f8b`, the round 26 build, with the new file and its scorer added. No code in `jatayu/` or `web/` changed.
- Rules mode. Synthetic voices.
- **No real speech, no real microphone.**

Order of the commits:
1. File and scorer: `df49f8b`.
2. Raw outputs, not scored: `8f72565`.
3. A scorer correction: `fac5003`, see below.
4. This report.

| File | What |
|---|---|
| `results/r27-blindvitals-speech/report.md` | Speech run: per scene and totals, every vital, injuries, false entries by tag, drugs, warnings, voices |
| `results/r27-blindvitals-speech/per_scene.csv` | The same per scene, with a TOTAL row (the first-run CSV) |
| `results/r27-blindvitals-speech/vitals.csv` | One row per truth vital |
| `results/r27-blindvitals-typed/` | The same for the typed run |
| `results/r27-blindvitals-*/raw/` | The saved views, as committed in `8f72565` |

## Headline (speech, the one that counts)

| | Speech | Typed (written lines, no recogniser) |
|---|---|---|
| Vitals found | **14 of 31** | 30 of 31 |
| Vitals correct | **11** | 28 |
| **Silent wrong vital** | **3** | **2** |
| Vital on the wrong patient, flagged / **silent** | 0 / **0** | 0 / **0** |
| Vital Unassigned when a patient was named | 6 | 6 |
| Injuries found / correct (side too) | 1 / 1 of 6 | 2 / 2 of 6 |
| False entries on no_entry lines | 4 (1 vital, 3 drug) | 3 (1 vital, 2 drug) |
| Drugs and procedures: found / correct of 5 | 3 / 2 | 4 / 1 |
| False drug entries (headline) | 6 | 2 |
| **Silent dangerous errors (drug, dose, unit, route, patient of a drug)** | **0** | **0** |
| Warnings per 10: drug entries / vitals / together | 7.78 / 0.71 / 3.48 | 6.67 / 0.00 / 1.11 |

GCS components (bonus): 0 of 1. The reader keeps the total only.

## Silent wrong vitals

| Run | Scene, line | Said | Read | Why |
|---|---|---|---|---|
| speech | V1 line 4 | sats ninety-three | SpO2 90 % | heard "Sats 90, 3" |
| speech | V1 line 6 | pulse ninety-six | Heart rate 90/min | heard "pulse 90, 6BP140" |
| speech, typed | V3 line 4 | repeat sugar one hundred and twelve (no unit) | Blood glucose 112 mg/dL | **the reader guesses mg/dL** from the value; the header says a guessed unit is wrong |
| typed | V8 line 2 | sats eighty-nine, sorry, ninety-one | SpO2 89 % | **the reader keeps the first value of a correction** and drops "ninety-one" |

In speech V8 line 2 was heard as "Zach's 89, sorry, 91" and nothing was read.

## Where the vitals were lost

**Typed:** one vital was not read. "Sugar is fifty-four milligrams per decilitre" fails on the British spelling of the unit.

**Speech:** 16 of the 17 vitals lost were lost in the recogniser, which misheard the word for the vital or split its number:

| Line | Heard as |
|---|---|
| V1 line 2 | "Plus 108, the regular" |
| V1 line 3 | "BP150, Y8 over 96" |
| V2 line 2 | "pp. 122, over 70" |
| V2 line 4 | "PoS 114, BT100, although 62, plus 24" |
| V4 line 2 | "VCS11 E3B3M5" |
| V4 line 4 | "Rescrate 18" |
| V4 line 5 | "Just see as normal" (GCS now nine) |
| V5 line 3 | "Temps are the 5.4" |
| V6 line 2 | "1039.8" |
| V6 line 4 | "Bp80, 2 over 46" |
| V6 line 5 | "Rescs 30" |
| V8 line 2 | "Zach's 89" |
| V8 line 4 | "Press 38" |
| V8 line 6 | "rest now 26" |

The 17th is V3 line 2, the same unit spelling as in the typed run.

**Unassigned (6 vitals in each run):** a vital said more than 60 seconds after the patient was last named, with no name on its line, is not carried over.
- Typed: V1 line 6 (pulse and BP), V3 line 4, V4 line 5, V5 line 6, V8 line 6.
- Speech: V1 line 6 (pulse and BP), V3 line 4, V4 line 4 (the line's start was heard as "Rescrate"), V5 line 6, V8 line 3 (heart rate; the name on line 1 was heard as "Haitian one").

## Injuries

Read in both runs:
- "burn on his right foot", Unassigned, which is right for a described person.
- In typed only, "graze to the right elbow". Speech heard "grazed to the right elbow" and did not read it.

Not read in either run:
- "pain in the left hip"
- "laceration to the back of the head"
- "pain ... in the right wrist"
- "burns to the left hand and forearm"

## False entries on no_entry lines

- **historical_vital, V3 line 5, both runs:** "his sugar was three point one on their meter this morning, that is in mmol" became a glucose of 3.1 mmol/L, with **no warning**.
- **chatter, V5 line 1, both runs:** "Control, unit nine ..." became a drug called "control", with a warning.
- **historical_mention, V5 line 4, both runs:** "She takes metoprolol fifty, twice a day" became a metoprolol entry, warned as possibly not given. It is **not** recorded as given, so it is not a silent dangerous error.
- **oxygen_flow_in_vitals_line, V4 line 4, speech only:** "Rescrate 18" (resp rate) became a drug "rescrate 18", warned as not in the drug list.

Also in speech, outside the no_entry lines, two vitals lines made warned unknown-drug entries: "Titian 1, heart rate 84" (V2) and "Rescs 30" (V6).

## Drugs (blind v2 scorer, unchanged)

Silent dangerous errors: 0 in both runs.

**Typed:**
- Aspirin: "chewed" is not read as a route, so the entry is incomplete.
- Saline: incomplete.
- Dextrose 10% 100 mL: read as dose 10 with no unit. Wrong, with warnings.
- Cooling the boy's foot: no procedure.
- Salbutamol: correct.

**Speech:**
- "Aspen 300 milligrams": an unknown drug, warned. Aspirin is missed.
- Cooling: heard as "Peel the boy's food". Missed.

## Scorer correction after the run (disclosed)

- **What the header says:** on V4 line 4 an oxygen entry is acceptable only if flagged unclear.
- **What `eval/blind_vitals.py` did as committed before the run:** it excused any entry there with an unclear intent.
- **What I found:** checking the raw outputs, the speech run's "rescrate 18" had been excused that way. Fixed in `fac5003` with a test.
- **Effect:**
  - Speech: false entries on no_entry lines went from 3 to 4.
  - Typed: unchanged.
  - Nothing else moved.

## Voices and noise

3 voices per scene, one of them Indian-accented. Noise as stated (engine or siren at 20, 10 or 5 dB SNR).
- **US and GB:** 16 LibriTTS-R and VCTK speakers that no earlier set used.
- **Indian-accented:** the 12 Indian-accented voices that these models offer were all used in earlier sets. So this set reuses the 7 that neither blind v2 nor round 26 used (L2-ARCTIC ASI, RRBI, SVBI, TNI; VCTK p248, p251, p376), with a new seed (2700).

| Scene | Voices | Noise |
|---|---|---|
| V1 | l2arctic-ASI, libritts_r-251, vctk-p240 | low engine |
| V2 | l2arctic-RRBI, libritts_r-710, vctk-p264 | medium siren |
| V3 | l2arctic-SVBI, libritts_r-462, vctk-p245 | low engine |
| V4 | l2arctic-TNI, libritts_r-180, vctk-p298 | high engine |
| V5 | vctk-p248, libritts_r-17, vctk-p269 | low engine |
| V6 | vctk-p251, libritts_r-361, vctk-p287 | medium siren |
| V7 | vctk-p376, libritts_r-793, vctk-p286 | low engine |
| V8 | l2arctic-ASI, libritts_r-771, vctk-p313 | high siren |

**From the next commit on, this set is a dev set** (protocol step 4).
