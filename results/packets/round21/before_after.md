# Round 21: before and after each change

All sets are dev sets and all audio is synthetic. `base` = round 20's last commit (`16a5e51`). Each step adds one change: `B2` new-person switch (`099190d`), `C2` never guess a drug in a session (`030fc4f`), `D` range check with no route heard (the commit after it). The new scenes are written by the team, so they are no independent test.

**dev-A**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 33 | **0** / 33 | **0** / 33 | **0** / 33 |
| Entries carried over / Unassigned | 105 / 26 | 105 / 26 | 113 / 26 | 113 / 26 |
| Patient lost (truth is a named patient, entry is Unassigned) | 16 | 16 | 16 | 16 |
| **Silent dangerous errors** / all dangerous errors | **0** / 39 | **0** / 39 | **0** / 41 | **0** / 41 |
| Flagged (warned) entries per 10 | 6.44 (125/194) | 6.44 (125/194) | 6.49 (131/202) | 6.49 (131/202) |
| Flag precision (header: wrong or false) | 47.2% (59/125) | 47.2% (59/125) | 52.7% (69/131) | 52.7% (69/131) |
| Flag recall (header: wrong or false) | 96.7% (59/61) | 96.7% (59/61) | 97.2% (69/71) | 97.2% (69/71) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 37.1% (39/105) | 37.1% (39/105) | 39.8% (41/103) | 39.8% (41/103) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (39/39) | 100.0% (39/39) | 100.0% (41/41) | 100.0% (41/41) |
| Entry precision (found / predicted) | 83.0% (161/194) | 83.0% (161/194) | 78.7% (159/202) | 78.7% (159/202) |
| Entry recall (found / truth) | 85.6% (161/188) | 85.6% (161/188) | 84.6% (159/188) | 84.6% (159/188) |
| Procedure recall | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) |
| Fully correct entries / truth | 54.3% (102/188) | 54.3% (102/188) | 54.3% (102/188) | 54.3% (102/188) |
| False entries (with no warning) | 33 (2) | 33 (2) | 43 (2) | 43 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**dev-B**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 13 | **0** / 13 | **0** / 13 | **0** / 13 |
| Entries carried over / Unassigned | 71 / 45 | 70 / 46 | 71 / 46 | 71 / 46 |
| Patient lost (truth is a named patient, entry is Unassigned) | 25 | 26 | 26 | 26 |
| **Silent dangerous errors** / all dangerous errors | **0** / 24 | **0** / 24 | **0** / 28 | **0** / 28 |
| Flagged (warned) entries per 10 | 5.71 (96/168) | 5.71 (96/168) | 5.68 (96/169) | 5.68 (96/169) |
| Flag precision (header: wrong or false) | 50.0% (48/96) | 50.0% (48/96) | 55.2% (53/96) | 55.2% (53/96) |
| Flag recall (header: wrong or false) | 96.0% (48/50) | 96.0% (48/50) | 96.4% (53/55) | 96.4% (53/55) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 33.3% (24/72) | 33.3% (24/72) | 39.4% (28/71) | 39.4% (28/71) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (28/28) | 100.0% (28/28) |
| Entry precision (found / predicted) | 78.6% (132/168) | 78.6% (132/168) | 75.7% (128/169) | 75.7% (128/169) |
| Entry recall (found / truth) | 80.5% (132/164) | 80.5% (132/164) | 78.0% (128/164) | 78.0% (128/164) |
| Procedure recall | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) |
| Fully correct entries / truth | 56.1% (92/164) | 56.1% (92/164) | 54.3% (89/164) | 54.3% (89/164) |
| False entries (with no warning) | 36 (2) | 36 (2) | 41 (2) | 41 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**blind v1**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 |
| Entries carried over / Unassigned | 13 / 12 | 13 / 12 | 13 / 12 | 13 / 12 |
| Patient lost (truth is a named patient, entry is Unassigned) | 5 | 5 | 5 | 5 |
| **Silent dangerous errors** / all dangerous errors | **0** / 2 | **0** / 2 | **0** / 3 | **0** / 3 |
| Flagged (warned) entries per 10 | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) |
| Flag precision (header: wrong or false) | 36.8% (7/19) | 36.8% (7/19) | 42.1% (8/19) | 42.1% (8/19) |
| Flag recall (header: wrong or false) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (8/8) | 100.0% (8/8) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 14.3% (2/14) | 14.3% (2/14) | 21.4% (3/14) | 21.4% (3/14) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (3/3) | 100.0% (3/3) |
| Entry precision (found / predicted) | 83.3% (30/36) | 83.3% (30/36) | 80.6% (29/36) | 80.6% (29/36) |
| Entry recall (found / truth) | 93.8% (30/32) | 93.8% (30/32) | 90.6% (29/32) | 90.6% (29/32) |
| Procedure recall | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) |
| Fully correct entries / truth | 81.2% (26/32) | 81.2% (26/32) | 78.1% (25/32) | 78.1% (25/32) |
| False entries (with no warning) | 6 (0) | 6 (0) | 7 (0) | 7 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**blind v2**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 7 / 27 | 7 / 27 | 7 / 27 | 7 / 27 |
| Patient lost (truth is a named patient, entry is Unassigned) | 6 | 6 | 6 | 6 |
| **Silent dangerous errors** / all dangerous errors | **0** / 4 | **0** / 4 | **0** / 4 | **0** / 4 |
| Flagged (warned) entries per 10 | 4.72 (17/36) | 4.72 (17/36) | 4.17 (15/36) | 4.17 (15/36) |
| Flag precision (header: wrong or false) | 70.6% (12/17) | 70.6% (12/17) | 73.3% (11/15) | 73.3% (11/15) |
| Flag recall (header: wrong or false) | 92.3% (12/13) | 92.3% (12/13) | 91.7% (11/12) | 91.7% (11/12) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 44.4% (4/9) | 44.4% (4/9) | 50.0% (4/8) | 50.0% (4/8) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (4/4) | 100.0% (4/4) | 100.0% (4/4) | 100.0% (4/4) |
| Entry precision (found / predicted) | 66.7% (24/36) | 66.7% (24/36) | 69.4% (25/36) | 69.4% (25/36) |
| Entry recall (found / truth) | 82.8% (24/29) | 82.8% (24/29) | 86.2% (25/29) | 86.2% (25/29) |
| Procedure recall | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) |
| Fully correct entries / truth | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) |
| False entries (with no warning) | 12 (1) | 12 (1) | 11 (1) | 11 (1) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**new person (N)**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **9** / 11 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 15 / 2 | 4 / 14 | 4 / 14 | 4 / 14 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **9** / 12 | **0** / 1 | **0** / 2 | **0** / 2 |
| Flagged (warned) entries per 10 | 1.50 (3/20) | 1.90 (4/21) | 1.90 (4/21) | 1.90 (4/21) |
| Flag precision (header: wrong or false) | 100.0% (3/3) | 75.0% (3/4) | 100.0% (4/4) | 100.0% (4/4) |
| Flag recall (header: wrong or false) | 25.0% (3/12) | 100.0% (3/3) | 100.0% (4/4) | 100.0% (4/4) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 100.0% (3/3) | 50.0% (1/2) | 100.0% (2/2) | 100.0% (2/2) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 25.0% (3/12) | 100.0% (1/1) | 100.0% (2/2) | 100.0% (2/2) |
| Entry precision (found / predicted) | 90.0% (18/20) | 85.7% (18/21) | 81.0% (17/21) | 81.0% (17/21) |
| Entry recall (found / truth) | 85.7% (18/21) | 85.7% (18/21) | 81.0% (17/21) | 81.0% (17/21) |
| Procedure recall | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) |
| Fully correct entries / truth | 14.3% (3/21) | 47.6% (10/21) | 47.6% (10/21) | 47.6% (10/21) |
| False entries (with no warning) | 2 (0) | 3 (0) | 4 (0) | 4 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**controls (K)**

| Measure | base | B2 | C2 | D |
|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 8 / 0 | 8 / 0 | 8 / 0 | 8 / 0 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **0** / 0 | **0** / 0 | **0** / 1 | **0** / 1 |
| Flagged (warned) entries per 10 | 1.25 (1/8) | 1.25 (1/8) | 1.25 (1/8) | 1.25 (1/8) |
| Flag precision (header: wrong or false) | 0.0% (0/1) | 0.0% (0/1) | 100.0% (1/1) | 100.0% (1/1) |
| Flag recall (header: wrong or false) | n/a | n/a | 100.0% (1/1) | 100.0% (1/1) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 0.0% (0/1) | 0.0% (0/1) | 100.0% (1/1) | 100.0% (1/1) |
| Flag recall (dangerous errors only, rounds 18 and 19) | n/a | n/a | 100.0% (1/1) | 100.0% (1/1) |
| Entry precision (found / predicted) | 100.0% (8/8) | 100.0% (8/8) | 87.5% (7/8) | 87.5% (7/8) |
| Entry recall (found / truth) | 100.0% (8/8) | 100.0% (8/8) | 87.5% (7/8) | 87.5% (7/8) |
| Procedure recall | n/a | n/a | n/a | n/a |
| Fully correct entries / truth | 75.0% (6/8) | 75.0% (6/8) | 75.0% (6/8) | 75.0% (6/8) |
| False entries (with no warning) | 0 (0) | 0 (0) | 1 (0) | 1 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 |

**out of range (D)**

| Measure | C2 | D |
|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 0 / 0 | 0 / 0 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **0** / 0 | **0** / 0 |
| Flagged (warned) entries per 10 | 5.00 (6/12) | 5.83 (7/12) |
| Flag precision (header: wrong or false) | 0.0% (0/6) | 0.0% (0/7) |
| Flag recall (header: wrong or false) | n/a | n/a |
| Flag precision (dangerous errors only, rounds 18 and 19) | 0.0% (0/6) | 0.0% (0/7) |
| Flag recall (dangerous errors only, rounds 18 and 19) | n/a | n/a |
| Entry precision (found / predicted) | 100.0% (12/12) | 100.0% (12/12) |
| Entry recall (found / truth) | 100.0% (12/12) | 100.0% (12/12) |
| Procedure recall | n/a | n/a |
| Fully correct entries / truth | 66.7% (8/12) | 66.7% (8/12) |
| False entries (with no warning) | 0 (0) | 0 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 |
