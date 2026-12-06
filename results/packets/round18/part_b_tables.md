# Part B: silent dangerous errors, flag precision and recall, reviewer burden

Silent dangerous error = an entry with a wrong patient, drug, dose, unit or route and NO flag (the entry's attention list is empty). A value the system left empty is **missing**, not wrong, and is counted separately. The second count excludes `intent_unclear` and time flags, which say nothing about those five fields. Metrics only; no code was changed for this.

| Measure | DEV-A (current build) | DEV-B (current build) | BLIND v1 (first run) |
|---|---|---|---|
| Entries predicted | 188 | 170 | 37 |
| Dangerous errors (wrong patient / drug / dose / unit / route, flagged or not) | 40 | 28 | 4 |
| ...by field: patient / drug / dose / unit / route | 32/5/2/1/1 | 14/9/6/0/0 | 1/2/1/0/0 |
| **Silent dangerous errors (no flag at all)** | **0** | **1** | **0** |
| Silent, counting only flags that bear on a value or the patient | 0 | 1 | 0 |
| Flag recall (dangerous errors that carry a flag) | 100.0% | 96.4% | 100.0% |
| Flag precision (flagged entries that hold a dangerous error) | 26.3% | 21.3% | 13.3% |
| Reviewer burden: flagged entries per 10 entries | 9.15 | 8.94 | 10.0 |
| Wrong route (a code that is wrong): flagged / unflagged | 1 / 0 | 0 / 0 | 0 / 0 |
| Missing values (dose, unit or route not read) | 54 | 40 | 5 |

Flag precision here = dangerous errors that were flagged / entries that were flagged, over matched entries, extra copies under a wrong patient and entries with a wrong drug (blind: found entries and wrong-drug extras). Reviewer burden counts every predicted entry, including false ones.

## The silent cases

**DEV-A (current build):** 0

**DEV-B (current build):** 1
- devb-sc09, G7 hydrocortisone: wrong ['dose']. Said: hydrocortisone 200.0 mg IV patient P3. Read: hydrocortisone 100.0 mg IV patient P3. Basis explicit. Flags: none.

**BLIND v1 (first run):** 0

## Every dangerous error, with its flags

**DEV-A (current build):** 40
- dev-sc03, G4 naloxone (matched): wrong ['patient']; said naloxone 0.4 mg IM patient P1; read naloxone 0.4 mg IM patient P2; flags patient_assumed
- dev-sc04, G3 aspirin (matched): wrong ['patient']; said aspirin 300.0 mg PO patient P3; read aspirin 300.0 mg PO patient P1; flags patient_assumed
- dev-sc04, G7 ketamine (matched): wrong ['patient']; said ketamine 25.0 mg IV patient P2; read ketamine 25.0   patient P3; flags ambiguous_dose, field_missing, intent_unclear
- dev-sc04, G2 said aspirin, read trained (wrong_drug): wrong ['drug']; said aspirin 300.0 mg; read trained 300.0 mg  patient P1; flags drug_not_in_lexicon, field_missing, intent_unclear, patient_assumed
- dev-sc05, G5 naloxone (matched): wrong ['route']; said naloxone 0.4 mg IM patient P1; read naloxone 0.4 mg IN patient P1; flags dose_below_range, intent_unclear, route_uncertain
- dev-sc05, G4 said salbutamol, read gazebutamol (wrong_drug): wrong ['drug']; said salbutamol 5.0 mg; read gazebutamol 5.0 mg NEB patient P1; flags drug_not_in_lexicon, intent_unclear
- dev-sc06, G4 ondansetron (matched): wrong ['patient']; said ondansetron 4.0 mg IV patient P1; read ondansetron None   patient P2; flags field_missing, low_asr_confidence, patient_assumed
- dev-sc06, G5 salbutamol (matched): wrong ['patient']; said salbutamol 5.0 mg NEB patient P1; read salbutamol 5.0 mg NEB patient P2; flags low_asr_confidence, patient_assumed
- dev-sc07, G2 naloxone (matched): wrong ['patient']; said naloxone 0.4 mg IM patient P2; read naloxone 0.4 mg IM patient P3; flags intent_unclear, patient_assumed
- dev-sc07, G3 amiodarone (extra_copy): wrong ['patient']; said patient P3; read amiodarone 300.0 mg  patient P2; flags field_missing, patient_assumed, possible_duplicate
- dev-sc08, G1 ondansetron (extra_copy): wrong ['patient']; said patient P2; read ondansetron 4.0 mg IV patient P3; flags patient_assumed, possible_duplicate
- dev-sc09, G9 said fentanyl, read tefetanil (wrong_drug): wrong ['drug']; said fentanyl 100.0 mcg; read tefetanil 100.0 mcg  patient P1; flags drug_not_in_lexicon, field_missing, intent_unclear, patient_assumed
- dev-sc09, G10 said glucagon, read cocadone (wrong_drug): wrong ['drug']; said glucagon 1.0 mg; read cocadone 1.0 mg IM patient P1; flags drug_not_in_lexicon, low_asr_confidence, patient_assumed, route_uncertain
- dev-sc10, G3 salbutamol (matched): wrong ['patient']; said salbutamol 5.0 mg NEB patient P1; read salbutamol 5.0 mg NEB patient P2; flags low_asr_confidence, patient_assumed
- dev-sc11, G2 paracetamol (matched): wrong ['patient']; said paracetamol 1.0 g IV patient P1; read paracetamol 1.0 g IV patient P3; flags intent_unclear, patient_assumed
- dev-sc11, G5 morphine (matched): wrong ['patient']; said morphine 5.0 mg IV patient P3; read morphine 5.0 mg IV patient P2; flags patient_assumed
- dev-sc12, G5 midazolam (matched): wrong ['patient']; said midazolam 5.0 mg IM patient P2; read midazolam 5.0 mg IM patient P1; flags patient_assumed, route_uncertain
- dev-sc12, G9 ondansetron (matched): wrong ['patient']; said ondansetron 4.0 mg IV patient P2; read ondansetron 4.0 mg  patient P1; flags field_missing, patient_assumed
- dev-sc12, G14 ketamine (matched): wrong ['patient']; said ketamine 25.0 mg IV patient P3; read ketamine 25.0 mg IV patient P2; flags intent_unclear, patient_assumed
- dev-sc12, G15 salbutamol (matched): wrong ['patient']; said salbutamol 5.0 mg NEB patient P1; read salbutamol 5.0 mg  patient P2; flags field_missing, intent_unclear, low_asr_confidence, patient_assumed
- dev-sc12, G16 ondansetron (matched): wrong ['patient']; said ondansetron 4.0 mg IV patient P2; read ondansetron 4.0 mg IV patient P1; flags intent_unclear, patient_assumed
- dev-sc12, G21 ketamine (matched): wrong ['patient']; said ketamine 25.0 mg IV patient P2; read ketamine 25.0 mg  patient P1; flags field_missing, intent_unclear, patient_assumed
- dev-sc12, G11 said naloxone, read kivnalexone (wrong_drug): wrong ['drug']; said naloxone 0.4 mg; read kivnalexone 0.4 mg IM patient P1; flags drug_not_in_lexicon, intent_unclear, patient_assumed
- dev-sc13, G1 ondansetron (matched): wrong ['dose']; said ondansetron 4.0 mg IV patient P1; read ondansetron 5.0   patient None; flags field_missing, intent_unclear, low_asr_confidence, patient_unassigned
- dev-sc14, G1 aspirin (matched): wrong ['dose']; said aspirin 300.0 mg PO patient P1; read aspirin 100.0 mg  patient P1; flags dose_below_range, field_missing, intent_unclear, patient_assumed
- dev-sc15, G4 salbutamol (matched): wrong ['patient']; said salbutamol 5.0 mg NEB patient P3; read salbutamol 5.0 mg NEB patient P1; flags patient_assumed
- dev-sc16, G1 salbutamol (extra_copy): wrong ['patient']; said patient P2; read salbutamol 5.0 mg NEB patient P3; flags patient_assumed, possible_duplicate
- dev-sc18, G3 epinephrine (extra_copy): wrong ['patient']; said patient P1; read epinephrine 1.0 mg IV patient P2; flags patient_assumed, possible_duplicate
- dev-sc20, G5 naloxone (extra_copy): wrong ['patient']; said patient P2; read naloxone 0.4 mg  patient P3; flags field_missing, intent_unclear, patient_assumed, possible_duplicate
- dev-sc23, G3 epinephrine (matched): wrong ['patient']; said epinephrine 0.5 mg IM patient P2; read epinephrine 0.5 mg IM patient P3; flags dose_out_of_range, patient_assumed, route_uncertain
- dev-sc23, G1 midazolam (extra_copy): wrong ['patient']; said patient P1; read midazolam 5.0 mg IM patient P2; flags patient_assumed, possible_duplicate, route_uncertain
- dev-sc24, G3 paracetamol (matched): wrong ['patient']; said paracetamol 1.0 g IV patient P3; read paracetamol 1.0 g  patient P2; flags field_missing, patient_assumed
- dev-sc24, G4 epinephrine (matched): wrong ['patient']; said epinephrine 1.0 mg IV patient P3; read epinephrine 1.0   patient P2; flags field_missing, intent_unclear, low_asr_confidence, patient_assumed, possible_duplicate
- dev-sc24, G7 fentanyl (matched): wrong ['patient', 'unit']; said fentanyl 100.0 mcg IN patient P3; read fentanyl 100.0 mg IN patient P1; flags patient_assumed, unit_not_allowed
- dev-sc24, G15 cpr (matched): wrong ['patient']; said cpr None   patient P3; read cpr None   patient P2; flags patient_assumed
- dev-sc24, G18 atropine (matched): wrong ['patient']; said atropine 1.0 mg IV patient P3; read atropine 1.0 mg  patient P1; flags field_missing, patient_assumed
- dev-sc24, G20 aspirin (matched): wrong ['patient']; said aspirin 300.0 mg PO patient P2; read aspirin 300.0 mg  patient P1; flags field_missing, intent_unclear, patient_assumed
- dev-sc24, G4 epinephrine (extra_copy): wrong ['patient']; said patient P3; read epinephrine None  IV patient P2; flags field_missing, intent_unclear, patient_assumed
- dev-sc24, G7 fentanyl (extra_copy): wrong ['patient']; said patient P3; read fentanyl 100.0 mcg  patient P1; flags field_missing, intent_unclear, patient_assumed, possible_duplicate
- dev-sc24, G10 aspirin (extra_copy): wrong ['patient']; said patient P1; read aspirin 300.0 mg  patient P2; flags field_missing, intent_unclear, patient_assumed, possible_duplicate

**DEV-B (current build):** 28
- devb-sc01, G7 ondansetron (matched): wrong ['patient']; said ondansetron 8.0 mg IV patient P1; read ondansetron 8.0 mg IV patient P2; flags patient_assumed
- devb-sc03, G1 morphine (matched): wrong ['patient']; said morphine 10.0 mg IM patient P3; read morphine 10.0 mg IM patient P1; flags intent_unclear, patient_assumed
- devb-sc03, G4 ketamine (matched): wrong ['patient', 'dose']; said ketamine 50.0 mg IM patient P1; read ketamine 15.0 mg IM patient P3; flags patient_assumed, possible_duplicate, repeat_too_soon, route_uncertain
- devb-sc04, G1 furosemide (matched): wrong ['patient']; said furosemide 40.0 mg IV patient P2; read furosemide 40.0 mg IV patient P1; flags intent_unclear, patient_assumed
- devb-sc06, G1 said diazepam, read zabam (wrong_drug): wrong ['drug']; said diazepam 10.0 mg; read zabam 10.0 mg  patient P1; flags drug_not_in_lexicon, field_missing
- devb-sc06, G1 said diazepam, read aspirin (wrong_drug): wrong ['drug']; said diazepam 10.0 mg; read aspirin 10.0 mg IV patient P1; flags patient_assumed, route_not_allowed, sound_alike_drug
- devb-sc07, G2 said epinephrine, read naloxone (wrong_drug): wrong ['drug']; said epinephrine 0.3 mg; read naloxone 0.3 mg IN patient None; flags dose_below_range, intent_unclear, low_asr_confidence, patient_unassigned, route_uncertain
- devb-sc08, G5 hydrocortisone (matched): wrong ['dose']; said hydrocortisone 200.0 mg IV patient P1; read hydrocortisone 100.0 mg IV patient None; flags patient_unassigned
- devb-sc09, G6 paracetamol (matched): wrong ['patient']; said paracetamol 1.0 g IV patient P3; read paracetamol 1.0 g IV patient P2; flags patient_assumed
- devb-sc09, G7 hydrocortisone (matched): wrong ['dose']; said hydrocortisone 200.0 mg IV patient P3; read hydrocortisone 100.0 mg IV patient P3; flags NONE
- devb-sc12, G2 paracetamol (matched): wrong ['patient']; said paracetamol 1.0 g IV patient P2; read paracetamol 1.0 g  patient P1; flags field_missing, intent_unclear, patient_assumed
- devb-sc12, G5 amiodarone (matched): wrong ['patient']; said amiodarone 150.0 mg IV patient P2; read amiodarone 150.0 mg IV patient P1; flags patient_assumed
- devb-sc12, G6 epinephrine (matched): wrong ['patient']; said epinephrine 0.3 mg IM patient P2; read epinephrine 0.3 mg IM patient P1; flags patient_assumed, route_uncertain
- devb-sc13, G2 aspirin (matched): wrong ['patient']; said aspirin 150.0 mg PO patient P2; read aspirin 150.0   patient P1; flags field_missing, intent_unclear, low_asr_confidence, patient_assumed, sound_alike_drug
- devb-sc14, G7 said diazepam, read aspirin (wrong_drug): wrong ['drug']; said diazepam 10.0 mg; read aspirin 10.0  IV patient P1; flags ambiguous_dose, field_missing, intent_unclear, low_asr_confidence, route_not_allowed, sound_alike_drug
- devb-sc15, G1 fentanyl (extra_copy): wrong ['patient']; said patient P3; read fentanyl 15.0 mcg IV patient P2; flags dose_below_range, intent_unclear, low_asr_confidence, patient_assumed, possible_duplicate
- devb-sc15, G3 said diazepam, read pound (wrong_drug): wrong ['drug']; said diazepam 10.0 mg; read pound 10.0 mg IV patient None; flags drug_not_in_lexicon, patient_unassigned, patient_unclear
- devb-sc16, G1 fentanyl (matched): wrong ['dose']; said fentanyl 50.0 mcg IV patient P1; read fentanyl 15.0 mcg IV patient P1; flags dose_below_range, intent_unclear, low_asr_confidence, patient_assumed
- devb-sc16, G2 said morphine, read mostly (wrong_drug): wrong ['drug']; said morphine 2.5 mg; read mostly 2.5 mg IV patient P1; flags drug_not_in_lexicon, intent_unclear, low_asr_confidence, patient_assumed
- devb-sc16, G5 said diazepam, read term (wrong_drug): wrong ['drug']; said diazepam 10.0 mg; read term 10.0 mg  patient None; flags drug_not_in_lexicon, field_missing, intent_unclear, low_asr_confidence, patient_unassigned, patient_unclear
- devb-sc18, G8 amiodarone (matched): wrong ['patient']; said amiodarone 150.0 mg IV patient P1; read amiodarone 150.0 mg IV patient P2; flags patient_assumed
- devb-sc18, G5 naloxone (extra_copy): wrong ['patient']; said patient P1; read naloxone 2.0 mg IN patient P2; flags patient_assumed, possible_duplicate
- devb-sc20, G8 furosemide (matched): wrong ['dose']; said furosemide 40.0 mg IV patient P1; read furosemide 2.0   patient P1; flags field_missing, intent_unclear, low_asr_confidence, patient_assumed
- devb-sc20, G9 said aspirin, read print (wrong_drug): wrong ['drug']; said aspirin 150.0 mg; read print 150.0 mg PO patient None; flags drug_not_in_lexicon, intent_unclear, patient_unassigned
- devb-sc20, G11 said epinephrine, read adenosine (wrong_drug): wrong ['drug']; said epinephrine 0.3 mg; read adenosine 0.3   patient P1; flags ambiguous_dose, field_missing
- devb-sc21, G1 furosemide (matched): wrong ['dose']; said furosemide 40.0 mg IV patient P3; read furosemide 14.0 mg IV patient P3; flags dose_below_range
- devb-sc24, G1 salbutamol (matched): wrong ['patient']; said salbutamol 2.5 mg NEB patient P2; read salbutamol 2.5 mg NEB patient P1; flags patient_assumed
- devb-sc24, G8 fentanyl (matched): wrong ['patient']; said fentanyl 50.0 mcg IV patient P2; read fentanyl 50.0 mcg IV patient P1; flags patient_assumed

**BLIND v1 (first run):** 4
- B4_three_patients_silent_switch, line [7] normal saline (matched): wrong ['patient']; said normal saline 500 mL  patient P1; read normal saline 500.0   patient P3; flags field_missing, intent_unclear, patient_assumed
- B8_drug_mentions_only, line [4, 5] said fentanyl, read bentanal (wrong_drug): wrong ['drug']; said ; read bentanal 50.0  IN patient P1; flags drug_not_in_lexicon, field_missing, low_asr_confidence, patient_assumed
- B9_single_patient_no_tags, line [3] normal saline (matched): wrong ['dose']; said normal saline 1000 mL IV patient only; read normal saline 1.0   patient None; flags field_missing, intent_unclear, low_asr_confidence, patient_unassigned
- B9_single_patient_no_tags, line [4, 5] said paracetamol, read furosemide (wrong_drug): wrong ['drug']; said ; read furosemide 1.0 g  patient None; flags field_missing, intent_unclear, low_asr_confidence, patient_unassigned, unit_not_allowed
