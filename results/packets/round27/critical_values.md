| set | entries (warned) before | after | vitals read | own warning before | after | vital_critical after | warnings per 10 entries before / after | per 10 vitals before / after | per 10 together before / after |
|---|---|---|---|---|---|---|---|---|---|
| dev-A | 201 (131) | 201 (131) | 0 -> 0 | 0 | 0 | 0 | 6.52 / 6.52 | None / None | 6.52 / 6.52 |
| dev-B | 173 (100) | 173 (100) | 0 -> 0 | 0 | 0 | 0 | 5.78 / 5.78 | None / None | 5.78 / 5.78 |
| blind v1 | 38 (21) | 38 (21) | 3 -> 3 | 0 | 1 | 1 | 5.53 / 5.53 | 0.0 / 3.33 | 5.12 / 5.37 |
| blind v2 | 36 (16) | 36 (16) | 1 -> 1 | 0 | 1 | 1 | 4.44 / 4.44 | 0.0 / 10.0 | 4.32 / 4.59 |
| new person | 28 (4) | 28 (4) | 0 -> 0 | 0 | 0 | 0 | 1.43 / 1.43 | None / None | 1.43 / 1.43 |
| out of range | 12 (7) | 12 (7) | 0 -> 0 | 0 | 0 | 0 | 5.83 / 5.83 | None / None | 5.83 / 5.83 |
| return (R) | 3 (0) | 3 (0) | 0 -> 0 | 0 | 0 | 0 | 0.0 / 0.0 | None / None | 0.0 / 0.0 |
| round 26 vitals V01-V10 | 15 (7) | 15 (7) | 51 -> 51 | 2 | 9 | 7 | 4.67 / 4.67 | 0.78 / 2.16 | 1.67 / 2.73 |
| blind vitals v1 speech (dev) | 9 (7) | 9 (7) | 15 -> 15 | 0 | 2 | 2 | 7.78 / 7.78 | 0.67 / 2.0 | 3.33 / 4.17 |
| blind vitals v1 typed (dev) | 6 (4) | 6 (4) | 31 -> 31 | 0 | 5 | 5 | 6.67 / 6.67 | 0.0 / 1.61 | 1.08 / 2.43 |

Silent wrong vitals before (found, wrong value, no warning of its own) and their warnings after:

| run | scene | vital | truth | read | warnings after | caught |
|---|---|---|---|---|---|---|
| r26-vitals-fix3 | V02_hypoglycaemia | hr | 88 /min | Heart rate 80/min | — | no |
| r26-vitals-fix3 | V03_fall_from_ladder | spo2 | 98 % | SpO2 90 % | — | no |
| r26-vitals-fix3 | V05_bee_sting_anaphylaxis | hr | 128 /min | Heart rate 120/min | — | no |
| r26-vitals-fix3 | V07_seizure_and_husband | temp | 38.2 °C | Temperature 30 °C | vital_critical | yes |
| r27-blindvitals-speech | V1_chest_pain_trend | spo2 | 93 | SpO2 90 % | — | no |
| r27-blindvitals-speech | V1_chest_pain_trend | hr | 96 | Heart rate 90/min | — | no |
| r27-blindvitals-speech | V3_glucose_units | glucose | 112 not stated | Blood glucose 112 mg/dL | — | no |
| r27-blindvitals-typed | V3_glucose_units | glucose | 112 not stated | Blood glucose 112 mg/dL | — | no |
| r27-blindvitals-typed | V8_corrections_and_sound_alikes | spo2 | 91 | SpO2 89 % | vital_critical | yes |

vital_critical after, every one:

- dev-A: none
- dev-B: none
- blind v1: Blood glucose 2.1 mmol/L (“sugar is 2.1”)
- blind v2: SpO2 84 % (“sets 84”)
- new person: none
- out of range: none
- return (R): none
- round 26 vitals V01-V10: Blood glucose 2.4 mmol/L (“Sugar is 2.4”); Blood pressure 85/50 mmHg (“BP85 over 50”); Blood glucose 62 mg/dL (“blood sugar 62”); Temperature 30 °C (“temperature 30”); Temperature 34.8 °C (“Temperature 34.8”); SpO2 89 % (“Sat89”); Blood pressure 80/40 mmHg (“pressure 80 over 40”)
- blind vitals v1 speech (dev): Blood glucose 3.1 mmol/L (“sugar was 3.1”); SpO2 88 % (“sats 88”)
- blind vitals v1 typed (dev): Blood glucose 3.1 mmol/L (“sugar was three point one”); Blood pressure 82/46 mmHg (“BP eighty-two over forty-six”); SpO2 88 % (“sats eighty-eight”); SpO2 89 % (“Sats eighty-nine”); Respiratory rate 38/min (“Resps thirty-eight”)
