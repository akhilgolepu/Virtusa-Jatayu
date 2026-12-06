| Prompt | Set | Procedures found | Drug heard (name in the transcript) | Drug found (entry matched) | Silent dangerous errors | Flagged per 10 | False entries |
|---|---|---|---|---|---|---|---|
| B3-prompt-off | dev-A | 14 / 28 | 139 / 160 | 140 / 160 | 0 | 7.71 | 34 |
|  | dev-B | 19 / 26 | 106 / 138 | 115 / 138 | 1 | 7.16 | 35 |
|  | blind v1 | 5 / 7 | 24 / 25 | 25 / 25 | 0 | 7.44 | 9 |
| B3-prompt-fit | dev-A | 19 / 28 | 139 / 160 | 142 / 160 | 1 | 7.58 | 33 |
|  | dev-B | 20 / 26 | 104 / 138 | 112 / 138 | 1 | 7.02 | 36 |
|  | blind v1 | 6 / 7 | 23 / 25 | 24 / 25 | 0 | 7.03 | 7 |
| B3-prompt-all | dev-A | 18 / 28 | 139 / 160 | 142 / 160 | 1 | 7.81 | 32 |
|  | dev-B | 19 / 26 | 100 / 138 | 111 / 138 | 1 | 7.1 | 32 |
|  | blind v1 | 6 / 7 | 21 / 25 | 24 / 25 | 0 | 7.37 | 8 |

Piper dev (single sentences, fresh recogniser output for each prompt):

| Prompt | Drug-term recall | WER | Entity F1 |
|---|---|---|---|
| B3-prompt-off | 0.5739 (n=460) | 0.4055 | 0.6454 |
| B3-prompt-fit | 0.563 (n=460) | 0.3942 | 0.6497 |
| B3-prompt-all | 0.4978 (n=460) | 0.4144 | 0.6207 |
