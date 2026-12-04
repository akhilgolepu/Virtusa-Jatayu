# Wi-Fi-off proof (`r16-wifi-off`, commit `739a469`): **PASS**

A whole hands-free session on the two-patient **dev** demo scene (synthetic speech, siren noise) ran inside a network namespace with no network (`unshare -rn`: only a loopback interface, no route off the machine), through the real app on 127.0.0.1 with speech on the **cuda** and the PDF.

| Evidence | Result |
|---|---|
| Interfaces in the namespace | lo |
| IPv4 routes | none (no default route) |
| Socket events logged during the flow (audit hook) | 2, all to 127.0.0.1 |
| **Outbound attempts during the flow** | **0** |
| Kernel: Ip OutNoRoutes / Udp OutDatagrams growth during the flow | 0 / 0 |
| Kernel: Tcp ActiveOpens growth (the flow's own localhost connections) | 1 |
| Control after the flow: connect to 1.1.1.1:443 | failed: OSError: [Errno 101] Network is unreachable; hook logged it: True; OutNoRoutes +1 |
| PDF | 4180 bytes |
| Audit chain | ok=True, 19 rows |

Steps:

| Step | HTTP | Seconds |
|---|---|---|
| health | 200 | 0.004 |
| start session (consent) | 200 | 0.028 |
| chunk 0 | 200 | 0.126 |
| chunk 1 | 200 | 0.078 |
| chunk 2 | 200 | 0.05 |
| end session | 200 | 0.013 |
| review view | 200 | 0.003 |
| segment audio | 200 | 0.003 |
| incident timeline PDF | 200 | 0.01 |
| patient bundle | 200 | 0.004 |
| patient PDF | 200 | 0.015 |
| audit chain verify | 200 | 0.001 |

Files: `proof.json`, `connect_log.jsonl` (every socket event with its address; the last line is the control). The on-camera checklist is `docs/wifi_off_checklist.md`.
