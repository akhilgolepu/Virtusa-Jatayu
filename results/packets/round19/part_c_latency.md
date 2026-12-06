200 dev-A segments, 2.7 s long on average, device cuda, beam 5.

| | Mean ms | Median ms | 95th percentile ms |
|---|---|---|---|
| Recogniser, word probabilities on (as shipped since round 4) | 229.3 | 220.9 | 290.3 |
| Recogniser, word probabilities off | 210.2 | 207.9 | 268.8 |
| The threshold check on one segment | 0.006 | 0.001 | 0.022 |
