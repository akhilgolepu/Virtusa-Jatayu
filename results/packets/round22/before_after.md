# Round 22: before and after each change

All sets are dev sets and all audio is synthetic. `base` = round 21's last commit (`33773c1`). Each step adds one change: `A` spelling line 88 -> 82 (`2e89b98`), `B` drug suggestion (`72f5e8e`), `C` weak-match warning on the single-utterance screen (`db1c7b6`), `D1a` order and confirmation for the same described person merge (`0ce27d3`), `D1b` a pronoun after a tag may be the person described earlier (`04828d3`), `D2` test log only (`9e3de4d`). Written by `python -m eval.r22 compare`. Each step was measured just before its commit, so `metrics.json` names the commit before it with `-dirty`.

| Gate | base (round 21) | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| Typed blind v1 core F1 (0.86 or more) | 0.906 | 0.906 | 0.906 | 0.906 | 0.906 | 0.906 | 0.906 |
| Piper dev entity F1 (0.6362 to 0.6562) | 0.6462 | 0.6462 | 0.6462 | 0.6462 | 0.6462 | 0.6462 | 0.6462 |
| Full suite, passed / xfailed | 816 / 12 | 820 / 12 | 831 / 12 | 838 / 12 | 844 / 12 | 849 / 12 | 850 / 12 |

**dev-A**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 33 | **0** / 33 | **0** / 33 | **0** / 33 | **0** / 33 | **0** / 33 | **0** / 33 |
| Entries carried over / Unassigned | 113 / 26 | 107 / 26 | 107 / 26 | 107 / 26 | 107 / 26 | 107 / 26 | 107 / 26 |
| Patient lost (truth is a named patient, entry is Unassigned) | 16 | 16 | 16 | 16 | 16 | 16 | 16 |
| **Silent dangerous errors** / all dangerous errors | **0** / 41 | **0** / 40 | **0** / 40 | **0** / 40 | **0** / 40 | **0** / 40 | **0** / 40 |
| Flagged (warned) entries per 10 | 6.49 (131/202) | 6.43 (126/196) | 6.43 (126/196) | 6.43 (126/196) | 6.43 (126/196) | 6.43 (126/196) | 6.43 (126/196) |
| Flag precision (header: wrong or false) | 52.7% (69/131) | 49.2% (62/126) | 49.2% (62/126) | 49.2% (62/126) | 49.2% (62/126) | 49.2% (62/126) | 49.2% (62/126) |
| Flag recall (header: wrong or false) | 97.2% (69/71) | 96.9% (62/64) | 96.9% (62/64) | 96.9% (62/64) | 96.9% (62/64) | 96.9% (62/64) | 96.9% (62/64) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 39.8% (41/103) | 38.5% (40/104) | 38.5% (40/104) | 38.5% (40/104) | 38.5% (40/104) | 38.5% (40/104) | 38.5% (40/104) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (41/41) | 100.0% (40/40) | 100.0% (40/40) | 100.0% (40/40) | 100.0% (40/40) | 100.0% (40/40) | 100.0% (40/40) |
| Entry precision (found / predicted) | 78.7% (159/202) | 81.6% (160/196) | 81.6% (160/196) | 81.6% (160/196) | 81.6% (160/196) | 81.6% (160/196) | 81.6% (160/196) |
| Entry recall (found / truth) | 84.6% (159/188) | 85.1% (160/188) | 85.1% (160/188) | 85.1% (160/188) | 85.1% (160/188) | 85.1% (160/188) | 85.1% (160/188) |
| Procedure recall | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) | 67.9% (19/28) |
| Fully correct entries / truth | 54.3% (102/188) | 54.8% (103/188) | 54.8% (103/188) | 54.8% (103/188) | 54.8% (103/188) | 54.8% (103/188) | 54.8% (103/188) |
| False entries (with no warning) | 43 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**dev-B**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 13 | **0** / 13 | **0** / 13 | **0** / 13 | **0** / 13 | **0** / 13 | **0** / 13 |
| Entries carried over / Unassigned | 71 / 46 | 70 / 46 | 70 / 46 | 70 / 46 | 70 / 46 | 70 / 46 | 70 / 46 |
| Patient lost (truth is a named patient, entry is Unassigned) | 26 | 26 | 26 | 26 | 26 | 26 | 26 |
| **Silent dangerous errors** / all dangerous errors | **0** / 28 | **0** / 24 | **0** / 24 | **0** / 24 | **0** / 24 | **0** / 24 | **0** / 24 |
| Flagged (warned) entries per 10 | 5.68 (96/169) | 5.65 (95/168) | 5.65 (95/168) | 5.65 (95/168) | 5.65 (95/168) | 5.65 (95/168) | 5.65 (95/168) |
| Flag precision (header: wrong or false) | 55.2% (53/96) | 50.5% (48/95) | 50.5% (48/95) | 50.5% (48/95) | 50.5% (48/95) | 50.5% (48/95) | 50.5% (48/95) |
| Flag recall (header: wrong or false) | 96.4% (53/55) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) | 96.0% (48/50) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 39.4% (28/71) | 33.8% (24/71) | 33.8% (24/71) | 33.8% (24/71) | 33.8% (24/71) | 33.8% (24/71) | 33.8% (24/71) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (28/28) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) | 100.0% (24/24) |
| Entry precision (found / predicted) | 75.7% (128/169) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) | 78.6% (132/168) |
| Entry recall (found / truth) | 78.0% (128/164) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) | 80.5% (132/164) |
| Procedure recall | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) | 76.9% (20/26) |
| Fully correct entries / truth | 54.3% (89/164) | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) | 56.1% (92/164) |
| False entries (with no warning) | 41 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) | 36 (2) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**blind v1**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 |
| Entries carried over / Unassigned | 13 / 12 | 13 / 12 | 13 / 12 | 13 / 12 | 13 / 12 | 13 / 12 | 13 / 12 |
| Patient lost (truth is a named patient, entry is Unassigned) | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| **Silent dangerous errors** / all dangerous errors | **0** / 3 | **0** / 2 | **0** / 2 | **0** / 2 | **0** / 2 | **0** / 2 | **0** / 2 |
| Flagged (warned) entries per 10 | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) | 5.28 (19/36) |
| Flag precision (header: wrong or false) | 42.1% (8/19) | 36.8% (7/19) | 36.8% (7/19) | 36.8% (7/19) | 36.8% (7/19) | 36.8% (7/19) | 36.8% (7/19) |
| Flag recall (header: wrong or false) | 100.0% (8/8) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) | 100.0% (7/7) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 21.4% (3/14) | 14.3% (2/14) | 14.3% (2/14) | 14.3% (2/14) | 14.3% (2/14) | 14.3% (2/14) | 14.3% (2/14) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (3/3) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) |
| Entry precision (found / predicted) | 80.6% (29/36) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) | 83.3% (30/36) |
| Entry recall (found / truth) | 90.6% (29/32) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) | 93.8% (30/32) |
| Procedure recall | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) | 85.7% (6/7) |
| Fully correct entries / truth | 78.1% (25/32) | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) | 81.2% (26/32) |
| False entries (with no warning) | 7 (0) | 6 (0) | 6 (0) | 6 (0) | 6 (0) | 6 (0) | 6 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**blind v2**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 7 / 27 | 7 / 27 | 7 / 27 | 7 / 27 | 7 / 26 | 7 / 26 | 7 / 26 |
| Patient lost (truth is a named patient, entry is Unassigned) | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| **Silent dangerous errors** / all dangerous errors | **0** / 4 | **0** / 3 | **0** / 3 | **0** / 3 | **0** / 3 | **0** / 3 | **0** / 3 |
| Flagged (warned) entries per 10 | 4.17 (15/36) | 4.44 (16/36) | 4.44 (16/36) | 4.44 (16/36) | 4.29 (15/35) | 4.29 (15/35) | 4.29 (15/35) |
| Flag precision (header: wrong or false) | 73.3% (11/15) | 68.8% (11/16) | 68.8% (11/16) | 68.8% (11/16) | 66.7% (10/15) | 66.7% (10/15) | 66.7% (10/15) |
| Flag recall (header: wrong or false) | 91.7% (11/12) | 91.7% (11/12) | 91.7% (11/12) | 91.7% (11/12) | 90.9% (10/11) | 90.9% (10/11) | 90.9% (10/11) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 50.0% (4/8) | 37.5% (3/8) | 37.5% (3/8) | 37.5% (3/8) | 37.5% (3/8) | 37.5% (3/8) | 37.5% (3/8) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (4/4) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) |
| Entry precision (found / predicted) | 69.4% (25/36) | 69.4% (25/36) | 69.4% (25/36) | 69.4% (25/36) | 71.4% (25/35) | 71.4% (25/35) | 71.4% (25/35) |
| Entry recall (found / truth) | 86.2% (25/29) | 86.2% (25/29) | 86.2% (25/29) | 86.2% (25/29) | 86.2% (25/29) | 86.2% (25/29) | 86.2% (25/29) |
| Procedure recall | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) | 63.6% (7/11) |
| Fully correct entries / truth | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) | 48.3% (14/29) |
| False entries (with no warning) | 11 (1) | 11 (1) | 11 (1) | 11 (1) | 10 (1) | 10 (1) | 10 (1) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**new person**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 12 / 14 | 12 / 14 | 12 / 14 | 12 / 14 | 12 / 13 | 12 / 13 | 12 / 13 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **0** / 3 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 | **0** / 1 |
| Flagged (warned) entries per 10 | 1.72 (5/29) | 1.72 (5/29) | 1.72 (5/29) | 1.72 (5/29) | 1.43 (4/28) | 1.43 (4/28) | 1.43 (4/28) |
| Flag precision (header: wrong or false) | 100.0% (5/5) | 60.0% (3/5) | 60.0% (3/5) | 60.0% (3/5) | 50.0% (2/4) | 50.0% (2/4) | 50.0% (2/4) |
| Flag recall (header: wrong or false) | 100.0% (5/5) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (2/2) | 100.0% (2/2) | 100.0% (2/2) |
| Flag precision (dangerous errors only, rounds 18 and 19) | 100.0% (3/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) |
| Flag recall (dangerous errors only, rounds 18 and 19) | 100.0% (3/3) | 100.0% (1/1) | 100.0% (1/1) | 100.0% (1/1) | 100.0% (1/1) | 100.0% (1/1) | 100.0% (1/1) |
| Entry precision (found / predicted) | 82.8% (24/29) | 89.7% (26/29) | 89.7% (26/29) | 89.7% (26/29) | 92.9% (26/28) | 92.9% (26/28) | 92.9% (26/28) |
| Entry recall (found / truth) | 82.8% (24/29) | 89.7% (26/29) | 89.7% (26/29) | 89.7% (26/29) | 89.7% (26/29) | 89.7% (26/29) | 89.7% (26/29) |
| Procedure recall | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) |
| Fully correct entries / truth | 55.2% (16/29) | 55.2% (16/29) | 55.2% (16/29) | 55.2% (16/29) | 55.2% (16/29) | 55.2% (16/29) | 55.2% (16/29) |
| False entries (with no warning) | 5 (0) | 3 (0) | 3 (0) | 3 (0) | 2 (0) | 2 (0) | 2 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**out of range**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Entries carried over / Unassigned | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 | **0** / 0 |
| Flagged (warned) entries per 10 | 5.83 (7/12) | 5.83 (7/12) | 5.83 (7/12) | 5.83 (7/12) | 5.83 (7/12) | 5.83 (7/12) | 5.83 (7/12) |
| Flag precision (header: wrong or false) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) |
| Flag recall (header: wrong or false) | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Flag precision (dangerous errors only, rounds 18 and 19) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) | 0.0% (0/7) |
| Flag recall (dangerous errors only, rounds 18 and 19) | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Entry precision (found / predicted) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) |
| Entry recall (found / truth) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) | 100.0% (12/12) |
| Procedure recall | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Fully correct entries / truth | 66.7% (8/12) | 66.7% (8/12) | 66.7% (8/12) | 66.7% (8/12) | 66.7% (8/12) | 66.7% (8/12) | 66.7% (8/12) |
| False entries (with no warning) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**return (R)**

| Measure | base | A | B | C | D1a | D1b | D2 |
|---|---|---|---|---|---|---|---|
| **Silent wrong-patient errors** / all wrong-patient errors | **2** / 2 | **2** / 2 | **2** / 2 | **2** / 2 | **2** / 2 | **1** / 1 | **1** / 1 |
| Entries carried over / Unassigned | 3 / 0 | 3 / 0 | 3 / 0 | 3 / 0 | 3 / 0 | 2 / 1 | 2 / 1 |
| Patient lost (truth is a named patient, entry is Unassigned) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Silent dangerous errors** / all dangerous errors | **2** / 2 | **2** / 2 | **2** / 2 | **2** / 2 | **2** / 2 | **1** / 1 | **1** / 1 |
| Flagged (warned) entries per 10 | 0.00 (0/3) | 0.00 (0/3) | 0.00 (0/3) | 0.00 (0/3) | 0.00 (0/3) | 0.00 (0/3) | 0.00 (0/3) |
| Flag precision (header: wrong or false) | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Flag recall (header: wrong or false) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/1) | 0.0% (0/1) |
| Flag precision (dangerous errors only, rounds 18 and 19) | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Flag recall (dangerous errors only, rounds 18 and 19) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/1) | 0.0% (0/1) |
| Entry precision (found / predicted) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) |
| Entry recall (found / truth) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) |
| Procedure recall | n/a | n/a | n/a | n/a | n/a | n/a | n/a |
| Fully correct entries / truth | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 33.3% (1/3) | 66.7% (2/3) | 66.7% (2/3) |
| False entries (with no warning) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Known-gap false entries (left out of the rows above, except the first two) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
