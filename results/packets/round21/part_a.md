# Round 21, part A: accuracy breakdown

Metrics only, no system change. The build is round 20's last commit (`16a5e51`). All four sets are dev sets now, and all audio is synthetic.

## A1. The 10 blind v2 entries that were found but are not fully correct

None has a wrong drug or patient. Nine are missing a value that was said. One (C4, GTN) has a wrong dose and carries a warning.

| # | Scene, lines | Said | Heard (raw ASR) | Truth | Output | Field | Cause |
|---|---|---|---|---|---|---|---|
| 1 | C2, 2+3 | "Fentanyl fifteen micrograms IV to start" / "One five micrograms fentanyl, IV, in." | "Ventanile, 15 micrograms. I'll be to start." / "One-five micrograms fentanyl, IV, IM." | fentanyl 15 mcg IV | fentanyl 15 mcg | route missing | **ASR** (IV heard as "I'll be"). Second cause, **merge**: line 3 has the IV, but "One-five" was not read as 15, so it stayed a separate entry |
| 2 | C2, 4+5 | "Give her another twenty-five micrograms." / "Twenty-five more of fentanyl, IV, given." | "Give her another 20, 5 micrograms." / "25 more fentanyl, IV given." | fentanyl 25 mcg IV | fentanyl 25 IV | unit missing | **Extraction**: the unit was said only in the line with no drug name, and the two lines are not joined |
| 3 | C2, 6+7 | "Ondansetron four milligrams IV for the nausea." / "Four of ondansetron, in." | "…four milligrams, OB for the norcida." / "IV of ondansetron, IN." | ondansetron 4 mg IV | ondansetron 4 mg | route missing | **ASR** (IV heard as "OB") |
| 4 | C3, 4+5 | "…oxygen fifteen litres on the bag." / "Bag valve mask going, fifteen litres." | "Oxygen 15 liters on the bag." | oxygen 15 L/min | oxygen 15 | unit missing | **Lexicon**: "litres" with no "per minute" is not a word for L/min |
| 5 | C4, 2+3 | "Disprin three hundred milligrams, chew it." / "Aspirin three hundred chewed, given." | "The splint 300 milligrams, chew it." / "Aspirin 300 tube given." | aspirin 300 mg PO | aspirin 300 | unit and route missing | **ASR** (Disprin, chewed). Second cause, **lexicon**: "chew" is not a word for PO |
| 6 | C4, 4+5 | "GTN spray four hundred micrograms under the tongue." / "One puff GTN sublingual, given." | "Ye and spray 400 micrograms under the tongue." / "One past GTN sublingual, kibbin." | GTN 400 mcg SL | GTN 1, SL | dose wrong (warned), unit missing | **ASR** (GTN lost in line 4). Second cause, **extraction**: the number of puffs was read as the dose |
| 7 | C7, 5+6 | "TXA one gram IO." / "Tranexamic acid one gram through the IO, in." | "PXO and bromide." / "tranexamic acid, one gram thudia, IO1." | tranexamic acid 1 g IO | tranexamic acid 1 g | route missing | **ASR** (IO heard as "IO1") |
| 8 | C8, 2+3 | "Midazolam buccal, two point five milligrams." | "Midazolam buccal, 2.5 milligrams." (right) | midazolam 2.5 mg buccal | midazolam 2.5 mg | route missing | **Lexicon**: there is no buccal route |
| 9 | C8, 4 | "Paracetamol one hundred eighty milligrams by mouth once she is awake." | "…180 milligrams by MATH1, she is awake." | paracetamol 180 mg PO | paracetamol 180 mg | route missing | **ASR** ("mouth once") |
| 10 | C9, 5 | "Ipratropium five hundred micrograms added to the neb." | "…added to the nav." | ipratropium 500 mcg NEB | ipratropium 500 mcg | route missing | **ASR** ("neb") |

First cause: ASR 7, lexicon 2, extraction 1, merge 0, scorer 0. By field: route missing 7 (one of them together with the unit), unit only missing 2, dose wrong 1.

## A2. The 5 false entries with no warning (all four sets)

| # | Set, scene, line | Said | Heard | False entry | Cause |
|---|---|---|---|---|---|
| 1 | dev-A, dev-sc06, utterance 17 | "Patient one, give amiodarone 300 milligrams IV." | "Patient one. Give the amiodarone 300 milligram saline." | normal saline, patient 1 (named), ordered | **ASR**: "milligrams IV" heard as "milligram saline" |
| 2 | dev-A, dev-sc09, utterance 15 | "Ondansetron 4 milligrams IV, drawing up." | "Ondansetron, 4mg, Ibene, tourniquet." | tourniquet, patient 1 (carried over) | **ASR**, probably helped by the word list in the prompt: "tourniquet" is one of the procedure names added in round 19. Not proved, as the scene was not run without the prompt |
| 3 | dev-B, devb-sc17 | "The label says amiodarone is 150 milligrams per vial." | heard right | amiodarone 150 mg, patient 1 (carried over) | **Extraction**: a label read aloud, with a dose in it, becomes an entry |
| 4 | dev-B, devb-sc23 | the same sentence | heard right | amiodarone 150 mg, patient 1 (carried over) | **Extraction**, the same |
| 5 | blind v2, C4, line 2 | "Disprin three hundred milligrams, chew it." | "The splint 300 milligrams, chew it." | splinting, Unassigned | **ASR**: Disprin heard as "The splint" |

## A3. Why C1 had no silent error and the reproduction did

**Timing only. In neither case did the system notice the passenger.** (`python -m eval.r21_why_c1`)

In C1 two timing rules each stopped the carry-over to patient 1:

- **The pause rule (30 s).** There were 32.8 s of silence before "The passenger is bleeding…".
- **The window (60 s).** The last tag the system could read was 73.8 s before the dressing and 103.6 s before ondansetron. There was a later "Patient one" at 35.9 s, but it was heard as "Haitian one".

| C1 run again with | pressure dressing | ondansetron |
|---|---|---|
| both rules (as it is) | Unassigned | Unassigned |
| the pause rule off | Unassigned | Unassigned |
| the window off | Unassigned | Unassigned |
| **both off** | **patient 1, no warning** | **patient 1, no warning** |

The reproduction had 11.5 s between the tag and the drug and no long silence, so neither rule applied. The result was patient 1 with no warning. C1's zero was luck: had "Patient one" at 35.9 s been heard, the dressing would have been about 55 s after the tag, inside the window, and only 2.8 s of extra silence would have stopped it.
