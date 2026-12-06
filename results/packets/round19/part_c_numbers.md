| T (dose and unit words) | Set | Silent dose or unit errors | Silent dangerous errors | Flagged per 10 | Entries flagged | Flag precision | Doses with a number word below T |
|---|---|---|---|---|---|---|---|
| 0.0 | dev-A | 0 | 0 | 7.63 | 148 | 30.7% | 0 of 169 |
|  | dev-B | 1 | 1 | 6.96 | 117 | 24.7% | 0 of 145 |
|  | blind v1 | 0 | 0 | 7.57 | 28 | 9.1% | 0 of 31 |
| 0.2 | dev-A | 0 | 0 | 7.63 | 148 | 30.7% | 4 of 169 |
|  | dev-B | 1 | 1 | 7.08 | 119 | 24.2% | 4 of 145 |
|  | blind v1 | 0 | 0 | 7.57 | 28 | 9.1% | 1 of 31 |
| 0.3 | dev-A | 0 | 0 | 7.73 | 150 | 30.2% | 18 of 169 |
|  | dev-B | 1 | 1 | 7.14 | 120 | 24.0% | 7 of 145 |
|  | blind v1 | 0 | 0 | 7.57 | 28 | 9.1% | 1 of 31 |
| 0.4 | dev-A | 0 | 0 | 7.73 | 150 | 30.2% | 23 of 169 |
|  | dev-B | 1 | 1 | 7.2 | 121 | 23.7% | 17 of 145 |
|  | blind v1 | 0 | 0 | 7.57 | 28 | 9.1% | 2 of 31 |
| 0.5 | dev-A | 0 | 0 | 7.84 | 152 | 29.8% | 29 of 169 |
|  | dev-B | 1 | 1 | 7.2 | 121 | 23.7% | 24 of 145 |
|  | blind v1 | 0 | 0 | 7.84 | 29 | 8.7% | 6 of 31 |
| 0.6 | dev-A | 0 | 0 | 7.94 | 154 | 29.3% | 47 of 169 |
|  | dev-B | 1 | 1 | 7.38 | 124 | 23.0% | 38 of 145 |
|  | blind v1 | 0 | 0 | 8.92 | 33 | 7.4% | 13 of 31 |
| 0.7 | dev-A | 0 | 0 | 8.3 | 161 | 27.9% | 68 of 169 |
|  | dev-B | 1 | 1 | 7.98 | 134 | 20.9% | 58 of 145 |
|  | blind v1 | 0 | 0 | 9.19 | 34 | 7.1% | 14 of 31 |
| 0.8 | dev-A | 0 | 0 | 8.66 | 168 | 26.5% | 108 of 169 |
|  | dev-B | 1 | 1 | 8.39 | 141 | 19.7% | 97 of 145 |
|  | blind v1 | 0 | 0 | 9.19 | 34 | 7.1% | 17 of 31 |
| 0.9 | dev-A | 0 | 0 | 9.12 | 177 | 25.0% | 163 of 169 |
|  | dev-B | 0 | 0 | 8.81 | 148 | 19.7% | 142 of 145 |
|  | blind v1 | 0 | 0 | 9.73 | 36 | 6.7% | 28 of 31 |
| 0.95 | dev-A | 0 | 0 | 9.12 | 177 | 25.0% | 167 of 169 |
|  | dev-B | 0 | 0 | 8.81 | 148 | 19.7% | 144 of 145 |
|  | blind v1 | 0 | 0 | 9.73 | 36 | 6.7% | 29 of 31 |

Every wrong dose and wrong drug:

| Set | Scene | Wrong | Said | Heard | Read | p(drug) | p(dose) | p(unit) | Right value in the transcript? | Silent |
|---|---|---|---|---|---|---|---|---|---|---|
| dev-A | dev-sc04 | drug | aspirin | Patient 2 has trained 300 milligrams, already different. | trained 300.0 mg  patient P2 | 0.54 | 0.98 | 0.83 | no: ASR | no |
| dev-A | dev-sc09 | drug | fentanyl | Tefetanil 100 micrograms intonaso. | tefetanil 100.0 mcg  patient P1 | 0.37 | 0.90 | 0.77 | no: ASR | no |
| dev-A | dev-sc09 | drug | glucagon | Crocodone 1mg I am given. | crocodone 1.0 mg IM patient P1 | 0.38 | 0.44 | 0.44 | no: ASR | no |
| dev-A | dev-sc12 | drug | naloxone | Kivnalexone 0.4 milligrams, IM. | kivnalexone 0.4 mg IM patient P1 | 0.41 | 0.93 | 0.71 | no: ASR | no |
| dev-A | dev-sc14 | dose | 300.0 | Aspirin 3, 100 milligrams, warly, drying up. | aspirin 100.0 mg  patient P1 | 0.84 | 0.92 | 0.81 | no: ASR | no |
| dev-B | devb-sc06 | drug | diazepam | Patient 1, administered by Zabam 10 milligrams, IB. | zabam 10.0 mg  patient P1 | 0.55 | 0.88 | 0.95 | no: ASR | no |
| dev-B | devb-sc07 | drug | epinephrine | Naloxone, 0.3 milligrams IN. | naloxone 0.3 mg IN patient None | 0.12 | 0.95 | 0.83 | no: ASR | no |
| dev-B | devb-sc08 | dose | 200.0 | gave hydrocortisone to 100 milligrams IV. | hydrocortisone 100.0 mg IV patient None | 0.92 | 0.82 | 0.87 | no: ASR | no |
| dev-B | devb-sc09 | dose | 200.0 | Patient 3 gave hydrocortisone to 100 milligrams IV. | hydrocortisone 100.0 mg IV patient P3 | 0.89 | 0.90 | 0.82 | no: ASR | yes |
| dev-B | devb-sc14 | drug | diazepam | Patient one. Game dies upon 10 milligrams, IV. | aspirin 10.0 mg IV patient P1 | 0.46 | 0.87 | 0.68 | no: ASR | no |
| dev-B | devb-sc15 | drug | diazepam | Gave dyes a pound 10 milligrams IV two minutes ago. | pound 10.0 mg IV patient None | 0.82 | 0.86 | 0.88 | no: ASR | no |
| dev-B | devb-sc16 | drug | diazepam | There's a term 10 milligrams, I read 2 minutes ago for patient too. | term 10.0 mg  patient None | 0.05 | 0.85 | 0.90 | no: ASR | no |
| dev-B | devb-sc20 | dose | 40.0 | Keep furosemide for too many months until it has two minutes to go. | furosemide 2.0   patient P1 | 0.12 | 0.45 | - | no: ASR | no |
| dev-B | devb-sc20 | drug | aspirin | Keyless print 150 milligrams by mouth. | print 150.0 mg PO patient None | 0.52 | 0.93 | 0.89 | no: ASR | no |
| dev-B | devb-sc20 | drug | epinephrine | Patient 1, give adenosine 0.3 nitrams iron. | adenosine 0.3   patient P1 | 0.33 | 0.95 | - | no: ASR | no |
| dev-B | devb-sc21 | dose | 40.0 | Patient 3 gave furosemide 14 milligrams intravenous. | furosemide 14.0 mg IV patient P3 | 0.43 | 0.97 | 0.82 | no: ASR | no |
| blind v1 | B8_drug_mentions_only | drug | fentanyl | Bentanal 50 intranasal given. | bentanal 50.0  IN patient P1 | 0.07 | 0.89 | - | no: ASR | no |
