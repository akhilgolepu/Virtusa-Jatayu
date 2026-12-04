# Wi-Fi-off proof (`r15-wifi-off`, commit `e0637f1-dirty`): **PASS**

The demo flow ran inside a network namespace with no network (`unshare -rn`: only a loopback interface, no route off the machine), through the real app on 127.0.0.1 with speech on the **cuda**, Piper read-back and the PDF. Input: one Piper **dev** clip and one typed sentence.

| Evidence | Result |
|---|---|
| Interfaces in the namespace | lo |
| IPv4 routes | none (no default route) |
| Socket events logged during the flow (audit hook) | 2, all to 127.0.0.1 |
| **Outbound attempts during the flow** | **0** |
| Kernel: Ip OutNoRoutes / Udp OutDatagrams growth during the flow | 0 / 0 |
| Kernel: Tcp ActiveOpens growth (the flow's own localhost connections) | 1 |
| Control after the flow: connect to 1.1.1.1:443 | failed: OSError: [Errno 101] Network is unreachable; hook logged it: True; OutNoRoutes +1 |
| PDF | 3318 bytes |
| Audit chain | ok=True, 5 rows |

Steps:

| Step | HTTP | Seconds |
|---|---|---|
| health | 200 | 0.005 |
| new incident | 200 | 0.014 |
| speech utterance (Piper dev clip, GPU ASR) | 200 | 2.175 |
| typed utterance | 200 | 0.017 |
| read-back audio (Piper) | 200 | 1.661 |
| mark unit unknown | 200 | 0.017 |
| confirm glucagon | 200 | 0.017 |
| confirm aspirin | 200 | 0.015 |
| FHIR-lite bundle | 200 | 0.004 |
| PDF note | 200 | 0.013 |
| audit chain verify | 200 | 0.002 |

Files: `proof.json`, `connect_log.jsonl` (every socket event with its address; the last line is the control). The on-camera checklist is `docs/wifi_off_checklist.md`.
