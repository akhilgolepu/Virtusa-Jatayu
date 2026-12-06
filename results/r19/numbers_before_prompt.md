| T (dose and unit words) | Set | Silent dose or unit errors | Silent dangerous errors | Flagged per 10 | Entries flagged | Flag precision | Doses with a number word below T |
|---|---|---|---|---|---|---|---|
| 0.0 | dev-A | 0 | 0 | 7.71 | 145 | 32.0% | 0 of 170 |
|  | dev-B | 1 | 1 | 6.98 | 118 | 27.4% | 0 of 146 |
|  | blind v1 | 0 | 0 | 7.95 | 31 | 16.7% | 0 of 34 |
| 0.2 | dev-A | 0 | 0 | 7.71 | 145 | 32.0% | 5 of 170 |
|  | dev-B | 1 | 1 | 7.16 | 121 | 26.5% | 6 of 146 |
|  | blind v1 | 0 | 0 | 7.95 | 31 | 16.7% | 2 of 34 |
| 0.3 | dev-A | 0 | 0 | 7.82 | 147 | 31.5% | 19 of 170 |
|  | dev-B | 1 | 1 | 7.16 | 121 | 26.5% | 8 of 146 |
|  | blind v1 | 0 | 0 | 7.95 | 31 | 16.7% | 4 of 34 |
| 0.4 | dev-A | 0 | 0 | 7.82 | 147 | 31.5% | 26 of 170 |
|  | dev-B | 1 | 1 | 7.28 | 123 | 26.0% | 21 of 146 |
|  | blind v1 | 0 | 0 | 7.95 | 31 | 16.7% | 5 of 34 |
| 0.5 | dev-A | 0 | 0 | 7.98 | 150 | 30.8% | 34 of 170 |
|  | dev-B | 1 | 1 | 7.28 | 123 | 26.0% | 29 of 146 |
|  | blind v1 | 0 | 0 | 7.95 | 31 | 16.7% | 7 of 34 |
| 0.6 | dev-A | 0 | 0 | 8.14 | 153 | 30.1% | 52 of 170 |
|  | dev-B | 1 | 1 | 7.4 | 125 | 25.5% | 40 of 146 |
|  | blind v1 | 0 | 0 | 8.72 | 34 | 14.8% | 14 of 34 |
| 0.7 | dev-A | 0 | 0 | 8.46 | 159 | 28.8% | 72 of 170 |
|  | dev-B | 1 | 1 | 7.93 | 134 | 23.4% | 63 of 146 |
|  | blind v1 | 0 | 0 | 9.23 | 36 | 13.8% | 17 of 34 |
| 0.8 | dev-A | 0 | 0 | 8.88 | 167 | 27.2% | 107 of 170 |
|  | dev-B | 1 | 1 | 8.34 | 141 | 22.0% | 98 of 146 |
|  | blind v1 | 0 | 0 | 9.23 | 36 | 13.8% | 19 of 34 |
| 0.9 | dev-A | 0 | 0 | 9.31 | 175 | 25.8% | 161 of 170 |
|  | dev-B | 0 | 0 | 8.82 | 149 | 21.8% | 143 of 146 |
|  | blind v1 | 0 | 0 | 9.74 | 38 | 12.9% | 31 of 34 |
| 0.95 | dev-A | 0 | 0 | 9.31 | 175 | 25.8% | 168 of 170 |
|  | dev-B | 0 | 0 | 8.82 | 149 | 21.8% | 144 of 146 |
|  | blind v1 | 0 | 0 | 9.74 | 38 | 12.9% | 32 of 34 |

Every wrong dose and wrong drug:

| Set | Scene | Wrong | Said | Heard | Read | p(drug) | p(dose) | p(unit) | Right value in the transcript? | Silent |
|---|---|---|---|---|---|---|---|---|---|---|
| dev-A | dev-sc04 | drug | aspirin | Pishantu has trained 300 milligrams, already different. | trained 300.0 mg  patient P1 | 0.49 | 0.96 | 0.86 | no: ASR | no |
| dev-A | dev-sc05 | drug | salbutamol | Patient 1, gazebutamol 5 mg, nebulized. | gazebutamol 5.0 mg NEB patient P1 | 0.26 | 0.85 | 0.36 | no: ASR | no |
| dev-A | dev-sc09 | drug | fentanyl | Tefetanil 100 micrograms intonaso. | tefetanil 100.0 mcg  patient P1 | 0.37 | 0.90 | 0.77 | no: ASR | no |
| dev-A | dev-sc09 | drug | glucagon | Cocadone 1mg I am given. | cocadone 1.0 mg IM patient P1 | 0.08 | 0.51 | 0.51 | no: ASR | no |
| dev-A | dev-sc12 | drug | naloxone | Kivnalexone 0.4mg, IM. | kivnalexone 0.4 mg IM patient P1 | 0.41 | 0.82 | 0.82 | no: ASR | no |
| dev-A | dev-sc13 | dose | 4.0 | ondansetron, four-minute runs at the T1, five minutes upon. | ondansetron 5.0   patient None | 0.05 | 0.85 | - | no: ASR | no |
| dev-A | dev-sc14 | dose | 300.0 | Aspirin 3, 100 milligrams, warily, drying up. | aspirin 100.0 mg  patient P1 | 0.84 | 0.92 | 0.81 | no: ASR | no |
| dev-B | devb-sc03 | dose | 50.0 | ketamine 15mg I am administered. | ketamine 15.0 mg IM patient P3 | 0.51 | 0.33 | 0.33 | no: ASR | no |
| dev-B | devb-sc06 | drug | diazepam | Patient 1, administered by Zabam 10 milligrams, IB. | zabam 10.0 mg  patient P1 | 0.55 | 0.88 | 0.95 | no: ASR | no |
| dev-B | devb-sc06 | drug | diazepam | Push dyes upon 10mg IV. See you next time. | aspirin 10.0 mg IV patient P1 | 0.44 | 0.67 | 0.67 | no: ASR | no |
| dev-B | devb-sc07 | drug | epinephrine | Naloxone, 0.3 milligrams IN. | naloxone 0.3 mg IN patient None | 0.12 | 0.95 | 0.83 | no: ASR | no |
| dev-B | devb-sc08 | dose | 200.0 | gave hydrocortisone to 100 milligrams IV. | hydrocortisone 100.0 mg IV patient None | 0.92 | 0.82 | 0.87 | no: ASR | no |
| dev-B | devb-sc09 | dose | 200.0 | Patient 3 gave hydrocortisone to 100 milligrams IV. | hydrocortisone 100.0 mg IV patient P3 | 0.89 | 0.90 | 0.82 | no: ASR | yes |
| dev-B | devb-sc15 | drug | diazepam | Gave dyes a pound 10 milligrams IV two minutes ago. | pound 10.0 mg IV patient None | 0.82 | 0.86 | 0.88 | no: ASR | no |
| dev-B | devb-sc16 | dose | 50.0 | fentanyl 15 micrograms IV. | fentanyl 15.0 mcg IV patient P1 | 0.02 | 0.30 | 0.80 | no: ASR | no |
| dev-B | devb-sc16 | drug | morphine | They're mostly 2.5 milligrams IV. | mostly 2.5 mg IV patient P1 | 0.15 | 0.96 | 0.69 | no: ASR | no |
| dev-B | devb-sc16 | drug | diazepam | There's a term 10 milligrams, I read 2 minutes ago for patient too. | term 10.0 mg  patient None | 0.05 | 0.85 | 0.90 | no: ASR | no |
| dev-B | devb-sc20 | dose | 40.0 | Keep furosemide for too many months until it has two minutes to go. | furosemide 2.0   patient P1 | 0.12 | 0.45 | - | no: ASR | no |
| dev-B | devb-sc20 | drug | aspirin | Keyless print 150 milligrams by mouth. | print 150.0 mg PO patient None | 0.52 | 0.93 | 0.89 | no: ASR | no |
| dev-B | devb-sc20 | drug | epinephrine | Patient 1, give adenosine 0.3 nitrams iron. | adenosine 0.3   patient P1 | 0.33 | 0.95 | - | no: ASR | no |
| dev-B | devb-sc21 | dose | 40.0 | Patient 3 gave furosemide 14 milligrams intravenous. | furosemide 14.0 mg IV patient P3 | 0.43 | 0.97 | 0.82 | no: ASR | no |
| blind v1 | B8_drug_mentions_only | drug | fentanyl | Bentanal 50 intranasal given. | bentanal 50.0  IN patient P1 | 0.07 | 0.89 | - | no: ASR | no |
| blind v1 | B9_single_patient_no_tags | dose | 1000.0 | One lead and normal saline only. | normal saline 1.0   patient None | 0.00 | 0.11 | - | no: ASR | no |
| blind v1 | B9_single_patient_no_tags | drug | paracetamol | Furosemide, more 1g in. | furosemide 1.0 g  patient None | 0.00 | 0.29 | 0.29 | no: ASR | no |
