# Round 19: before and after each change

Columns in order: baseline, A (policy P3), B1 (procedure terms), B2 (hyphen), A2 (number without unit), B3a (patient number is no dose), B3 (prompt), C2 ("to" before a dose), D (merge). Each column includes every change to its left. The commit shown is the one checked out when the step ran; the change itself was still uncommitted, so it is in the next commit. dev-A, dev-B and blind v1 are all dev sets; synthetic voices.

**dev-A**

| Measure | 0-baseline (`5c72294`) | A-policy (`5c01e5e-dirty`) | B1-terms (`02c67de-dirty`) | B2-hyphen (`7720c0a-dirty`) | A2-unit (`c0c2402-dirty`) | B3a-tagnumber (`be9c677-dirty`) | B3-prompt (`9d52c96-dirty`) | C2-to (`7a384fb-dirty`) | D-merge (`314fdac-dirty`) |
|---|---|---|---|---|---|---|---|---|---|
| Found / truth entries | 154 / 188 | 154 / 188 | 154 / 188 | 154 / 188 | 154 / 188 | 154 / 188 | 161 / 188 | 161 / 188 | 161 / 188 |
| Predicted entries | 188 | 188 | 188 | 188 | 188 | 188 | 194 | 194 | 194 |
| False entries (of which with no warning) | 34 (0) | 34 (0) | 34 (0) | 34 (0) | 34 (0) | 34 (0) | 33 (1) | 33 (1) | 33 (1) |
| Dangerous errors (by field: patient/drug/dose/unit/route) | 40 (32/5/2/1/1) | 40 (32/5/2/1/1) | 40 (32/5/2/1/1) | 40 (32/5/2/1/1) | 40 (32/5/2/1/1) | 40 (32/5/2/1/1) | 39 (33/4/1/1/1) | 39 (33/4/1/1/1) | 39 (33/4/1/1/1) |
| **Silent dangerous errors** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** |
| Flagged entries per 10 | 9.15 | 7.71 | 7.71 | 7.71 | 7.71 | 7.71 | 7.63 | 7.63 | 7.63 |
| Flag precision | 26.3% | 32.0% | 32.0% | 32.0% | 32.0% | 32.0% | 30.7% | 30.7% | 30.7% |
| Flag recall | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Procedure recall | 14 / 28 | 14 / 28 | 14 / 28 | 14 / 28 | 14 / 28 | 14 / 28 | 19 / 28 | 19 / 28 | 19 / 28 |
| Missing values | 54 | 54 | 54 | 54 | 54 | 54 | 51 | 51 | 51 |

**dev-B**

| Measure | 0-baseline (`5c72294`) | A-policy (`5c01e5e-dirty`) | B1-terms (`02c67de-dirty`) | B2-hyphen (`7720c0a-dirty`) | A2-unit (`c0c2402-dirty`) | B3a-tagnumber (`be9c677-dirty`) | B3-prompt (`9d52c96-dirty`) | C2-to (`7a384fb-dirty`) | D-merge (`314fdac-dirty`) |
|---|---|---|---|---|---|---|---|---|---|
| Found / truth entries | 134 / 164 | 134 / 164 | 134 / 164 | 134 / 164 | 134 / 164 | 134 / 164 | 132 / 164 | 132 / 164 | 132 / 164 |
| Predicted entries | 170 | 170 | 169 | 169 | 169 | 169 | 168 | 168 | 168 |
| False entries (of which with no warning) | 36 (0) | 36 (2) | 35 (2) | 35 (2) | 35 (2) | 35 (2) | 36 (2) | 36 (2) | 36 (2) |
| Dangerous errors (by field: patient/drug/dose/unit/route) | 28 (14/9/6/0/0) | 28 (14/9/6/0/0) | 27 (14/8/6/0/0) | 27 (14/8/6/0/0) | 27 (14/8/6/0/0) | 27 (14/8/6/0/0) | 24 (13/7/4/0/0) | 24 (13/7/4/0/0) | 24 (13/7/4/0/0) |
| **Silent dangerous errors** | **1** | **1** | **1** | **1** | **1** | **1** | **1** | **0** | **0** |
| Flagged entries per 10 | 8.94 | 7.18 | 7.16 | 7.16 | 7.16 | 7.16 | 7.08 | 7.14 | 7.14 |
| Flag precision | 21.3% | 27.3% | 26.5% | 26.5% | 26.5% | 26.5% | 24.2% | 25.0% | 25.0% |
| Flag recall | 96.4% | 96.4% | 96.3% | 96.3% | 96.3% | 96.3% | 95.8% | 100.0% | 100.0% |
| Procedure recall | 19 / 26 | 19 / 26 | 19 / 26 | 19 / 26 | 19 / 26 | 19 / 26 | 20 / 26 | 20 / 26 | 20 / 26 |
| Missing values | 40 | 40 | 40 | 40 | 40 | 40 | 36 | 36 | 36 |

**blind v1**

| Measure | 0-baseline (`5c72294`) | A-policy (`5c01e5e-dirty`) | B1-terms (`02c67de-dirty`) | B2-hyphen (`7720c0a-dirty`) | A2-unit (`c0c2402-dirty`) | B3a-tagnumber (`be9c677-dirty`) | B3-prompt (`9d52c96-dirty`) | C2-to (`7a384fb-dirty`) | D-merge (`314fdac-dirty`) |
|---|---|---|---|---|---|---|---|---|---|
| Found / truth entries | 28 / 32 | 28 / 32 | 29 / 32 | 30 / 32 | 30 / 32 | 30 / 32 | 30 / 32 | 30 / 32 | 30 / 32 |
| Predicted entries | 37 | 37 | 38 | 39 | 39 | 39 | 37 | 37 | 36 |
| False entries (of which with no warning) | 9 (0) | 9 (1) | 9 (1) | 9 (1) | 9 (0) | 9 (0) | 7 (0) | 7 (0) | 6 (0) |
| Dangerous errors (by field: patient/drug/dose/unit/route) | 4 (1/2/1/0/0) | 4 (1/2/1/0/0) | 4 (1/2/1/0/0) | 4 (1/2/1/0/0) | 4 (1/2/1/0/0) | 4 (1/2/1/0/0) | 2 (1/1/0/0/0) | 2 (1/1/0/0/0) | 2 (1/1/0/0/0) |
| **Silent dangerous errors** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **0** |
| Flagged entries per 10 | 10.0 | 7.57 | 7.37 | 7.44 | 7.95 | 7.95 | 7.57 | 7.57 | 7.5 |
| Flag precision | 13.3% | 18.2% | 18.2% | 17.4% | 16.7% | 16.7% | 9.1% | 9.1% | 9.1% |
| Flag recall | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Procedure recall | 3 / 7 | 3 / 7 | 4 / 7 | 5 / 7 | 5 / 7 | 5 / 7 | 6 / 7 | 6 / 7 | 6 / 7 |
| Missing values | 5 | 5 | 5 | 5 | 5 | 5 | 4 | 4 | 4 |

## No-regression limits

| Step | Typed blind v1 core F1 (limit 0.86) | Piper dev entity F1 (now 0.6445, limit +/- 0.01) | Full suite |
|---|---|---|---|
| 0-baseline | 0.906 | 0.6445 |  643 passed, 12 xfailed (two runs, 104 s and 99 s) |
| A-policy | 0.906 | 0.6445 |  658 passed, 12 xfailed (95 s), no other pytest running |
| B1-terms | 0.906 | 0.6462 |  681 passed, 12 xfailed, 1 warning in 96.03s (0:01:36) |
| B2-hyphen | 0.906 | 0.6462 |  685 passed, 12 xfailed, 1 warning in 108.96s (0:01:48) |
| A2-unit | 0.906 | 0.6462 |  686 passed, 12 xfailed, 1 warning in 87.94s (0:01:27) |
| B3a-tagnumber | 0.906 | 0.6462 |  687 passed, 12 xfailed, 1 warning in 89.03s (0:01:29) |
| B3-prompt | 0.906 | 0.6462 |  690 passed, 12 xfailed, 1 warning in 98.24s (0:01:38) |
| C2-to | 0.906 | 0.6462 |  697 passed, 12 xfailed, 1 warning in 96.39s (0:01:36) |
| D-merge | 0.906 | 0.6462 |  702 passed, 12 xfailed, 1 warning in 94.08s (0:01:34) |
