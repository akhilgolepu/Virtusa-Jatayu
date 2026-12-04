# Real-time factor (`r15-rtf`): DEV (Piper clips)

The same 20 Piper **dev** clips on every device (71.77 s of audio, median 3.29 s per clip), faster-whisper small.en, extractor rules, through a real HTTP server on localhost. RTF = processing time / clip duration (lower is faster; below 1 = faster than real time). **Cold** = the clip is the first request of a fresh process (model load included; one process per clip). **Warm** = one process after a warm-up request, 3 passes over the clips. Browser audio encoding and screen paint are not included. Not a headline: synthetic voices, dev split.

| Device (compute type) | Phase | n | RTF end-to-end p50 / p95 | RTF ASR-only p50 / p95 | End-to-end s p50 / p95 | ASR s p50 / p95 |
|---|---|---|---|---|---|---|
| GPU NVIDIA GeForce RTX 5060, 621.47 (int8_float16) | cold | 20 | 0.594 / 0.956 | 0.096 / 0.148 | 1.911 / 2.048 | 0.319 / 0.438 |
| GPU NVIDIA GeForce RTX 5060, 621.47 (int8_float16) | warm | 60 | 0.090 / 0.131 | 0.074 / 0.109 | 0.291 / 0.502 | 0.241 / 0.447 |
| CPU only, Intel(R) Core(TM) i5-14400F (int8) | cold | 20 | 0.765 / 1.187 | 0.548 / 0.803 | 2.526 / 2.971 | 1.837 / 2.228 |
| CPU only, Intel(R) Core(TM) i5-14400F (int8) | warm | 60 | 0.563 / 0.793 | 0.548 / 0.771 | 1.763 / 2.340 | 1.708 / 2.279 |

Hardware: `r15-rtf-gpu`: {"device": "cuda", "compute_type": "int8_float16", "cpu": "Intel(R) Core(TM) i5-14400F", "logical_cpus": 16, "gpu": "NVIDIA GeForce RTX 5060, 621.47", "ctranslate2": "4.8.4", "asr_model": "faster-whisper-small.en", "extractor": "rules", "python": "3.12.13"}; `r15-rtf-cpu`: {"device": "cpu", "compute_type": "int8", "cpu": "Intel(R) Core(TM) i5-14400F", "logical_cpus": 16, "gpu": null, "ctranslate2": "4.8.4", "asr_model": "faster-whisper-small.en", "extractor": "rules", "python": "3.12.13"}

Clips: cm05-0-012, cm05-1-018, cn04-0-016, hi01-2-008, hi01-2-015, mb07-0-005, mb07-0-008, mb07-0-018, mb07-1-008, mc01-1-013, mc01-2-008, mi02-1-018, mm02-0-019, mm02-1-015, mm02-2-000, mx07-0-006, mx07-1-002, pr01-1-006, tc01-0-010, tc01-1-007

Raw: `timings.csv` in each part's folder; commits: r15-rtf-gpu ce4dafb, r15-rtf-cpu ce4dafb-dirty.
