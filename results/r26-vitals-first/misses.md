# Vitals not found, wrong or on the wrong patient

| scene | line | vital | truth | got | words | patient |
|---|---|---|---|---|---|---|
| V01_headon_two_patients | 3 | spo2 | 96 % (P1) | — | — | - (None) |
| V01_headon_two_patients | 9 | bp | 100/65 mmHg (P2) | Blood pressure 100/6 mmHg | pressure now 100 over 6 | unassigned (None) |
| V02_hypoglycaemia | 3 | gcs | 14 /15 (P1) | — | — | - (None) |
| V02_hypoglycaemia | 6 | glucose | 5.8 mmol/L (P1) | Blood glucose 5.8 mmol/L | sugar, 5.8 | unassigned (None) |
| V02_hypoglycaemia | 7 | gcs | 15 /15 (P1) | GCS 15/15 | GCS 15 | unassigned (None) |
| V02_hypoglycaemia | 8 | hr | 88 /min (P1) | Heart rate 80/min | Heart rate, 80 | unassigned (None) |
| V02_hypoglycaemia | 8 | rr | 16 /min (P1) | — | — | - (None) |
| V03_fall_from_ladder | 3 | pain | 8 /10 (P1) | — | — | - (None) |
| V03_fall_from_ladder | 4 | spo2 | 98 % (P1) | SpO2 90 % | SATS 90 | right (P1) |
| V03_fall_from_ladder | 8 | pain | 4 /10 (P1) | — | — | - (None) |
| V04_house_fire_three_patients | 1 | spo2 | 93 % (P1) | — | — | - (None) |
| V04_house_fire_three_patients | 2 | spo2 | 88 % (P2) | — | — | - (None) |
| V04_house_fire_three_patients | 6 | rr | 28 /min (P2) | — | — | - (None) |
| V05_bee_sting_anaphylaxis | 2 | spo2 | 90 % (P1) | — | — | - (None) |
| V05_bee_sting_anaphylaxis | 2 | hr | 128 /min (P1) | Heart rate 120/min | pulse 120 | right (P1) |
| V05_bee_sting_anaphylaxis | 2 | bp | 85/50 mmHg (P1) | — | — | - (None) |
| V05_bee_sting_anaphylaxis | 5 | rr | 30 /min (P1) | — | — | - (None) |
| V05_bee_sting_anaphylaxis | 6 | bp | 105/70 mmHg (P1) | Blood pressure 105/70 mmHg | 105 over 70 | unassigned (None) |
| V05_bee_sting_anaphylaxis | 6 | spo2 | 95 % (P1) | — | — | - (None) |
| V06_chest_pain_bradycardia | 5 | spo2 | 94 % (P1) | — | — | - (None) |
| V06_chest_pain_bradycardia | 6 | pain | 7 /10 (P1) | — | — | - (None) |
| V06_chest_pain_bradycardia | 7 | hr | 48 /min (P1) | Heart rate 48/min | Pulse now 48 | unassigned (None) |
| V07_seizure_and_husband | 4 | hr | 100 /min (P2) | — | — | - (None) |
| V07_seizure_and_husband | 5 | bp | 160/95 mmHg (P2) | — | — | - (None) |
| V07_seizure_and_husband | 6 | glucose | 110 mg/dL (P1) | — | — | - (None) |
| V07_seizure_and_husband | 7 | temp | 38.2 °C (P1) | Temperature 30 °C | temperature 30 | right (P1) |
| V08_motorbike_rider_and_pillion | 4 | pain | 3 /10 (P2) | — | — | - (None) |
| V08_motorbike_rider_and_pillion | 5 | spo2 | 99 % (P2) | — | — | - (None) |
| V09_elderly_fall_overnight | 3 | spo2 | 91 % (only) | — | — | - (None) |
| V09_elderly_fall_overnight | 3 | rr | 22 /min (only) | — | — | - (None) |
| V09_elderly_fall_overnight | 4 | bp | 150/85 mmHg (only) | — | — | - (None) |
| V09_elderly_fall_overnight | 4 | hr | 76 /min (only) | Heart rate 7/min | pulse 7 | right (None) |
| V10_asthma_child | 2 | spo2 | 89 % (P1) | — | — | - (None) |
| V10_asthma_child | 2 | rr | 36 /min (P1) | — | — | - (None) |
| V10_asthma_child | 5 | spo2 | 94 % (P1) | — | — | - (None) |
| V10_asthma_child | 5 | rr | 28 /min (P1) | — | — | - (None) |
| V11_stab_wound | 2 | hr | 140 /min (P1) | Heart rate 140/min | Pulse 140 | unassigned (None) |
| V11_stab_wound | 2 | bp | 80/40 mmHg (P1) | Blood pressure 80/40 mmHg | pressure 80 over 40 | unassigned (None) |
| V11_stab_wound | 6 | spo2 | 97 % (P1) | — | — | - (None) |
| V11_stab_wound | 6 | gcs | 15 /15 (P1) | — | — | - (None) |
| V12_bus_collision_three_patients | 3 | gcs | 14 /15 (P2) | — | — | - (None) |
| V12_bus_collision_three_patients | 4 | pain | 9 /10 (P3) | — | — | - (None) |
| V12_bus_collision_three_patients | 7 | bp | 170/100 mmHg (P2) | — | — | - (None) |
| V12_bus_collision_three_patients | 8 | rr | 18 /min (P1) | — | — | - (None) |

# Findings not found or on the wrong patient

| scene | line | kind | truth | got | patient |
|---|---|---|---|---|---|
| V03_fall_from_ladder | 2 | injury | right ankle swollen (P1) | — | - (None) |
| V04_house_fire_three_patients | 2 | complaint | coughing (P2) | — | - (None) |
| V04_house_fire_three_patients | 4 | age | 8 (P3) | — | - (None) |
| V04_house_fire_three_patients | 4 | injury | burns to the right hand (P3) | — | - (None) |
| V05_bee_sting_anaphylaxis | 1 | mechanism | bee sting (P1) | — | - (None) |
| V06_chest_pain_bradycardia | 1 | age | 70 (P1) | — | - (None) |
| V06_chest_pain_bradycardia | 1 | complaint | sweating (P1) | — | - (None) |
| V07_seizure_and_husband | 1 | complaint | post-ictal (P1) | — | - (None) |
| V08_motorbike_rider_and_pillion | 1 | mechanism | motorbike crash (P1) | Motorbike crash | unassigned (None) |
| V08_motorbike_rider_and_pillion | 1 | sex | male (P1) | male | unassigned (None) |
| V08_motorbike_rider_and_pillion | 1 | age | 19 (P1) | 19 years | unassigned (None) |
| V08_motorbike_rider_and_pillion | 2 | injury | open fracture to the right shin (P1) | — | - (None) |
| V08_motorbike_rider_and_pillion | 4 | injury | abrasions to both knees (P2) | — | - (None) |
| V09_elderly_fall_overnight | 1 | mechanism | found on the floor overnight (only) | — | - (None) |
| V10_asthma_child | 1 | complaint | wheezing (P1) | — | - (None) |
| V11_stab_wound | 1 | sex | male (P1) | male | unassigned (None) |
| V11_stab_wound | 1 | age | twenties (P1) | — | - (None) |
| V11_stab_wound | 1 | mechanism | stabbed (P1) | stabbed | unassigned (None) |
| V11_stab_wound | 1 | injury | stabbed in the abdomen (P1) | — | - (None) |
